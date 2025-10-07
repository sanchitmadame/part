# Permission System Migration Guide

This guide covers migrating from the legacy `permission_and_roles` system to the new unified permissions module.

## Overview

The migration consolidates:
- Legacy admin permissions (`RoleSubAdmin`, `RoleSubResource`) → New admin system
- Legacy family members (`FamilyMemberUsers`, `RoleGroup`) → Relationship system
- Legacy decorators (`@restrict_subresource_access`) → New decorators (`@has_permission`)

## Pre-Migration Checklist

1. **Backup Database**
   ```bash
   pg_dump partment_db > backup_$(date +%Y%m%d_%H%M%S).sql
   ```

2. **Run Compatibility Analysis**
   ```bash
   python manage.py shell -c "
   from apps.permissions.data_migrations.migrate_permission_mappings import analyze_compatibility
   analyze_compatibility(dry_run=True)
   "
   ```

3. **Verify New System**
   ```bash
   python manage.py test apps.permissions
   ```

## Migration Steps

### Step 1: Admin Permission Migration

```bash
# Dry run first
python manage.py shell -c "
from apps.permissions.data_migrations.migrate_admin_permissions import migrate_admin_permissions
migrate_admin_permissions(dry_run=True)
"

# Run actual migration
python manage.py shell -c "
from apps.permissions.data_migrations.migrate_admin_permissions import migrate_admin_permissions
migrate_admin_permissions(dry_run=False)
"
```

**What this migrates:**
- `RoleSubAdmin` records → `UserRole` records
- Legacy role mappings → New admin roles
- Permission JSON → Structured permissions

### Step 2: Family Member Migration

```bash
# Dry run first
python manage.py shell -c "
from apps.permissions.data_migrations.migrate_family_members import migrate_family_members
migrate_family_members(dry_run=True)
"

# Run actual migration
python manage.py shell -c "
from apps.permissions.data_migrations.migrate_family_members import migrate_family_members
migrate_family_members(dry_run=False)
"
```

**What this migrates:**
- `FamilyMemberUsers` → `Relationship` (type=FAMILY)
- `RoleGroup` permissions → Relationship permissions
- Status mapping → New status system

### Step 3: Code Updates

Update imports across codebase:

**Before:**
```python
from apps.permission_and_roles.decorators import restrict_subresource_access
from apps.permission_and_roles.models import RoleSubAdmin
```

**After:**
```python
from apps.permissions.decorators import has_permission
from apps.permissions.models import UserRole
```

**Decorator Updates:**
```python
# Before
@restrict_subresource_access('user_management')
def some_view(request):
    pass

# After
@has_permission('user_management', 'view')
def some_view(request):
    pass
```

### Step 4: URL Updates

Update URL patterns:

**Before:**
```python
path("permission_and_roles/", include("apps.permission_and_roles.urls")),
```

**After:**
```python
path("permissions/", include("apps.permissions.urls")),
```

### Step 5: Settings Updates

Update Django settings:

**Remove from INSTALLED_APPS:**
```python
# 'apps.permission_and_roles',  # Remove this
```

**Add to INSTALLED_APPS:**
```python
'apps.permissions.apps.PermissionsConfig',
```

## Post-Migration Verification

### 1. Admin Functionality Test
```bash
python manage.py shell -c "
from apps.permissions.services import AdminService
service = AdminService()
roles = service.get_available_admin_roles()
print(f'Available roles: {len(roles)}')
"
```

### 2. Relationship Functionality Test
```bash
python manage.py shell -c "
from apps.permissions.models import Relationship
count = Relationship.objects.filter(relationship_type='FAMILY').count()
print(f'Family relationships: {count}')
"
```

### 3. Permission Decorator Test
```bash
python manage.py shell -c "
from apps.permissions.decorators import has_permission
print('Permission decorators imported successfully')
"
```

## Data Validation

### Admin Permission Validation
```sql
-- Check admin role assignments
SELECT u.primary_email, ur.role_name, ur.is_active
FROM accounts_user u
JOIN accounts_userrole ur ON u.user_id = ur.user_id
WHERE ur.is_active = true;
```

### Relationship Validation
```sql
-- Check family relationships
SELECT 
    i.primary_email as initiator,
    t.primary_email as target,
    r.relationship_type,
    r.status
FROM relationships_relationship r
JOIN accounts_user i ON r.initiator_id = i.user_id
JOIN accounts_user t ON r.target_id = t.user_id
WHERE r.relationship_type = 'FAMILY';
```

## Rollback Procedure

If migration needs to be rolled back:

1. **Restore Database Backup**
   ```bash
   psql partment_db < backup_YYYYMMDD_HHMMSS.sql
   ```

2. **Revert Settings Changes**
   - Remove permissions app from INSTALLED_APPS
   - Add back permission_and_roles app

3. **Revert URL Changes**
   - Restore legacy URL patterns

## Common Issues

### Issue: Import Errors
**Problem:** `ModuleNotFoundError: No module named 'apps.permission_and_roles'`
**Solution:** Update all imports to use new permissions module

### Issue: Permission Denied
**Problem:** Users can't access previously accessible endpoints
**Solution:** Verify role migration and permission mappings

### Issue: Family Members Not Found
**Problem:** Family member queries return empty results
**Solution:** Check relationship migration and update queries to use Relationship model

## Performance Considerations

- **Index Creation:** New models have proper indexes for performance
- **Query Optimization:** New permission checks are more efficient
- **Caching:** Consider adding permission caching for high-traffic endpoints

## Support

For migration issues:
1. Check migration logs in `data_migrations/logs/`
2. Run compatibility analysis script
3. Verify database constraints and foreign keys
4. Test API endpoints with different user roles

## Migration Timeline

**Recommended approach:**
1. **Week 1:** Run migration scripts in staging environment
2. **Week 2:** Update code imports and test thoroughly
3. **Week 3:** Deploy to production during maintenance window
4. **Week 4:** Monitor and cleanup legacy references

**Maintenance window requirements:**
- 2-4 hours for migration execution
- Database backup and restore capabilities
- Ability to rollback code changes quickly
