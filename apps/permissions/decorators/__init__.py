"""
Permission Decorators.

This module contains all permission-related decorators:
- PermissionDecorators: @has_permission, @require_role decorators
- AuditDecorators: Permission audit decorators
"""

# Import decorators
from .permission_decorators import has_permission

__all__ = [
    'has_permission',
]
