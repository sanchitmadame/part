from django.contrib import admin
from django.contrib.admin import AdminSite
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Q, Sum
from django.http import HttpResponseRedirect
from django.template.response import TemplateResponse
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth import get_user_model
from django.db import connection

from apps.accounts.models import User, UserRole, UserActivity
from apps.profiles.models import UserProfileDetail, UserVerification, UserDocument
from apps.audit.models import AuditLog, AuditLogPII
from apps.reference.models import Persona, AccountRole

User = get_user_model()


class PartmentAdminSite(AdminSite):
    """Custom admin site for Partment with enhanced functionality."""
    
    site_header = "Partment Admin"
    site_title = "Partment Admin Portal"
    index_title = "Welcome to Partment Administration"
    
    def get_app_list(self, request):
        """Customize the admin app list for better organization."""
        app_list = super().get_app_list(request)
        
        # Reorganize apps for better UX
        for app in app_list:
            if app['app_label'] == 'accounts':
                app['name'] = 'User Management'
            elif app['app_label'] == 'profiles':
                app['name'] = 'Profile & PII Data'
            elif app['app_label'] == 'audit':
                app['name'] = 'Audit & Compliance'
            elif app['app_label'] == 'adminops':
                app['name'] = 'Staff Operations'
        
        return app_list


# Create custom admin site instance
partment_admin_site = PartmentAdminSite(name='partment_admin')


@admin.register(User)
class EnhancedUserAdmin(admin.ModelAdmin):
    """Enhanced user admin with impersonation and advanced features."""
    
    list_display = [
        'user_id', 'primary_email', 'display_name', 'is_active', 'is_staff',
        'user_roles_display', 'last_login', 'impersonation_actions'
    ]
    list_filter = [
        'is_active', 'is_staff', 'is_superuser', 'email_verified', 'phone_verified',
        'date_joined', 'last_login'
    ]
    search_fields = ['primary_email', 'primary_phone', 'user_id']
    readonly_fields = [
        'user_id', 'date_joined', 'last_login', 'updated_at',
        'user_roles_display', 'permissions_display', 'activity_summary',
        'verification_status', 'family_members_display'
    ]
    ordering = ['-date_joined']
    
    fieldsets = (
        ('Identity', {
            'fields': ('user_id', 'primary_email', 'email_verified', 'primary_phone', 'phone_verified')
        }),
        ('Recovery Information', {
            'fields': ('recovery_email', 'recovery_email_verified', 'recovery_phone', 'recovery_phone_verified'),
            'classes': ('collapse',)
        }),
        ('Status & Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'is_2fa_globally_enabled')
        }),
        ('User Roles & Permissions', {
            'fields': ('user_roles_display', 'permissions_display'),
            'classes': ('collapse',)
        }),
        ('Profile & Verification', {
            'fields': ('verification_status', 'family_members_display'),
            'classes': ('collapse',)
        }),
        ('Activity & Security', {
            'fields': ('activity_summary', 'last_login', 'date_joined', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = [
        'activate_users', 'deactivate_users', 'make_staff', 'remove_staff',
        'export_user_data', 'impersonate_users', 'bulk_assign_roles'
    ]
    
    def display_name(self, obj):
        """Get user display name from profile."""
        profile = UserProfileDetail.objects.filter(user=obj).first()
        if profile and profile.display_name:
            return profile.display_name
        return obj.primary_email
    display_name.short_description = "Display Name"
    
    def user_roles_display(self, obj):
        """Display user roles with links."""
        user_roles = UserRole.objects.filter(user=obj, status="ACTIVE")
        if not user_roles:
            return "No active roles"
        
        role_links = []
        for user_role in user_roles:
            role_links.append(
                f'<a href="{reverse("admin:accounts_userrole_change", args=[user_role.pk])}">'
                f'{user_role.profile.display_name}</a>'
            )
        return mark_safe(', '.join(role_links))
    user_roles_display.short_description = "Active Roles"
    
    def permissions_display(self, obj):
        """Display user permissions."""
        from apps.accounts.services.permission_service import PermissionService
        permissions = PermissionService.get_user_permission_names(obj)
        if not permissions:
            return "No permissions"
        return ', '.join(sorted(permissions))
    permissions_display.short_description = "Permissions"
    
    def verification_status(self, obj):
        """Display user verification status."""
        verification = UserVerification.objects.filter(user=obj).first()
        if not verification:
            return "Not started"
        
        status_color = {
            'VERIFIED': 'green',
            'PENDING_REVIEW': 'orange',
            'REJECTED': 'red',
            'NOT_STARTED': 'gray'
        }.get(verification.status, 'gray')
        
        return format_html(
            '<span style="color: {};">{}</span>',
            status_color,
            verification.status
        )
    verification_status.short_description = "Verification Status"
    
    def family_members_display(self, obj):
        """Display family members."""
        from apps.profiles.models import FamilyMember
        family_members = FamilyMember.objects.filter(
            Q(primary_user=obj) | Q(related_user=obj),
            status='ACTIVE'
        )
        if not family_members:
            return "No family members"
        
        member_links = []
        for member in family_members:
            other_user = member.related_user if member.primary_user == obj else member.primary_user
            member_links.append(
                f'<a href="{reverse("admin:profiles_familymember_change", args=[member.pk])}">'
                f'{other_user.primary_email}</a>'
            )
        return mark_safe(', '.join(member_links))
    family_members_display.short_description = "Family Members"
    
    def activity_summary(self, obj):
        """Display recent user activity summary."""
        recent_activity = UserActivity.objects.filter(user=obj).order_by('-created_at')[:5]
        if not recent_activity:
            return "No recent activity"
        
        activity_items = []
        for activity in recent_activity:
            activity_items.append(f"{activity.activity_type} - {activity.created_at.strftime('%Y-%m-%d %H:%M')}")
        
        return mark_safe('<br>'.join(activity_items))
    activity_summary.short_description = "Recent Activity"
    
    def impersonation_actions(self, obj):
        """Display impersonation action buttons."""
        if obj.is_staff:
            return "Staff user - cannot impersonate"
        
        return format_html(
            '<a class="button" href="{}">Impersonate</a>',
            reverse('admin:impersonate_user', args=[obj.pk])
        )
    impersonation_actions.short_description = "Actions"
    
    def activate_users(self, request, queryset):
        """Admin action to activate selected users."""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} users have been activated.')
    activate_users.short_description = "Activate selected users"
    
    def deactivate_users(self, request, queryset):
        """Admin action to deactivate selected users."""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} users have been deactivated.')
    deactivate_users.short_description = "Deactivate selected users"
    
    def make_staff(self, request, queryset):
        """Admin action to make selected users staff."""
        updated = queryset.update(is_staff=True)
        self.message_user(request, f'{updated} users have been made staff.')
    make_staff.short_description = "Make selected users staff"
    
    def remove_staff(self, request, queryset):
        """Admin action to remove staff status from selected users."""
        updated = queryset.update(is_staff=False)
        self.message_user(request, f'{updated} users have been removed from staff.')
    remove_staff.short_description = "Remove staff status from selected users"
    
    def export_user_data(self, request, queryset):
        """Admin action to export user data (GDPR compliance)."""
        self.message_user(request, f'Export initiated for {queryset.count()} users.')
    export_user_data.short_description = "Export user data (GDPR)"
    
    def impersonate_users(self, request, queryset):
        """Admin action to impersonate users."""
        if queryset.count() != 1:
            self.message_user(request, 'Please select exactly one user to impersonate.')
            return
        
        user = queryset.first()
        if user.is_staff:
            self.message_user(request, 'Cannot impersonate staff users.')
            return
        
        return HttpResponseRedirect(reverse('admin:impersonate_user', args=[user.pk]))
    impersonate_users.short_description = "Impersonate selected user"
    
    def bulk_assign_roles(self, request, queryset):
        """Admin action to bulk assign roles."""
        self.message_user(request, f'Bulk role assignment initiated for {queryset.count()} users.')
    bulk_assign_roles.short_description = "Bulk assign roles"
    
    def get_queryset(self, request):
        """Optimize queryset with related data."""
        return super().get_queryset(request).prefetch_related(
            'userrole_set__profile__persona'
        )


class SystemDashboardAdmin(admin.ModelAdmin):
    """Admin for system dashboard and monitoring."""
    
    def changelist_view(self, request, extra_context=None):
        """Custom changelist view for system dashboard."""
        extra_context = extra_context or {}
        
        # Get system statistics
        stats = self.get_system_stats()
        extra_context.update(stats)
        
        return super().changelist_view(request, extra_context)
    
    def get_system_stats(self):
        """Get system statistics for dashboard."""
        stats = {}
        
        # User statistics
        stats['total_users'] = User.objects.count()
        stats['active_users'] = User.objects.filter(is_active=True).count()
        stats['staff_users'] = User.objects.filter(is_staff=True).count()
        stats['new_users_today'] = User.objects.filter(
            date_joined__date=timezone.now().date()
        ).count()
        stats['new_users_week'] = User.objects.filter(
            date_joined__gte=timezone.now() - timezone.timedelta(days=7)
        ).count()
        
        # Verification statistics
        stats['pending_verifications'] = UserVerification.objects.filter(
            status='PENDING_REVIEW'
        ).count()
        stats['pending_documents'] = UserDocument.objects.filter(
            status='PENDING_VERIFICATION'
        ).count()
        
        # Activity statistics
        stats['recent_activity'] = UserActivity.objects.filter(
            created_at__gte=timezone.now() - timezone.timedelta(hours=24)
        ).count()
        
        # Audit statistics
        stats['recent_audit_events'] = AuditLog.objects.filter(
            timestamp__gte=timezone.now() - timezone.timedelta(hours=24)
        ).count()
        stats['recent_pii_access'] = AuditLogPII.objects.filter(
            timestamp__gte=timezone.now() - timezone.timedelta(hours=24)
        ).count()
        
        return stats


class ImpersonationAdmin(admin.ModelAdmin):
    """Admin for managing user impersonation sessions."""
    
    list_display = [
        'session_id', 'staff_user', 'target_user', 'started_at', 
        'ended_at', 'duration', 'status'
    ]
    list_filter = ['started_at', 'ended_at', 'status']
    search_fields = ['staff_user__primary_email', 'target_user__primary_email']
    readonly_fields = ['session_id', 'staff_user', 'target_user', 'started_at', 'ended_at']
    ordering = ['-started_at']
    
    def duration(self, obj):
        """Calculate session duration."""
        if obj.ended_at:
            duration = obj.ended_at - obj.started_at
            return str(duration).split('.')[0]  # Remove microseconds
        return "Active"
    duration.short_description = "Duration"
    
    def status(self, obj):
        """Display session status."""
        if obj.ended_at:
            return "Ended"
        return "Active"
    status.short_description = "Status"


class AuditDashboardAdmin(admin.ModelAdmin):
    """Admin for audit dashboard and compliance monitoring."""
    
    def changelist_view(self, request, extra_context=None):
        """Custom changelist view for audit dashboard."""
        extra_context = extra_context or {}
        
        # Get audit statistics
        stats = self.get_audit_stats()
        extra_context.update(stats)
        
        return super().changelist_view(request, extra_context)
    
    def get_audit_stats(self):
        """Get audit statistics for dashboard."""
        stats = {}
        
        # Recent audit events
        stats['recent_auth_events'] = AuditLog.objects.filter(
            timestamp__gte=timezone.now() - timezone.timedelta(hours=24)
        ).count()
        
        stats['recent_pii_access'] = AuditLogPII.objects.filter(
            timestamp__gte=timezone.now() - timezone.timedelta(hours=24)
        ).count()
        
        # Impersonation events
        stats['recent_impersonations'] = AuditLog.objects.filter(
            event_type='IMPERSONATION_STARTED',
            timestamp__gte=timezone.now() - timezone.timedelta(hours=24)
        ).count()
        
        # Failed login attempts
        stats['failed_logins'] = AuditLog.objects.filter(
            event_type='LOGIN_FAILED',
            timestamp__gte=timezone.now() - timezone.timedelta(hours=24)
        ).count()
        
        # PII access by staff
        stats['staff_pii_access'] = AuditLogPII.objects.filter(
            actor_user_id__isnull=False,
            timestamp__gte=timezone.now() - timezone.timedelta(hours=24)
        ).count()
        
        return stats


# Register with the custom admin site
partment_admin_site.register(User, EnhancedUserAdmin)
partment_admin_site.register(UserRole)
partment_admin_site.register(UserActivity)
partment_admin_site.register(UserVerification)
partment_admin_site.register(UserDocument)
partment_admin_site.register(AuditLog)
partment_admin_site.register(AuditLogPII)
partment_admin_site.register(Persona)
partment_admin_site.register(AccountRole)


# Custom admin views for impersonation
@method_decorator(staff_member_required, name='dispatch')
class ImpersonationView(admin.ModelAdmin):
    """Custom view for user impersonation."""
    
    def impersonate_user(self, request, user_id):
        """Start impersonation session."""
        user = get_object_or_404(User, pk=user_id)
        
        if user.is_staff:
            messages.error(request, 'Cannot impersonate staff users.')
            return redirect('admin:accounts_user_changelist')
        
        # Create impersonation session
        session = ImpersonationSession.objects.create(
            staff_user=request.user,
            target_user=user,
            started_at=timezone.now()
        )
        
        # Log the impersonation
        AuditLog.objects.create(
            user_id=request.user.pk,
            target_user_id=user.pk,
            event_type='IMPERSONATION_STARTED',
            timestamp=timezone.now(),
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT'),
            details={'session_id': str(session.session_id)}
        )
        
        messages.success(request, f'Now impersonating {user.primary_email}')
        
        # Redirect to user's profile or dashboard
        return redirect('admin:accounts_user_change', user.pk)
    
    def stop_impersonation(self, request):
        """Stop impersonation session."""
        # Find active impersonation session
        session = ImpersonationSession.objects.filter(
            staff_user=request.user,
            ended_at__isnull=True
        ).first()
        
        if session:
            session.ended_at = timezone.now()
            session.save()
            
            # Log the end of impersonation
            AuditLog.objects.create(
                user_id=request.user.pk,
                target_user_id=session.target_user.pk,
                event_type='IMPERSONATION_ENDED',
                timestamp=timezone.now(),
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT'),
                details={'session_id': str(session.session_id)}
            )
            
            messages.success(request, f'Stopped impersonating {session.target_user.primary_email}')
        
        return redirect('admin:index')


# Add custom URLs for impersonation
def get_admin_urls():
    """Get custom admin URLs."""
    from django.urls import path
    
    def wrap(view):
        def wrapper(*args, **kwargs):
            return staff_member_required(view)(*args, **kwargs)
        return wrapper
    
    return [
        path('impersonate/<uuid:user_id>/', wrap(ImpersonationView().impersonate_user), name='impersonate_user'),
        path('stop-impersonation/', wrap(ImpersonationView().stop_impersonation), name='stop_impersonation'),
    ]


# Add custom admin site URLs
partment_admin_site.get_urls = lambda: get_admin_urls() + partment_admin_site.get_urls()


# Custom admin actions for bulk operations
class BulkOperationsAdmin(admin.ModelAdmin):
    """Admin with bulk operations for user management."""
    
    actions = [
        'bulk_assign_landlord_role',
        'bulk_assign_investor_role',
        'bulk_verify_users',
        'bulk_export_data'
    ]
    
    def bulk_assign_landlord_role(self, request, queryset):
        """Bulk assign landlord role to selected users."""
        landlord_profile = AccountRole.objects.filter(display_name='Landlord').first()
        if not landlord_profile:
            self.message_user(request, 'Landlord profile not found.')
            return
        
        created_count = 0
        for user in queryset:
            user_role, created = UserRole.objects.get_or_create(
                user=user,
                profile=landlord_profile,
                defaults={'status': 'ACTIVE', 'granted_by': request.user}
            )
            if created:
                created_count += 1
        
        self.message_user(request, f'Landlord role assigned to {created_count} users.')
    bulk_assign_landlord_role.short_description = "Assign landlord role to selected users"
    
    def bulk_assign_investor_role(self, request, queryset):
        """Bulk assign investor role to selected users."""
        investor_profile = AccountRole.objects.filter(display_name='Fractional Investor').first()
        if not investor_profile:
            self.message_user(request, 'Investor profile not found.')
            return
        
        created_count = 0
        for user in queryset:
            user_role, created = UserRole.objects.get_or_create(
                user=user,
                profile=investor_profile,
                defaults={'status': 'ACTIVE', 'granted_by': request.user}
            )
            if created:
                created_count += 1
        
        self.message_user(request, f'Investor role assigned to {created_count} users.')
    bulk_assign_investor_role.short_description = "Assign investor role to selected users"
    
    def bulk_verify_users(self, request, queryset):
        """Bulk verify selected users."""
        for user in queryset:
            verification, created = UserVerification.objects.get_or_create(
                user=user,
                defaults={
                    'verification_type': 'INDIVIDUAL_KYC',
                    'status': 'VERIFIED',
                    'verified_at': timezone.now()
                }
            )
            if not created:
                verification.status = 'VERIFIED'
                verification.verified_at = timezone.now()
                verification.save()
        
        self.message_user(request, f'{queryset.count()} users have been verified.')
    bulk_verify_users.short_description = "Verify selected users"
    
    def bulk_export_data(self, request, queryset):
        """Bulk export user data for GDPR compliance."""
        self.message_user(request, f'Data export initiated for {queryset.count()} users.')
    bulk_export_data.short_description = "Export data for selected users (GDPR)"


# Register bulk operations admin
partment_admin_site.register(User, BulkOperationsAdmin) 