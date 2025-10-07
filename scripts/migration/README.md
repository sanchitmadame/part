# UUID Migration Workflow

## Complete Migration Process

### 1. Comment UUID field from model
First, comment out the `user_uuid` field in `apps/users/models.py`:
```python
# user_uuid = models.UUIDField(null=True, blank=True, unique=True, db_index=True, help_text='UUID for migration to accounts.User model')
```

### 2. Run fix duplicate email script
```bash
python scripts/migration/fix_duplicate_email.py
```

Un comment the `user_uuid` field in `apps/users/models.py`:
```python
user_uuid = models.UUIDField(null=True, blank=True, unique=True, db_index=True, help_text='UUID for migration to accounts.User model')
```

### 3. Run Django migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Dry run the UUID migration
```bash
python scripts/migration/migrate_userauth.py --dry-run
```

### 5. Run the actual UUID migration
```bash
python scripts/migration/migrate_userauth.py
```

## Migration Script Options

### Dry Run (Test Only)
```bash
python scripts/migration/migrate_userauth.py --dry-run
```

### With Database Backup
```bash
python scripts/migration/migrate_userauth.py --backup-db
```

### Specify Database Name
```bash
python scripts/migration/migrate_userauth.py --db-name mydb
```

### Specify Table Name
```bash
python scripts/migration/migrate_userauth.py --table-name userapp_userauth
```

### Combined Options
```bash
python scripts/migration/migrate_userauth.py --db-name stg3 --backup-db --dry-run
```

## Check Logs
```bash
ls scripts/migration/logs/
tail -f scripts/migration/logs/uuid_migration_*.log
```
