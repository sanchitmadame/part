from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User
from .models.api_key import APIKey
from .models.auth_method import UserPasswordHistory, AuthenticationMethod
from .models.email import EmailLog
from .models.pin import UserPIN
from .models.twofa import BackupCode, TwoFactorMethod, VerificationCode
from .models.user_role import UserRole
from .models.user_activity import UserDevice, LoginAttempt, UserAccountDisable


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Enhanced admin for the new User model with role management."""
    
    list_display = [
        'user_id', 'primary_email', 'primary_phone', 'is_active', 'is_staff', 
        'email_verified', 'phone_verified', 'date_joined', 'last_login'
    ]
    list_filter = [
        'is_active', 'is_staff', 'is_superuser', 'email_verified', 'phone_verified',
        'is_2fa_globally_enabled', 'date_joined'
    ]
    search_fields = ['primary_email', 'primary_phone', 'recovery_email', 'recovery_phone']
    readonly_fields = ['user_id', 'date_joined', 'last_login']
    ordering = ['-date_joined']
    
    fieldsets = (
        (None, {
            'fields': ('user_id', 'primary_email', 'password')
        }),
        ('Personal info', {
            'fields': ('first_name', 'last_name', 'primary_phone', 'recovery_email', 'recovery_phone')
        }),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        ('Verification Status', {
            'fields': ('email_verified', 'phone_verified', 'is_2fa_globally_enabled'),
        }),
        ('Important dates', {
            'fields': ('last_login', 'date_joined'),
        }),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('primary_email', 'password1', 'password2'),
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related()


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    """Admin for managing user roles."""
    
    list_display = ['user_email', 'profile', 'status', 'granted_at']
    list_filter = ['profile', 'status', 'granted_at']
    search_fields = ['user__primary_email', 'profile__name']
    readonly_fields = ['granted_at', 'created_at', 'updated_at']
    ordering = ['-granted_at']
    
    fieldsets = (
        ('Role Assignment', {
            'fields': ('user', 'profile', 'status')
        }),
        ('Metadata', {
            'fields': ('metadata', 'granted_at', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def activate_roles(self, request, queryset):
        """Admin action to activate selected roles."""
        updated = queryset.update(status='ACTIVE')
        self.message_user(request, f'{updated} roles have been activated.')
    activate_roles.short_description = "Activate selected roles"
    
    def deactivate_roles(self, request, queryset):
        """Admin action to deactivate selected roles."""
        updated = queryset.update(status='INACTIVE')
        self.message_user(request, f'{updated} roles have been deactivated.')
    deactivate_roles.short_description = "Deactivate selected roles"
    
    actions = ['activate_roles', 'deactivate_roles']


@admin.register(APIKey)
class APIKeyAdmin(admin.ModelAdmin):
    """Admin for managing API keys."""
    
    list_display = ['key_id', 'user_email', 'name', 'is_active', 'last_used_at', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['user__primary_email', 'name', 'key_id']
    readonly_fields = ['key_id', 'key', 'created_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('API Key Info', {
            'fields': ('key_id', 'user', 'name', 'is_active')
        }),
        ('Security', {
            'fields': ('key',),
            'classes': ('collapse',)
        }),
        ('Usage', {
            'fields': ('last_used_at',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def activate_keys(self, request, queryset):
        """Admin action to activate selected API keys."""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} API keys have been activated.')
    activate_keys.short_description = "Activate selected keys"
    
    def deactivate_keys(self, request, queryset):
        """Admin action to deactivate selected API keys."""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} API keys have been deactivated.')
    deactivate_keys.short_description = "Deactivate selected keys"
    
    actions = ['activate_keys', 'deactivate_keys']


@admin.register(TwoFactorMethod)
class TwoFactorMethodAdmin(admin.ModelAdmin):
    """Admin for managing 2FA methods."""
    
    list_display = ['id', 'user_email', 'method', 'enabled', 'created_at']
    list_filter = ['method', 'enabled', 'created_at']
    search_fields = ['user__primary_email']
    readonly_fields = ['id', 'secret', 'created_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('2FA Method', {
            'fields': ('id', 'user', 'method', 'enabled')
        }),
        ('Configuration', {
            'fields': ('secret',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def enable_methods(self, request, queryset):
        """Admin action to enable selected 2FA methods."""
        updated = queryset.update(enabled=True)
        self.message_user(request, f'{updated} 2FA methods have been enabled.')
    enable_methods.short_description = "Enable selected methods"
    
    def disable_methods(self, request, queryset):
        """Admin action to disable selected 2FA methods."""
        updated = queryset.update(enabled=False)
        self.message_user(request, f'{updated} 2FA methods have been disabled.')
    disable_methods.short_description = "Disable selected methods"
    
    actions = ['enable_methods', 'disable_methods']


@admin.register(BackupCode)
class BackupCodeAdmin(admin.ModelAdmin):
    """Admin for managing backup codes."""
    
    list_display = ['id', 'user_email', 'used', 'created_at']
    list_filter = ['used', 'created_at']
    search_fields = ['user__primary_email']
    readonly_fields = ['id', 'code_hash', 'created_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Backup Code', {
            'fields': ('id', 'user', 'used')
        }),
        ('Security', {
            'fields': ('code_hash',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(VerificationCode)
class VerificationCodeAdmin(admin.ModelAdmin):
    """Admin for viewing verification codes."""
    
    list_display = ['id', 'user_email', 'type', 'used', 'expires_at', 'created_at']
    list_filter = ['type', 'used', 'created_at']
    search_fields = ['user__primary_email']
    readonly_fields = ['id', 'code', 'created_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Verification Code', {
            'fields': ('id', 'user', 'type', 'used')
        }),
        ('Code Details', {
            'fields': ('code',),
            'classes': ('collapse',)
        }),
        ('Validity', {
            'fields': ('expires_at',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(UserPasswordHistory)
class UserPasswordHistoryAdmin(admin.ModelAdmin):
    """Admin for viewing password history."""
    
    list_display = ['password_id', 'user_email', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__primary_email']
    readonly_fields = ['password_id', 'user', 'password', 'created_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Password History', {
            'fields': ('password_id', 'user')
        }),
        ('Security', {
            'fields': ('password',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    """Admin for viewing email logs."""
    
    list_display = ['email_log_id', 'user_email', 'email_type', 'status', 'created_at']
    list_filter = ['email_type', 'status', 'created_at']
    search_fields = ['user_email', 'email_log_id']
    readonly_fields = ['email_log_id', 'user_email', 'email_type', 'status', 'created_at']
    ordering = ['-created_at']
    
    def user_email(self, obj):
        return obj.user_email
    user_email.short_description = "User Email"
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(UserPIN)
class UserPINAdmin(admin.ModelAdmin):
    """Admin for managing user PINs."""
    
    list_display = ['pin_id', 'user_email', 'status', 'failed_attempts', 'is_locked_display', 'last_used_at', 'created_at']
    list_filter = ['status', 'failed_attempts', 'created_at']
    search_fields = ['user__primary_email', 'pin_id']
    readonly_fields = ['pin_id', 'pin_hash', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('PIN Information', {
            'fields': ('pin_id', 'user', 'status')
        }),
        ('Security', {
            'fields': ('pin_hash', 'failed_attempts', 'locked_until'),
            'classes': ('collapse',)
        }),
        ('Usage', {
            'fields': ('last_used_at',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def is_locked_display(self, obj):
        return obj.is_locked()
    is_locked_display.short_description = "Is Locked"
    is_locked_display.boolean = True
    
    def unlock_pins(self, request, queryset):
        """Admin action to unlock selected PINs."""
        for pin in queryset:
            pin.reset_failed_attempts()
        self.message_user(request, f'{queryset.count()} PINs have been unlocked.')
    unlock_pins.short_description = "Unlock selected PINs"
    
    actions = ['unlock_pins']


@admin.register(AuthenticationMethod)
class AuthenticationMethodAdmin(admin.ModelAdmin):
    """Admin for managing user authentication methods."""
    
    list_display = ['id', 'user_email', 'auth_method', 'is_enabled', 'provide_email', 'last_used_at', 'created_at']
    list_filter = ['auth_method', 'is_enabled', 'created_at']
    search_fields = ['user__primary_email', 'provide_email', 'provide_user_id']
    readonly_fields = ['id', 'password_hash', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Authentication Info', {
            'fields': ('id', 'user', 'auth_method', 'is_enabled')
        }),
        ('Provider Details', {
            'fields': ('provide_user_id', 'provide_email'),
            'classes': ('collapse',)
        }),
        ('Security', {
            'fields': ('password_hash',),
            'classes': ('collapse',)
        }),
        ('Usage', {
            'fields': ('last_used_at',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def enable_methods(self, request, queryset):
        """Admin action to enable selected authentication methods."""
        updated = queryset.update(is_enabled=True)
        self.message_user(request, f'{updated} authentication methods have been enabled.')
    enable_methods.short_description = "Enable selected methods"
    
    def disable_methods(self, request, queryset):
        """Admin action to disable selected authentication methods."""
        updated = queryset.update(is_enabled=False)
        self.message_user(request, f'{updated} authentication methods have been disabled.')
    disable_methods.short_description = "Disable selected methods"
    
    actions = ['enable_methods', 'disable_methods']


@admin.register(UserDevice)
class UserDeviceAdmin(admin.ModelAdmin):
    """Admin for managing user devices."""
    
    list_display = ['device_id', 'user_email', 'is_trusted', 'last_ip_address', 'last_seen_at', 'created_at']
    list_filter = ['is_trusted', 'last_seen_at', 'created_at']
    search_fields = ['user__primary_email', 'device_id', 'last_ip_address', 'user_agent']
    readonly_fields = ['device_id', 'user_agent', 'last_location_info', 'created_at', 'updated_at']
    ordering = ['-last_seen_at']
    
    fieldsets = (
        ('Device Information', {
            'fields': ('device_id', 'user', 'is_trusted')
        }),
        ('Technical Details', {
            'fields': ('user_agent', 'last_ip_address', 'last_location_info'),
            'classes': ('collapse',)
        }),
        ('Activity', {
            'fields': ('last_seen_at',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
    
    def trust_devices(self, request, queryset):
        """Admin action to mark selected devices as trusted."""
        updated = queryset.update(is_trusted=True)
        self.message_user(request, f'{updated} devices have been marked as trusted.')
    trust_devices.short_description = "Mark as trusted"
    
    def untrust_devices(self, request, queryset):
        """Admin action to mark selected devices as untrusted."""
        updated = queryset.update(is_trusted=False)
        self.message_user(request, f'{updated} devices have been marked as untrusted.')
    untrust_devices.short_description = "Mark as untrusted"
    
    actions = ['trust_devices', 'untrust_devices']


@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    """Admin for viewing login attempts."""
    
    list_display = ['attempt_id', 'user_identifier', 'user_email', 'was_successful', 'ip_address', 'failure_reason', 'attempted_at']
    list_filter = ['was_successful', 'attempted_at', 'failure_reason']
    search_fields = ['user_identifier', 'user__primary_email', 'ip_address', 'attempt_id']
    readonly_fields = ['attempt_id', 'user_identifier', 'user', 'ip_address', 'user_agent', 'attempted_at', 'was_successful', 'failure_reason', 'created_at', 'updated_at']
    ordering = ['-attempted_at']
    
    fieldsets = (
        ('Attempt Information', {
            'fields': ('attempt_id', 'user_identifier', 'user', 'was_successful', 'failure_reason')
        }),
        ('Technical Details', {
            'fields': ('ip_address', 'user_agent'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('attempted_at', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.primary_email if obj.user else "Unknown"
    user_email.short_description = "User Email"
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(UserAccountDisable)
class UserAccountDisableAdmin(admin.ModelAdmin):
    """Admin for managing account disable records."""
    
    list_display = ['disable_id', 'user_email', 'disable_date', 'attempt', 'created_at']
    list_filter = ['disable_date', 'attempt', 'created_at']
    search_fields = ['user__primary_email', 'disable_id']
    readonly_fields = ['disable_id', 'created_at', 'updated_at']
    ordering = ['-disable_date']
    
    fieldsets = (
        ('Disable Information', {
            'fields': ('disable_id', 'user', 'disable_date', 'attempt')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        return obj.user.primary_email
    user_email.short_description = "User Email"
