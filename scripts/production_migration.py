#!/usr/bin/env python3
"""
Production Migration Orchestration Script

This script orchestrates the complete migration from UserAuth (bigint) to User (UUID)
for production environments. It includes safety checks, rollback capabilities, and
comprehensive monitoring.
"""

import os
import sys
import time
import logging
import subprocess
from datetime import datetime
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'partment.settings.production')
import django
django.setup()

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('migration.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class ProductionMigration:
    """Production migration orchestrator"""
    
    def __init__(self):
        self.start_time = datetime.now()
        self.migration_log = []
        self.rollback_points = []
        
    def log_step(self, step, status, details=None):
        """Log a migration step"""
        timestamp = datetime.now()
        log_entry = {
            'timestamp': timestamp,
            'step': step,
            'status': status,
            'details': details
        }
        self.migration_log.append(log_entry)
        
        logger.info(f"Step: {step} - Status: {status}")
        if details:
            logger.info(f"Details: {details}")
    
    def create_backup(self):
        """Create database backup before migration"""
        logger.info("Creating database backup...")
        
        try:
            # Get database settings
            from django.conf import settings
            db_settings = settings.DATABASES['default']
            
            # Create backup filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = f"backup_pre_migration_{timestamp}.sql"
            
            # Create pg_dump command
            cmd = [
                'pg_dump',
                '-h', db_settings['HOST'],
                '-p', str(db_settings['PORT']),
                '-U', db_settings['USER'],
                '-d', db_settings['NAME'],
                '-f', backup_file
            ]
            
            # Set password environment variable
            env = os.environ.copy()
            env['PGPASSWORD'] = db_settings['PASSWORD']
            
            # Execute backup
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            
            if result.returncode == 0:
                self.log_step('backup', 'success', f'Backup created: {backup_file}')
                return backup_file
            else:
                self.log_step('backup', 'failed', result.stderr)
                raise Exception(f"Backup failed: {result.stderr}")
                
        except Exception as e:
            self.log_step('backup', 'failed', str(e))
            raise
    
    def validate_environment(self):
        """Validate that we're in a production environment"""
        logger.info("Validating environment...")
        
        try:
            from django.conf import settings
            
            # Check if we're in production
            if settings.DEBUG:
                raise Exception("Cannot run migration in DEBUG mode")
            
            # Check if legacy tables exist
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'users_userauth'
                    );
                """)
                legacy_exists = cursor.fetchone()[0]
                
                if not legacy_exists:
                    raise Exception("Legacy UserAuth table does not exist")
            
            self.log_step('environment_validation', 'success')
            
        except Exception as e:
            self.log_step('environment_validation', 'failed', str(e))
            raise
    
    def run_pre_migration_checks(self):
        """Run pre-migration validation checks"""
        logger.info("Running pre-migration checks...")
        
        try:
            # Run validation command
            call_command('migrate_production_users', '--validate-only')
            self.log_step('pre_migration_checks', 'success')
            
        except CommandError as e:
            self.log_step('pre_migration_checks', 'failed', str(e))
            raise
    
    def migrate_users(self, dry_run=False):
        """Migrate UserAuth to User model"""
        logger.info("Starting user migration...")
        
        try:
            # Run user migration
            call_command('migrate_production_users', dry_run=dry_run)
            self.log_step('user_migration', 'success')
            
        except CommandError as e:
            self.log_step('user_migration', 'failed', str(e))
            raise
    
    def update_foreign_keys(self, dry_run=False):
        """Update foreign key references"""
        logger.info("Updating foreign key references...")
        
        try:
            # Run foreign key update
            call_command('update_foreign_keys', dry_run=dry_run)
            self.log_step('foreign_key_update', 'success')
            
        except CommandError as e:
            self.log_step('foreign_key_update', 'failed', str(e))
            raise
    
    def verify_migration(self):
        """Verify migration integrity"""
        logger.info("Verifying migration...")
        
        try:
            # Run verification
            call_command('verify_migration', detailed=True)
            self.log_step('migration_verification', 'success')
            
        except CommandError as e:
            self.log_step('migration_verification', 'failed', str(e))
            raise
    
    def switch_to_new_model(self):
        """Switch AUTH_USER_MODEL to new User model"""
        logger.info("Switching to new User model...")
        
        try:
            # This would require updating settings and restarting the application
            # For now, we'll just log this step
            self.log_step('model_switch', 'pending', 'Manual step required')
            
            logger.warning("""
            Manual step required:
            1. Update AUTH_USER_MODEL = "accounts.User" in settings
            2. Restart the application
            3. Run final cleanup migrations
            """)
            
        except Exception as e:
            self.log_step('model_switch', 'failed', str(e))
            raise
    
    def cleanup_legacy_data(self):
        """Clean up legacy data after successful migration"""
        logger.info("Cleaning up legacy data...")
        
        try:
            # This would remove legacy tables and fields
            # For safety, we'll just log this step
            self.log_step('legacy_cleanup', 'pending', 'Manual step required')
            
            logger.warning("""
            Manual cleanup required:
            1. Remove legacy UserAuth and ProfileTable tables
            2. Remove old foreign key columns
            3. Clean up migration tracking tables
            """)
            
        except Exception as e:
            self.log_step('legacy_cleanup', 'failed', str(e))
            raise
    
    def rollback_migration(self):
        """Rollback the migration"""
        logger.info("Rolling back migration...")
        
        try:
            # Run rollback command
            call_command('migrate_production_users', rollback=True)
            self.log_step('rollback', 'success')
            
        except CommandError as e:
            self.log_step('rollback', 'failed', str(e))
            raise
    
    def generate_report(self):
        """Generate migration report"""
        logger.info("Generating migration report...")
        
        report_file = f"migration_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        
        with open(report_file, 'w') as f:
            f.write("PRODUCTION MIGRATION REPORT\n")
            f.write("=" * 50 + "\n\n")
            
            f.write(f"Migration Start: {self.start_time}\n")
            f.write(f"Migration End: {datetime.now()}\n")
            f.write(f"Duration: {datetime.now() - self.start_time}\n\n")
            
            f.write("MIGRATION STEPS:\n")
            f.write("-" * 20 + "\n")
            
            for log_entry in self.migration_log:
                f.write(f"{log_entry['timestamp']} - {log_entry['step']}: {log_entry['status']}\n")
                if log_entry['details']:
                    f.write(f"  Details: {log_entry['details']}\n")
                f.write("\n")
            
            # Summary
            total_steps = len(self.migration_log)
            successful_steps = sum(1 for entry in self.migration_log if entry['status'] == 'success')
            failed_steps = sum(1 for entry in self.migration_log if entry['status'] == 'failed')
            
            f.write("SUMMARY:\n")
            f.write("-" * 10 + "\n")
            f.write(f"Total Steps: {total_steps}\n")
            f.write(f"Successful: {successful_steps}\n")
            f.write(f"Failed: {failed_steps}\n")
            f.write(f"Success Rate: {(successful_steps/total_steps)*100:.1f}%\n")
        
        self.log_step('report_generation', 'success', f'Report saved: {report_file}')
        return report_file
    
    def run_full_migration(self, dry_run=False):
        """Run the complete migration process"""
        logger.info("Starting full production migration...")
        
        try:
            # Step 1: Environment validation
            self.validate_environment()
            
            # Step 2: Create backup
            backup_file = self.create_backup()
            
            # Step 3: Pre-migration checks
            self.run_pre_migration_checks()
            
            # Step 4: Migrate users
            self.migrate_users(dry_run=dry_run)
            
            # Step 5: Update foreign keys
            self.update_foreign_keys(dry_run=dry_run)
            
            # Step 6: Verify migration
            self.verify_migration()
            
            # Step 7: Switch to new model (manual step)
            self.switch_to_new_model()
            
            # Step 8: Cleanup (manual step)
            self.cleanup_legacy_data()
            
            # Generate report
            report_file = self.generate_report()
            
            logger.info(f"Migration completed successfully! Report: {report_file}")
            
        except Exception as e:
            logger.error(f"Migration failed: {str(e)}")
            self.log_step('migration', 'failed', str(e))
            
            # Generate failure report
            self.generate_report()
            
            raise


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Production Migration Script')
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Run migration in dry-run mode (no changes made)'
    )
    parser.add_argument(
        '--rollback',
        action='store_true',
        help='Rollback the migration'
    )
    parser.add_argument(
        '--verify-only',
        action='store_true',
        help='Only run verification checks'
    )
    
    args = parser.parse_args()
    
    migration = ProductionMigration()
    
    try:
        if args.rollback:
            migration.rollback_migration()
        elif args.verify_only:
            migration.verify_migration()
        else:
            migration.run_full_migration(dry_run=args.dry_run)
            
    except KeyboardInterrupt:
        logger.error("Migration interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Migration failed: {str(e)}")
        sys.exit(1)


if __name__ == '__main__':
    main() 