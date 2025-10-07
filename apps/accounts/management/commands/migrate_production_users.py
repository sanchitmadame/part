"""
Production User Migration Command

This command migrates legacy UserAuth (bigint) to new User (UUID) model
for production environments with data preservation and rollback capability.
"""

import uuid
import logging
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction, connection
from django.utils import timezone
from django.contrib.auth import get_user_model

User = get_user_model()

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Migrate legacy UserAuth to new User model for production'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be migrated without making changes',
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=1000,
            help='Number of records to process in each batch (default: 1000)',
        )
        parser.add_argument(
            '--validate-only',
            action='store_true',
            help='Only validate data without migration',
        )
        parser.add_argument(
            '--rollback',
            action='store_true',
            help='Rollback migration (remove new users created by this command)',
        )

    def handle(self, *args, **options):
        self.dry_run = options['dry_run']
        self.batch_size = options['batch_size']
        self.validate_only = options['validate_only']
        self.rollback = options['rollback']

        if self.rollback:
            self.handle_rollback()
            return

        if self.validate_only:
            self.validate_legacy_data()
            return

        self.stdout.write(
            self.style.SUCCESS('Starting production user migration...')
        )

        # Check if we're in production mode
        if not self.is_production_environment():
            raise CommandError(
                'This command should only be run in production environment'
            )

        # Validate before migration
        self.validate_legacy_data()

        if self.dry_run:
            self.stdout.write(
                self.style.WARNING('DRY RUN MODE - No changes will be made')
            )

        # Perform migration
        try:
            id_mapping = self.migrate_users()
            self.stdout.write(
                self.style.SUCCESS(f'Successfully migrated {len(id_mapping)} users')
            )
            
            if not self.dry_run:
                self.save_id_mapping(id_mapping)
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Migration failed: {str(e)}')
            )
            raise

    def is_production_environment(self):
        """Check if we're in production environment"""
        from django.conf import settings
        
        # Check various production indicators
        production_indicators = [
            not settings.DEBUG,
            hasattr(settings, 'ENVIRONMENT') and settings.ENVIRONMENT == 'production',
            hasattr(settings, 'DATABASE_URL') and 'localhost' not in settings.DATABASE_URL,
        ]
        
        return any(production_indicators)

    def validate_legacy_data(self):
        """Validate legacy data before migration"""
        self.stdout.write('Validating legacy data...')
        
        # Check if legacy tables exist
        if not self.legacy_tables_exist():
            raise CommandError('Legacy UserAuth table does not exist')
        
        # Check for data integrity issues
        issues = self.find_data_issues()
        if issues:
            self.stdout.write(
                self.style.WARNING(f'Found {len(issues)} data issues:')
            )
            for issue in issues:
                self.stdout.write(f'  - {issue}')
            
            if not self.dry_run:
                response = input('Continue with migration? (y/N): ')
                if response.lower() != 'y':
                    raise CommandError('Migration cancelled due to data issues')

    def legacy_tables_exist(self):
        """Check if legacy UserAuth table exists"""
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'users_userauth'
                );
            """)
            return cursor.fetchone()[0]

    def find_data_issues(self):
        """Find potential data issues before migration"""
        issues = []
        
        with connection.cursor() as cursor:
            # Check for duplicate emails
            cursor.execute("""
                SELECT email, COUNT(*) 
                FROM users_userauth 
                WHERE email IS NOT NULL 
                GROUP BY email 
                HAVING COUNT(*) > 1
            """)
            duplicate_emails = cursor.fetchall()
            
            if duplicate_emails:
                issues.append(f'Found {len(duplicate_emails)} duplicate emails')
            
            # Check for duplicate phones
            cursor.execute("""
                SELECT phone, COUNT(*) 
                FROM users_userauth 
                WHERE phone IS NOT NULL 
                GROUP BY phone 
                HAVING COUNT(*) > 1
            """)
            duplicate_phones = cursor.fetchall()
            
            if duplicate_phones:
                issues.append(f'Found {len(duplicate_phones)} duplicate phones')
            
            # Check for orphaned profile records
            cursor.execute("""
                SELECT COUNT(*) 
                FROM users_profiletable p 
                LEFT JOIN users_userauth u ON p.user_auth_id = u.id 
                WHERE u.id IS NULL
            """)
            orphaned_profiles = cursor.fetchone()[0]
            
            if orphaned_profiles > 0:
                issues.append(f'Found {orphaned_profiles} orphaned profile records')
        
        return issues

    def migrate_users(self):
        """Migrate UserAuth records to User model"""
        id_mapping = {}
        
        # Get total count
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM users_userauth")
            total_users = cursor.fetchone()[0]
        
        self.stdout.write(f'Total users to migrate: {total_users}')
        
        # Process in batches
        for offset in range(0, total_users, self.batch_size):
            batch_mapping = self.migrate_user_batch(offset, self.batch_size)
            id_mapping.update(batch_mapping)
            
            self.stdout.write(
                f'Processed {min(offset + self.batch_size, total_users)}/{total_users} users'
            )
        
        return id_mapping

    def migrate_user_batch(self, offset, batch_size):
        """Migrate a batch of users"""
        batch_mapping = {}
        
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT id, email, phone, is_active, is_staff, is_superuser, 
                       date_joined, last_login, password
                FROM users_userauth 
                ORDER BY id 
                LIMIT %s OFFSET %s
            """, [batch_size, offset])
            
            users = cursor.fetchall()
        
        for user_data in users:
            try:
                if not self.dry_run:
                    new_user_id = self.create_new_user(user_data)
                    batch_mapping[user_data[0]] = new_user_id
                else:
                    # For dry run, just show what would be created
                    self.stdout.write(
                        f'Would create user: {user_data[1]} (legacy_id: {user_data[0]})'
                    )
                    batch_mapping[user_data[0]] = str(uuid.uuid4())  # Dummy UUID
                    
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'Failed to migrate user {user_data[0]}: {str(e)}'
                    )
                )
                if not self.dry_run:
                    # Log error but continue with other users
                    logger.error(f'User migration failed for ID {user_data[0]}: {str(e)}')
        
        return batch_mapping

    def create_new_user(self, user_data):
        """Create new User record from legacy data"""
        legacy_id, email, phone, is_active, is_staff, is_superuser, date_joined, last_login, password = user_data
        
        # Generate new UUID
        new_user_id = uuid.uuid4()
        
        # Create new user
        with transaction.atomic():
            # Insert into new user table
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO accounts_user (
                        user_id, primary_email, primary_phone, is_active, 
                        is_staff, is_superuser, date_joined, last_login, password
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, [
                    new_user_id, email, phone, is_active, is_staff, 
                    is_superuser, date_joined, last_login, password
                ])
        
        return new_user_id

    def save_id_mapping(self, id_mapping):
        """Save ID mapping for later use in foreign key updates"""
        # Create mapping table if it doesn't exist
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_id_mapping (
                    legacy_id BIGINT PRIMARY KEY,
                    new_uuid UUID NOT NULL,
                    migrated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                )
            """)
            
            # Insert mappings
            for legacy_id, new_uuid in id_mapping.items():
                cursor.execute("""
                    INSERT INTO user_id_mapping (legacy_id, new_uuid)
                    VALUES (%s, %s)
                    ON CONFLICT (legacy_id) DO UPDATE SET
                        new_uuid = EXCLUDED.new_uuid,
                        migrated_at = NOW()
                """, [legacy_id, new_uuid])

    def handle_rollback(self):
        """Rollback migration by removing newly created users"""
        if self.dry_run:
            self.stdout.write(
                self.style.WARNING('DRY RUN: Would rollback migration')
            )
            return
        
        self.stdout.write('Rolling back migration...')
        
        # Remove users created by this migration
        with connection.cursor() as cursor:
            cursor.execute("""
                DELETE FROM accounts_user 
                WHERE user_id IN (
                    SELECT new_uuid FROM user_id_mapping
                )
            """)
            
            # Remove mapping table
            cursor.execute("DROP TABLE IF EXISTS user_id_mapping")
        
        self.stdout.write(
            self.style.SUCCESS('Rollback completed successfully')
        ) 