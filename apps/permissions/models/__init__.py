"""
Permission Models.

This module contains all permission-related models:
- PermissionLog: Audit trail for permission changes
"""

# Import models
from .permission_log import PermissionLog

__all__ = [
    'PermissionLog',
]
