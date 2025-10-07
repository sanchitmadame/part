from django.contrib import admin
from .models import (
    AccountType, UserAuth, UserAuthLog, UserEmailChangeLog, LegacySocialAccount, UserOccasion
)


@admin.register(AccountType)
class AccountTypeAdmin(admin.ModelAdmin):
    list_display = ['id', 'user_type']
    search_fields = ['id']


# admin.site.register(UserAuthLog)
@admin.register(UserAuthLog)
class UserAuthLogAdmin(admin.ModelAdmin):
    list_display = ['id', 'user_auth', 'action', 'action_time', 'ip_address']
    search_fields = ['user_auth__email', 'action', 'ip_address']
    list_filter = ['action', 'action_time']


@admin.register(UserEmailChangeLog)
class UserEmailChangeLogAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'old_email', 'new_email', 'is_expired', 'is_email_change_successful']
    search_fields = ['user__email', 'old_email', 'new_email']
    list_filter = ['is_expired', 'is_email_change_successful']


@admin.register(LegacySocialAccount)
class SocialAccountAdmin(admin.ModelAdmin):
    list_display = ['id', 'user_id', 'created_date']
    search_fields = ['user_id__email']
    list_filter = ['created_date']


@admin.register(UserOccasion)
class UserOccasionAdmin(admin.ModelAdmin):
    list_display = ['id', 'user_auth', 'occasion', 'relationship', 'name', 'occasion_date']
    search_fields = ['user_auth__email', 'name', 'occasion__occasion_name']
    list_filter = ['occasion', 'relationship', 'occasion_date']

@admin.register(UserAuth)
class UserAuthAdmin(admin.ModelAdmin):
    list_display = ['id', 'email', 'login_count', 'is_staff', 'is_admin', 'subsbase_connected']

