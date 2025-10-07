"""
Admin Permission Serializers.

Serializers for admin user and role management.
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from apps.permissions.models import UserRole

User = get_user_model()


class AdminUserCreateSerializer(serializers.Serializer):
    """Serializer for creating admin users."""
    
    email = serializers.EmailField()
    roles = serializers.ListField(
        child=serializers.CharField(max_length=50),
        min_length=1,
        help_text="List of role names to assign"
    )
    send_invitation = serializers.BooleanField(default=True)
    
    def validate_email(self, value):
        """Validate email doesn't already exist."""
        if User.objects.filter(primary_email=value).exists():
            raise serializers.ValidationError("User with this email already exists")
        return value


class AdminUserSerializer(serializers.ModelSerializer):
    """Serializer for admin user details."""
    
    roles = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['user_id', 'primary_email', 'first_name', 'last_name', 
                 'is_active', 'roles', 'created_at', 'updated_at']
        read_only_fields = ['user_id', 'created_at', 'updated_at']
    
    def get_roles(self, obj):
        """Get user's admin roles."""
        roles = UserRole.objects.filter(user=obj, is_active=True)
        return [role.role_name for role in roles]


class UserRoleSerializer(serializers.ModelSerializer):
    """Serializer for user role assignments."""
    
    user_email = serializers.CharField(source='user.primary_email', read_only=True)
    
    class Meta:
        model = UserRole
        fields = ['id', 'user', 'user_email', 'role_name', 'permissions', 
                 'is_active', 'assigned_by', 'assigned_at', 'created_at']
        read_only_fields = ['id', 'assigned_by', 'assigned_at', 'created_at']


class AdminRoleSerializer(serializers.Serializer):
    """Serializer for available admin roles."""
    
    role_name = serializers.CharField()
    description = serializers.CharField()
    permissions = serializers.DictField()
    is_system_role = serializers.BooleanField()


class AdminPermissionCheckSerializer(serializers.Serializer):
    """Serializer for permission check requests."""
    
    resource = serializers.CharField(max_length=100)
    action = serializers.CharField(max_length=50)
    
    
class AdminPermissionResponseSerializer(serializers.Serializer):
    """Serializer for permission check responses."""
    
    has_permission = serializers.BooleanField()
    reason = serializers.CharField()
    user_roles = serializers.ListField(child=serializers.CharField())
