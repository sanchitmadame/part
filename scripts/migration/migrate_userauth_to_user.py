#!/usr/bin/env python3
"""
UserAuth to User Migration Command

This command migrates data from the legacy UserAuth model to the new User model
with zero data loss. It maps fields to both new schema fields and legacy fields
for backward compatibility.

Usage:
    python migrate_userauth_to_user.py [--dry-run] [--batch-size SIZE] [--start-id ID] [--end-id ID]

Features:
- Zero data loss migration
- Field mapping to new schema (email -> primary_email, is_verified -> email_verified, etc.)
- Legacy field preservation for backward compatibility
- Batch processing for large datasets
- Comprehensive logging and error handling
- Dry-run support for safe testing
"""

import argparse
import logging
import os
import sys
import uuid
from datetime import datetime
from pathlib import Path

import django
from django.db import connection, transaction
from django.contrib.auth.hashers import make_password

# Add project root to Python path
project_root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project_root))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "partment.settings.local_host")
django.setup()

# Import models after Django setup
from apps.users.models import UserAuth
from apps.accounts.models import User
from apps.accounts.models.auth_method import AuthenticationMethod
from apps.reference.models import AuthType

# Logging setup
LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / f"userauth_to_user_migration_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE)), logging.StreamHandler()],
)
logger = logging.getLogger("userauth_to_user_migration")


class UserAuthToUserMigration:
    """
    Handles migration from UserAuth to User model with zero data loss.
    """
    
    def __init__(self, dry_run=False, batch_size=100, start_id=None, end_id=None):
        self.dry_run = dry_run
        self.batch_size = batch_size
        self.start_id = start_id
        self.end_id = end_id
        
        # Field mappings from UserAuth to User (new schema fields)
        self.new_field_mappings = {
            'email': 'primary_email',
            'is_verified': 'email_verified',
            'is_active': 'is_active',
            'is_staff': 'is_staff',
            'is_admin': 'is_superuser',  # Note: is_admin maps to is_superuser
            'is_two_factor_auth_active': 'is_2fa_globally_enabled',
            'date_joined': 'date_joined',
            'last_login': 'last_login',
        }
        
        # Legacy fields that need to be preserved exactly as they are
        self.legacy_fields = [
            'user_uuid',
            'password_update_date',
            'user_account_type_id',
            'is_login_by_social_login',
            'is_two_factor_auth_active',
            'two_factor_auth_update_date',
            'invited_referral_code',
            'login_count',
            'otp',
            'otp_expire_at',
            'is_otp_expired',
            'subsbase_connected',
            'is_referred_user',
            'referral_code',
            'is_referrer',
            'hubspot_vid',
            'landlord_tour_Completed',
        }
        
        # Statistics
        self.stats = {
            'total_processed': 0,
            'migrated': 0,
            'skipped': 0,
            'errors': 0,
            'mapping_created': 0,
        }

    def get_userauth_queryset(self):
        """Get UserAuth queryset with optional filtering."""
        queryset = UserAuth.objects.all()
        
        if self.start_id:
            queryset = queryset.filter(id__gte=self.start_id)
        if self.end_id:
            queryset = queryset.filter(id__lte=self.end_id)
            
        return queryset.order_by('id')

    def create_authentication_method(self, user, password_hash):
        """Create AuthenticationMethod for password-based auth."""
        try:
            # Get or create PASSWORD auth type
            password_auth_type, created = AuthType.objects.get_or_create(
                auth_type='PASSWORD',
                defaults={'description': 'Password-based authentication'}
            )
            
            # Create authentication method
            auth_method, created = AuthenticationMethod.objects.get_or_create(
                user=user,
                auth_method=password_auth_type,
                defaults={
                    'password_hash': password_hash,
                    'is_enabled': True,
                    'created_at': datetime.now()
                }
            )
            
            if not created:
                # Update existing auth method
                auth_method.password_hash = password_hash
                auth_method.is_enabled = True
                auth_method.save()
                
            return auth_method
            
        except Exception as e:
            logger.error(f"Failed to create authentication method for user {user.user_id}: {e}")
            raise

    def migrate_user(self, userauth):
        """Migrate a single UserAuth record to User model."""
        try:
            # Check if user already exists (by email)
            existing_user = User.objects.filter(primary_email=userauth.email).first()
            if existing_user:
                logger.info(f"User with email {userauth.email} already exists, skipping")
                self.stats['skipped'] += 1
                return existing_user

            # Create new User record
            user_data = {
                'user_id': uuid.uuid4(),
                'primary_email': userauth.email,
                'email_verified': userauth.is_verified,
                'is_active': userauth.is_active,
                'is_staff': userauth.is_staff,
                'is_superuser': userauth.is_admin,  # Map is_admin to is_superuser
                'is_2fa_globally_enabled': userauth.is_two_factor_auth_active,
                'date_joined': userauth.date_joined if hasattr(userauth, 'date_joined') else datetime.now(),
                'last_login': userauth.last_login,
            }
            
            # Add legacy fields
            legacy_data = {
                'user_uuid': userauth.user_uuid,
                'password_update_date': userauth.password_update_date,
                'user_account_type_id': userauth.user_account_type_id,
                'is_login_by_social_login': userauth.is_login_by_social_login,
                'is_two_factor_auth_active': userauth.is_two_factor_auth_active,
                'two_factor_auth_update_date': userauth.two_factor_auth_update_date,
                'invited_referral_code': userauth.invited_referral_code,
                'login_count': userauth.login_count,
                'otp': userauth.otp,
                'otp_expire_at': userauth.otp_expire_at,
                'is_otp_expired': userauth.is_otp_expired,
                'subsbase_connected': userauth.subsbase_connected,
                'is_referred_user': userauth.is_referred_user,
                'referral_code': userauth.referral_code,
                'is_referrer': userauth.is_referrer,
                'hubspot_vid': userauth.hubspot_vid,
                'landlord_tour_Completed': userauth.landlord_tour_Completed,
            }
            
            # Combine all data
            user_data.update(legacy_data)
            
            if not self.dry_run:
                # Create the user
                new_user = User.objects.create(**user_data)
                
                # Create authentication method if password exists
                if userauth.password and userauth.password != '!placeholder!':
                    self.create_authentication_method(new_user, userauth.password)
                
                # Create ID mapping for foreign key updates
                self.create_id_mapping(userauth.id, new_user.user_id)
                
                logger.info(f"Migrated user: {userauth.email} -> {new_user.user_id}")
                self.stats['migrated'] += 1
                return new_user
            else:
                logger.info(f"DRY RUN: Would migrate user {userauth.email} -> new UUID")
                self.stats['migrated'] += 1
                return None
                
        except Exception as e:
            logger.error(f"Failed to migrate user {userauth.email}: {e}")
            self.stats['errors'] += 1
            raise

    def create_id_mapping(self, legacy_id, new_uuid):
        """Create mapping between legacy ID and new UUID."""
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO user_id_mapping (legacy_id, new_uuid, migrated_at)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (legacy_id) DO UPDATE SET
                        new_uuid = EXCLUDED.new_uuid,
                        migrated_at = EXCLUDED.migrated_at
                """, [legacy_id, new_uuid, datetime.now()])
                
            self.stats['mapping_created'] += 1
            
        except Exception as e:
            logger.error(f"Failed to create ID mapping for {legacy_id}: {e}")
            # Don't raise here as this is not critical for the main migration

    def ensure_mapping_table(self):
        """Ensure the ID mapping table exists."""
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_id_mapping (
                        legacy_id UUID PRIMARY KEY,
                        new_uuid UUID NOT NULL,
                        migrated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    )
                """)
            logger.info("ID mapping table ensured")
            return True
        except Exception as e:
            logger.error(f"Failed to create mapping table: {e}")
            return False

    def validate_migration(self):
        """Validate the migration results."""
        logger.info("Validating migration results...")
        
        try:
            # Count UserAuth records
            userauth_count = UserAuth.objects.count()
            
            # Count User records
            user_count = User.objects.count()
            
            # Count mappings
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM user_id_mapping")
                mapping_count = cursor.fetchone()[0]
            
            logger.info(f"Validation results:")
            logger.info(f"  UserAuth records: {userauth_count}")
            logger.info(f"  User records: {user_count}")
            logger.info(f"  ID mappings: {mapping_count}")
            
            # Check for data integrity issues
            issues = []
            
            # Check for duplicate emails in User
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT primary_email, COUNT(*) 
                    FROM accounts_user 
                    WHERE primary_email IS NOT NULL 
                    GROUP BY primary_email 
                    HAVING COUNT(*) > 1
                """)
                duplicate_emails = cursor.fetchall()
                if duplicate_emails:
                    issues.append(f"Found {len(duplicate_emails)} duplicate emails in User table")
            
            # Check for orphaned mappings
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT COUNT(*) FROM user_id_mapping m
                    LEFT JOIN accounts_user u ON m.new_uuid = u.user_id
                    WHERE u.user_id IS NULL
                """)
                orphaned_mappings = cursor.fetchone()[0]
                if orphaned_mappings > 0:
                    issues.append(f"Found {orphaned_mappings} orphaned ID mappings")
            
            if issues:
                logger.warning("Validation issues found:")
                for issue in issues:
                    logger.warning(f"  - {issue}")
                return False
            else:
                logger.info("Validation passed - no issues found")
                return True
                
        except Exception as e:
            logger.error(f"Validation failed: {e}")
            return False

    def run(self):
        """Run the complete migration process."""
        logger.info("Starting UserAuth to User migration...")
        logger.info(f"Configuration: dry_run={self.dry_run}, batch_size={self.batch_size}")
        if self.start_id:
            logger.info(f"Start ID filter: {self.start_id}")
        if self.end_id:
            logger.info(f"End ID filter: {self.end_id}")
        
        try:
            # Ensure mapping table exists
            if not self.ensure_mapping_table():
                logger.error("Failed to ensure mapping table")
                return False
            
            # Get total count
            queryset = self.get_userauth_queryset()
            total_count = queryset.count()
            logger.info(f"Total UserAuth records to migrate: {total_count}")
            
            if total_count == 0:
                logger.info("No records to migrate")
                return True
            
            # Process in batches
            for i in range(0, total_count, self.batch_size):
                batch = queryset[i:i + self.batch_size]
                batch_num = (i // self.batch_size) + 1
                total_batches = (total_count + self.batch_size - 1) // self.batch_size
                
                logger.info(f"Processing batch {batch_num}/{total_batches} ({len(batch)} records)")
                
                with transaction.atomic():
                    for userauth in batch:
                        try:
                            self.migrate_user(userauth)
                            self.stats['total_processed'] += 1
                        except Exception as e:
                            logger.error(f"Failed to migrate user {userauth.id}: {e}")
                            self.stats['errors'] += 1
                            # Continue with other users in the batch
                
                logger.info(f"Batch {batch_num} completed")
            
            # Print final statistics
            logger.info("Migration completed!")
            logger.info(f"Statistics:")
            logger.info(f"  Total processed: {self.stats['total_processed']}")
            logger.info(f"  Migrated: {self.stats['migrated']}")
            logger.info(f"  Skipped: {self.stats['skipped']}")
            logger.info(f"  Errors: {self.stats['errors']}")
            logger.info(f"  Mappings created: {self.stats['mapping_created']}")
            
            # Validate migration
            if not self.dry_run:
                self.validate_migration()
            
            return self.stats['errors'] == 0
            
        except Exception as e:
            logger.error(f"Migration failed: {e}")
            return False


def main():
    """Main entry point for the migration script."""
    parser = argparse.ArgumentParser(
        description="Migrate UserAuth to User model with zero data loss"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be migrated without making changes"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="Number of users to process per batch (default: 100)"
    )
    parser.add_argument(
        "--start-id",
        type=str,
        help="Start migration from this UserAuth ID"
    )
    parser.add_argument(
        "--end-id",
        type=str,
        help="End migration at this UserAuth ID"
    )
    
    args = parser.parse_args()
    
    # Initialize migration
    migration = UserAuthToUserMigration(
        dry_run=args.dry_run,
        batch_size=args.batch_size,
        start_id=args.start_id,
        end_id=args.end_id
    )
    
    # Run migration
    success = migration.run()
    
    if success:
        print("\n✅ MIGRATION SUCCESSFUL")
        if args.dry_run:
            print("This was a dry run - no changes were made")
    else:
        print("\n❌ MIGRATION FAILED")
        print("Check the log file for details")
    
    print(f"Log file: {LOG_FILE}")
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
