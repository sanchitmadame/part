import json
from datetime import timedelta
from typing import Optional
from django.utils.timezone import now
from django.conf import settings
from django.http import HttpRequest, JsonResponse
from django.dispatch import Signal

from apps.accounts.models import User, UserAccountDisable
from apps.accounts.services.user_security_policy_service import UserSecurityPolicyService
from apps.common.helpers.CloudWatch.formatters import CustomLogger

custom_logger = CustomLogger()

# Django signals for account locking events
account_locked = Signal()  # Fired when account gets locked
account_unlocked = Signal()  # Fired when account gets unlocked after successful login


class LoginAttemptService:
    """
    Service for tracking and managing login attempts with rate limiting.
    Uses user-specific security policies from the database with fallback to environment variables.
    """
    
    def __init__(self):
        self.redis_client = settings.REDIS_CLIENT
    
    def _get_user_lockout_policy(self, user):
        """Get lockout policy for a specific user from database or fallback to settings."""
        try:
            return UserSecurityPolicyService.get_user_security_settings(user)
        except Exception as e:
            custom_logger.log_error(e, service_name="LoginAttemptPolicyRetrieval")
            # Fallback to environment variables
            return type('Policy', (), {
                'failed_attempts_before_lockout': getattr(settings, "LOGIN_MAX_ATTEMPTS", 3),
                'lockout_duration_minutes': getattr(settings, "LOGIN_LOCK_DURATION", 600) // 60,
                'progressive_lockout_enabled': False,
                'get_lockout_duration_for_attempt': lambda attempt: getattr(settings, "LOGIN_LOCK_DURATION", 600) // 60
            })()
    
    def extract_email_from_request(self, request) -> str:
        """
        Extract email from request (POST, GET, or JSON body).
        """
        # Try POST parameters first
        email = (request.POST.get("primary_email") or 
                request.POST.get("email") or 
                request.POST.get("username"))
        
        # Try GET parameters
        if not email:
            email = (request.GET.get("primary_email") or 
                    request.GET.get("email") or 
                    request.GET.get("username"))
        
        # Try JSON body
        if not email and request.content_type == 'application/json':
            try:
                body = json.loads(request.body.decode('utf-8'))
                email = (body.get("primary_email") or 
                        body.get("email") or 
                        body.get("username"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                pass
        
        return email
    
    def is_locked(self, email: str) -> bool:
        """
        Check if account is currently locked.
        """
        if not email:
            return False
            
        lock_key = self._lock_key(email)
        try:
            if self.redis_client.get(lock_key):
                return True
        except Exception as e:
            custom_logger.log_error(e, service_name="LoginAttemptRedisCheck")
            # Fallback to DB
            user = User.objects.filter(primary_email=email).first()
            if not user:
                return False
            return UserAccountDisable.objects.filter(
                user=user, disable_date=now().date()
            ).exists()
        return False
    
    def register_failure(self, email: str) -> bool:
        """
        Record a failed login. Returns True if account is now locked.
        Uses user-specific lockout policy from database.
        """
        if not email:
            return False
        
        # Get user to get their specific lockout policy
        user = User.objects.filter(primary_email=email).first()
        if not user:
            return False
            
        # Get user-specific lockout policy
        policy = self._get_user_lockout_policy(user)
        max_attempts = policy.failed_attempts_before_lockout
            
        today = now().date()
        cache_key = self._cache_key(email)
        lock_key = self._lock_key(email)

        try:
            count = int(self.redis_client.get(cache_key) or 0) + 1

            if count >= max_attempts:
                # Calculate lockout duration (progressive or fixed)
                lockout_duration_minutes = policy.get_lockout_duration_for_attempt(count)
                lockout_duration_seconds = lockout_duration_minutes * 60
                
                self.redis_client.setex(lock_key, lockout_duration_seconds, "1")
                self.redis_client.delete(cache_key)

                if user:
                    UserAccountDisable.objects.update_or_create(
                        user=user,
                        disable_date=today,
                        defaults={"attempt": count},
                    )
                
                # Fire signal for account locking
                account_locked.send(
                    sender=self.__class__,
                    user=user,
                    email=email,
                    attempts=count,
                    lock_duration=lockout_duration_seconds,
                    policy_used=policy
                )
                
                return True
            else:
                ttl = 86400  # 24h
                self.redis_client.setex(cache_key, ttl, str(count))
        except Exception as e:
            # Redis failed → fallback to DB
            custom_logger.log_error(e, service_name="LoginAttemptRedisFail")
            if user:
                entry, created = UserAccountDisable.objects.get_or_create(
                    user=user,
                    disable_date=today,
                    defaults={"attempt": 1},
                )
                if not created:
                    entry.attempt += 1
                    entry.save()

                if entry.attempt >= max_attempts:
                    # Calculate lockout duration (progressive or fixed)
                    lockout_duration_minutes = policy.get_lockout_duration_for_attempt(entry.attempt)
                    lockout_duration_seconds = lockout_duration_minutes * 60
                    
                    # Fire signal for account locking
                    account_locked.send(
                        sender=self.__class__,
                        user=user,
                        email=email,
                        attempts=entry.attempt,
                        lock_duration=lockout_duration_seconds,
                        policy_used=policy
                    )
                    return True
        return False
    
    def register_success(self, email: str):
        """
        Clear failed attempts after a successful login.
        """
        if not email:
            return
            
        cache_key = self._cache_key(email)
        lock_key = self._lock_key(email)
        
        try:
            # Clear Redis cache
            self.redis_client.delete(cache_key)
            self.redis_client.delete(lock_key)
        except Exception as e:
            custom_logger.log_error(e, service_name="LoginAttemptRedisClear")
        
        # Clear DB tracking
        user = User.objects.filter(primary_email=email).first()
        if user:
            UserAccountDisable.objects.filter(
                user=user, disable_date=now().date()
            ).delete()
            
            # Fire signal for account unlocking
            account_unlocked.send(
                sender=self.__class__,
                user=user,
                email=email
            )
    
    def get_locked_response(self) -> JsonResponse:
        """
        Return a standardized response for locked accounts.
        """
        return JsonResponse({
            "error": "Account temporarily locked due to multiple failed login attempts",
            "message": "Please try again later or contact support if you believe this is an error"
        }, status=423)  # 423 Locked
    
    def _cache_key(self, email: str) -> str:
        """Generate cache key for failed attempts."""
        return f"login:attempts:{email}"
    
    def _lock_key(self, email: str) -> str:
        """Generate lock key for locked accounts."""
        return f"login:locked:{email}"
    
    def get_attempt_count(self, email: str) -> int:
        """
        Get current failed attempt count for an email.
        """
        if not email:
            return 0
            
        cache_key = self._cache_key(email)
        try:
            return int(self.redis_client.get(cache_key) or 0)
        except Exception as e:
            custom_logger.log_error(e, service_name="LoginAttemptCountRetrieval")
            # Fallback to DB
            user = User.objects.filter(primary_email=email).first()
            if user:
                entry = UserAccountDisable.objects.filter(
                    user=user, disable_date=now().date()
                ).first()
                return entry.attempt if entry else 0
            return 0
    
    def get_remaining_attempts(self, email: str) -> int:
        """
        Get remaining attempts before lockout.
        """
        if not email:
            return 0
            
        user = User.objects.filter(primary_email=email).first()
        if not user:
            return 0
            
        policy = self._get_user_lockout_policy(user)
        max_attempts = policy.failed_attempts_before_lockout
        current_attempts = self.get_attempt_count(email)
        
        return max(0, max_attempts - current_attempts)
    
    def get_lockout_duration(self, email: str) -> int:
        """
        Get lockout duration in minutes for the next failed attempt.
        """
        if not email:
            return 0
            
        user = User.objects.filter(primary_email=email).first()
        if not user:
            return 0
            
        policy = self._get_user_lockout_policy(user)
        current_attempts = self.get_attempt_count(email)
        next_attempt = current_attempts + 1
        
        return policy.get_lockout_duration_for_attempt(next_attempt)
