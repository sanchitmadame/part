"""
Update Foreign Key References Command

This command updates all foreign key references from legacy UserAuth (bigint)
to new User (UUID) model after user migration is complete.
"""

import logging
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction, connection

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Update foreign key references from UserAuth to User model'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be updated without making changes',
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=1000,
            help='Number of records to process in each batch (default: 1000)',
        )
        parser.add_argument(
            '--table',
            type=str,
            help='Update specific table only (e.g., booking_booking)',
        )

    def handle(self, *args, **options):
        self.dry_run = options['dry_run']
        self.batch_size = options['batch_size']
        self.specific_table = options['table']

        if self.dry_run:
            self.stdout.write(
                self.style.WARNING('DRY RUN MODE - No changes will be made')
            )

        # Check if ID mapping exists
        if not self.id_mapping_exists():
            raise CommandError(
                'User ID mapping not found. Run migrate_production_users first.'
            )

        # Get tables to update
        tables_to_update = self.get_tables_to_update()
        
        if self.specific_table:
            if self.specific_table not in tables_to_update:
                raise CommandError(f'Table {self.specific_table} not found in mapping')
            tables_to_update = [self.specific_table]

        self.stdout.write(f'Tables to update: {", ".join(tables_to_update)}')

        # Update each table
        for table_name in tables_to_update:
            self.update_table_foreign_keys(table_name)

        self.stdout.write(
            self.style.SUCCESS('Foreign key update completed successfully')
        )

    def id_mapping_exists(self):
        """Check if user ID mapping table exists"""
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'user_id_mapping'
                );
            """)
            return cursor.fetchone()[0]

    def get_tables_to_update(self):
        """Get list of tables that need foreign key updates"""
        # Define tables and their foreign key columns
        return [
            'booking_booking',
            'billing_income',
            'billing_reconciliationpropertyamountstatus',
            'marketplace_propertypurchaselead',
            'payments_payment',
            'properties_propertywishlist',
            'referral_couponassignment',
            'referral_referral',
            'landlord_accountmanager',
            'swap_booking_swapbooking',
            'profiles_usernominee',
        ]

    def update_table_foreign_keys(self, table_name):
        """Update foreign key references for a specific table"""
        self.stdout.write(f'Updating {table_name}...')

        # Get foreign key column name
        fk_column = self.get_foreign_key_column(table_name)
        if not fk_column:
            self.stdout.write(f'No foreign key column found for {table_name}')
            return

        # Get total count
        with connection.cursor() as cursor:
            cursor.execute(f"SELECT COUNT(*) FROM {table_name} WHERE {fk_column} IS NOT NULL")
            total_records = cursor.fetchone()[0]

        if total_records == 0:
            self.stdout.write(f'No records to update in {table_name}')
            return

        self.stdout.write(f'Total records to update in {table_name}: {total_records}')

        # Process in batches
        updated_count = 0
        for offset in range(0, total_records, self.batch_size):
            batch_updated = self.update_table_batch(table_name, fk_column, offset, self.batch_size)
            updated_count += batch_updated
            
            self.stdout.write(
                f'Updated {min(offset + self.batch_size, total_records)}/{total_records} records in {table_name}'
            )

        self.stdout.write(
            self.style.SUCCESS(f'Updated {updated_count} records in {table_name}')
        )

    def get_foreign_key_column(self, table_name):
        """Get the foreign key column name for UserAuth references"""
        # Map table names to their foreign key columns
        fk_columns = {
            'booking_booking': 'user_auth_id',
            'billing_income': 'user_auth_id',
            'billing_reconciliationpropertyamountstatus': 'user_auth_id',
            'marketplace_propertypurchaselead': 'user_auth_id',
            'payments_payment': 'user_auth_id',
            'properties_propertywishlist': 'user_auth_id',
            'referral_couponassignment': 'user_auth_id',
            'referral_referral': 'reffer_by_id',  # Note: this was the typo in original
            'landlord_accountmanager': 'user_auth_id',
            'swap_booking_swapbooking': 'user_auth_id',
            'profiles_usernominee': 'user_auth_id',
        }
        
        return fk_columns.get(table_name)

    def update_table_batch(self, table_name, fk_column, offset, batch_size):
        """Update a batch of records in a table"""
        updated_count = 0

        # Get records to update
        with connection.cursor() as cursor:
            cursor.execute(f"""
                SELECT id, {fk_column}
                FROM {table_name}
                WHERE {fk_column} IS NOT NULL
                ORDER BY id
                LIMIT %s OFFSET %s
            """, [batch_size, offset])
            
            records = cursor.fetchall()

        # Update each record
        for record_id, legacy_user_id in records:
            try:
                if not self.dry_run:
                    success = self.update_record_foreign_key(table_name, record_id, legacy_user_id)
                    if success:
                        updated_count += 1
                else:
                    # For dry run, just show what would be updated
                    self.stdout.write(
                        f'Would update {table_name}.id={record_id}: '
                        f'{fk_column}={legacy_user_id} → new UUID'
                    )
                    updated_count += 1
                    
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'Failed to update {table_name}.id={record_id}: {str(e)}'
                    )
                )
                logger.error(f'FK update failed for {table_name}.id={record_id}: {str(e)}')

        return updated_count

    def update_record_foreign_key(self, table_name, record_id, legacy_user_id):
        """Update foreign key for a single record"""
        # Get new UUID from mapping
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT new_uuid FROM user_id_mapping WHERE legacy_id = %s
            """, [legacy_user_id])
            
            result = cursor.fetchone()
            if not result:
                self.stdout.write(
                    self.style.WARNING(
                        f'No mapping found for legacy user ID {legacy_user_id}'
                    )
                )
                return False
            
            new_uuid = result[0]

            # Update the record
            fk_column = self.get_foreign_key_column(table_name)
            new_fk_column = fk_column.replace('_id', '')  # Remove _id suffix
            
            cursor.execute(f"""
                UPDATE {table_name}
                SET {new_fk_column} = %s
                WHERE id = %s
            """, [new_uuid, record_id])

        return True

    def verify_foreign_key_updates(self):
        """Verify that foreign key updates were successful"""
        self.stdout.write('Verifying foreign key updates...')
        
        issues = []
        
        for table_name in self.get_tables_to_update():
            fk_column = self.get_foreign_key_column(table_name)
            if not fk_column:
                continue
                
            new_fk_column = fk_column.replace('_id', '')
            
            with connection.cursor() as cursor:
                # Check for records with old foreign keys
                cursor.execute(f"""
                    SELECT COUNT(*) FROM {table_name} 
                    WHERE {fk_column} IS NOT NULL
                """)
                old_fk_count = cursor.fetchone()[0]
                
                if old_fk_count > 0:
                    issues.append(f'{table_name}: {old_fk_count} records still have old foreign keys')
                
                # Check for orphaned records (new FK pointing to non-existent users)
                cursor.execute(f"""
                    SELECT COUNT(*) FROM {table_name} t
                    LEFT JOIN accounts_user u ON t.{new_fk_column} = u.user_id
                    WHERE t.{new_fk_column} IS NOT NULL AND u.user_id IS NULL
                """)
                orphaned_count = cursor.fetchone()[0]
                
                if orphaned_count > 0:
                    issues.append(f'{table_name}: {orphaned_count} orphaned records found')
        
        if issues:
            self.stdout.write(
                self.style.WARNING(f'Found {len(issues)} verification issues:')
            )
            for issue in issues:
                self.stdout.write(f'  - {issue}')
        else:
            self.stdout.write(
                self.style.SUCCESS('All foreign key updates verified successfully')
            )
        
        return issues 