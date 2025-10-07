# Permissions Module

This module consolidates all permission-related functionality for the Partment API, including admin permissions, user relationships, and data migrations from the legacy permission system.

## Overview

The permissions module provides:
- **Admin Permission Management**: Role-based access control for admin users
- **User Relationships**: Family member and other user relationship management
- **Permission Decorators**: Function and class-based permission enforcement
- **Data Migrations**: Scripts to migrate from legacy permission system
- **Audit Logging**: Complete audit trail for permission changes

## Architecture

```
apps/permissions/
├── models/           # Data models (UserRole, Relationship, etc.)
├── services/         # Business logic services
├── views/           # REST API endpoints
├── serializers/     # Data serialization
├── decorators/      # Permission decorators (@has_permission, etc.)
├── permissions/     # DRF permission classes
├── urls/           # URL routing
├── data_migrations/ # Legacy data migration scripts
├── management/     # Django management commands
└── tests/          # Test cases
```

## Key Features

### Admin Permissions
- 7 predefined admin roles (Super Admin, User Manager, etc.)
- Granular permission system with resource-action mapping
- Admin user creation and management APIs
- Role assignment and suspension functionality

### User Relationships
- Family member relationship management
- Multi-type relationships (FAMILY, FRIEND, STAFF_TO_CUSTOMER, etc.)
- Status management (INVITED, ACCEPTED, DECLINED, REVOKED)
- JSON-based permission storage for relationships

### Permission Enforcement
- `@has_permission(resource, action)` decorator
- `@require_role(role_name)` decorator
- DRF permission classes for API endpoints
- JWT claims integration

### Data Migration
- Complete migration from legacy `permission_and_roles` system
- Admin permission migration with role mapping
- Family member data migration to relationships
- Compatibility analysis and validation

## Usage Examples

### Admin Permission Check
```python
from apps.permissions.decorators import has_permission

@has_permission('user_management', 'create')
def create_user_view(request):
    # Only users with user_management.create permission can access
    pass
```

### Relationship Management
```python
from apps.permissions.services import RelationshipService

service = RelationshipService()
relationship = service.create_family_relationship(
    initiator=user1,
    target=user2,
    permissions={'booking': ['view', 'create']}
)
```

### Data Migration
```bash
# Migrate admin permissions
python manage.py migrate_permissions --type=admin --dry-run

# Migrate family members
python manage.py migrate_permissions --type=family --dry-run

# Run actual migration
python manage.py migrate_permissions --type=all
```

## API Endpoints

### Admin Management
- `GET /api/v3/permissions/admin/users/` - List admin users
- `POST /api/v3/permissions/admin/users/create/` - Create admin user
- `PUT /api/v3/permissions/admin/users/{id}/` - Update admin user
- `POST /api/v3/permissions/admin/users/{id}/suspend/` - Suspend admin user
- `GET /api/v3/permissions/admin/roles/` - List available roles

### Relationships
- `GET /api/v3/permissions/relationships/` - List user relationships
- `POST /api/v3/permissions/relationships/` - Create relationship
- `PUT /api/v3/permissions/relationships/{id}/` - Update relationship
- `DELETE /api/v3/permissions/relationships/{id}/` - Delete relationship

## Migration from Legacy System

This module replaces the legacy `permission_and_roles` app with:
- Modern Django architecture
- RESTful API design
- Comprehensive test coverage
- Audit logging
- Better performance and maintainability

See `docs/migration_guide.md` for detailed migration instructions.

## Testing

```bash
# Run all permission tests
python manage.py test apps.permissions

# Run specific test modules
python manage.py test apps.permissions.tests.test_admin_permissions
python manage.py test apps.permissions.tests.test_relationships
```

## Contributing

When adding new permission functionality:
1. Add models to `models/` directory
2. Implement business logic in `services/`
3. Create API views in `views/`
4. Add URL patterns in `urls/`
5. Write comprehensive tests in `tests/`
6. Update this documentation
