"""
Migration Verification Command

This command verifies the integrity of the migration from UserAuth to User model.
"""

import logging
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.contrib.auth import get_user_model

User = get_user_model()
logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Verify the integrity of UserAuth to User migration'

    def add_arguments(self, parser):
        parser.add_argument(
            '--detailed',
            action='store_true',
            help='Show detailed verification results',
        )
        parser.add_argument(
            '--fix-issues',
            action='store_true',
            help='Attempt to fix detected issues',
        )

    def handle(self, *args, **options):
        self.detailed = options['detailed']
        self.fix_issues = options['fix_issues']

        self.stdout.write(
            self.style.SUCCESS('Starting migration verification...')
        )

        # Run all verification checks
        results = self.run_all_verifications()

        # Display results
        self.display_results(results)

        # Fix issues if requested
        if self.fix_issues and results['issues']:
            self.fix_detected_issues(results['issues'])

    def run_all_verifications(self):
        """Run all verification checks"""
        results = {
            'checks': [],
            'issues': [],
            'summary': {}
        }

        # Check 1: User count verification
        user_count_check = self.verify_user_counts()
        results['checks'].append(user_count_check)
        if user_count_check['status'] == 'failed':
            results['issues'].append(user_count_check)

        # Check 2: Data integrity verification
        data_integrity_check = self.verify_data_integrity()
        results['checks'].append(data_integrity_check)
        if data_integrity_check['status'] == 'failed':
            results['issues'].extend(data_integrity_check['issues'])

        # Check 3: Foreign key verification
        fk_check = self.verify_foreign_keys()
        results['checks'].append(fk_check)
        if fk_check['status'] == 'failed':
            results['issues'].extend(fk_check['issues'])

        # Check 4: Authentication verification
        auth_check = self.verify_authentication()
        results['checks'].append(auth_check)
        if auth_check['status'] == 'failed':
            results['issues'].extend(auth_check['issues'])

        # Generate summary
        results['summary'] = self.generate_summary(results['checks'])

        return results

    def verify_user_counts(self):
        """Verify that all users were migrated correctly"""
        check = {
            'name': 'User Count Verification',
            'status': 'passed',
            'details': {}
        }

        try:
            with connection.cursor() as cursor:
                # Count legacy users
                cursor.execute("SELECT COUNT(*) FROM users_userauth")
                legacy_count = cursor.fetchone()[0]

                # Count new users
                cursor.execute("SELECT COUNT(*) FROM accounts_user")
                new_count = cursor.fetchone()[0]

                # Count mapped users
                cursor.execute("SELECT COUNT(*) FROM user_id_mapping")
                mapped_count = cursor.fetchone()[0]

                check['details'] = {
                    'legacy_users': legacy_count,
                    'new_users': new_count,
                    'mapped_users': mapped_count
                }

                # Verify counts match
                if legacy_count != new_count:
                    check['status'] = 'failed'
                    check['error'] = f'User count mismatch: {legacy_count} legacy vs {new_count} new'

                if legacy_count != mapped_count:
                    check['status'] = 'failed'
                    check['error'] = f'Mapping count mismatch: {legacy_count} legacy vs {mapped_count} mapped'

        except Exception as e:
            check['status'] = 'failed'
            check['error'] = f'Error during user count verification: {str(e)}'

        return check

    def verify_data_integrity(self):
        """Verify data integrity across migrated users"""
        check = {
            'name': 'Data Integrity Verification',
            'status': 'passed',
            'issues': []
        }

        try:
            with connection.cursor() as cursor:
                # Check for duplicate emails
                cursor.execute("""
                    SELECT primary_email, COUNT(*) 
                    FROM accounts_user 
                    WHERE primary_email IS NOT NULL 
                    GROUP BY primary_email 
                    HAVING COUNT(*) > 1
                """)
                duplicate_emails = cursor.fetchall()
                
                if duplicate_emails:
                    check['status'] = 'failed'
                    check['issues'].append({
                        'type': 'duplicate_emails',
                        'count': len(duplicate_emails),
                        'details': duplicate_emails
                    })

                # Check for duplicate phones
                cursor.execute("""
                    SELECT primary_phone, COUNT(*) 
                    FROM accounts_user 
                    WHERE primary_phone IS NOT NULL 
                    GROUP BY primary_phone 
                    HAVING COUNT(*) > 1
                """)
                duplicate_phones = cursor.fetchall()
                
                if duplicate_phones:
                    check['status'] = 'failed'
                    check['issues'].append({
                        'type': 'duplicate_phones',
                        'count': len(duplicate_phones),
                        'details': duplicate_phones
                    })

                # Check for missing required fields
                cursor.execute("""
                    SELECT COUNT(*) FROM accounts_user 
                    WHERE primary_email IS NULL OR primary_phone IS NULL
                """)
                missing_fields = cursor.fetchone()[0]
                
                if missing_fields > 0:
                    check['status'] = 'failed'
                    check['issues'].append({
                        'type': 'missing_required_fields',
                        'count': missing_fields
                    })

        except Exception as e:
            check['status'] = 'failed'
            check['issues'].append({
                'type': 'verification_error',
                'error': str(e)
            })

        return check

    def verify_foreign_keys(self):
        """Verify foreign key relationships"""
        check = {
            'name': 'Foreign Key Verification',
            'status': 'passed',
            'issues': []
        }

        tables_to_check = [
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

        try:
            with connection.cursor() as cursor:
                for table_name in tables_to_check:
                    # Check for orphaned records (new FK pointing to non-existent users)
                    cursor.execute(f"""
                        SELECT COUNT(*) FROM {table_name} t
                        LEFT JOIN accounts_user u ON t.user = u.user_id
                        WHERE t.user IS NOT NULL AND u.user_id IS NULL
                    """)
                    orphaned_count = cursor.fetchone()[0]
                    
                    if orphaned_count > 0:
                        check['status'] = 'failed'
                        check['issues'].append({
                            'type': 'orphaned_records',
                            'table': table_name,
                            'count': orphaned_count
                        })

                    # Check for records still using old foreign keys
                    cursor.execute(f"""
                        SELECT COUNT(*) FROM {table_name} 
                        WHERE user_auth_id IS NOT NULL
                    """)
                    old_fk_count = cursor.fetchone()[0]
                    
                    if old_fk_count > 0:
                        check['status'] = 'failed'
                        check['issues'].append({
                            'type': 'old_foreign_keys',
                            'table': table_name,
                            'count': old_fk_count
                        })

        except Exception as e:
            check['status'] = 'failed'
            check['issues'].append({
                'type': 'verification_error',
                'error': str(e)
            })

        return check

    def verify_authentication(self):
        """Verify that authentication still works"""
        check = {
            'name': 'Authentication Verification',
            'status': 'passed',
            'issues': []
        }

        try:
            # Test user lookup by email
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT primary_email FROM accounts_user LIMIT 1
                """)
                result = cursor.fetchone()
                
                if result:
                    test_email = result[0]
                    try:
                        user = User.objects.get(primary_email=test_email)
                        if not user:
                            check['status'] = 'failed'
                            check['issues'].append({
                                'type': 'user_lookup_failed',
                                'email': test_email
                            })
                    except User.DoesNotExist:
                        check['status'] = 'failed'
                        check['issues'].append({
                            'type': 'user_not_found',
                            'email': test_email
                        })

        except Exception as e:
            check['status'] = 'failed'
            check['issues'].append({
                'type': 'authentication_error',
                'error': str(e)
            })

        return check

    def generate_summary(self, checks):
        """Generate summary of verification results"""
        total_checks = len(checks)
        passed_checks = sum(1 for check in checks if check['status'] == 'passed')
        failed_checks = total_checks - passed_checks

        return {
            'total_checks': total_checks,
            'passed_checks': passed_checks,
            'failed_checks': failed_checks,
            'success_rate': (passed_checks / total_checks) * 100 if total_checks > 0 else 0
        }

    def display_results(self, results):
        """Display verification results"""
        summary = results['summary']
        
        self.stdout.write('\n' + '='*50)
        self.stdout.write('MIGRATION VERIFICATION RESULTS')
        self.stdout.write('='*50)
        
        # Display summary
        self.stdout.write(f'\nSummary:')
        self.stdout.write(f'  Total Checks: {summary["total_checks"]}')
        self.stdout.write(f'  Passed: {summary["passed_checks"]}')
        self.stdout.write(f'  Failed: {summary["failed_checks"]}')
        self.stdout.write(f'  Success Rate: {summary["success_rate"]:.1f}%')
        
        # Display individual check results
        self.stdout.write(f'\nDetailed Results:')
        for check in results['checks']:
            status_icon = '✅' if check['status'] == 'passed' else '❌'
            self.stdout.write(f'  {status_icon} {check["name"]}: {check["status"].upper()}')
            
            if self.detailed and check['status'] == 'failed':
                if 'error' in check:
                    self.stdout.write(f'    Error: {check["error"]}')
                if 'issues' in check:
                    for issue in check['issues']:
                        self.stdout.write(f'    Issue: {issue["type"]}')
                        if 'count' in issue:
                            self.stdout.write(f'      Count: {issue["count"]}')
                        if 'table' in issue:
                            self.stdout.write(f'      Table: {issue["table"]}')
        
        # Display overall status
        if summary['failed_checks'] == 0:
            self.stdout.write(
                self.style.SUCCESS('\n🎉 All verification checks passed!')
            )
        else:
            self.stdout.write(
                self.style.ERROR(f'\n⚠️  {summary["failed_checks"]} verification checks failed!')
            )

    def fix_detected_issues(self, issues):
        """Attempt to fix detected issues"""
        self.stdout.write('\nAttempting to fix detected issues...')
        
        for issue in issues:
            if issue['type'] == 'duplicate_emails':
                self.fix_duplicate_emails(issue)
            elif issue['type'] == 'duplicate_phones':
                self.fix_duplicate_phones(issue)
            elif issue['type'] == 'orphaned_records':
                self.fix_orphaned_records(issue)
            elif issue['type'] == 'old_foreign_keys':
                self.fix_old_foreign_keys(issue)

    def fix_duplicate_emails(self, issue):
        """Fix duplicate email addresses"""
        self.stdout.write(f'Fixing {issue["count"]} duplicate emails...')
        
        with connection.cursor() as cursor:
            cursor.execute("""
                UPDATE accounts_user 
                SET primary_email = CONCAT(primary_email, '_', user_id::text)
                WHERE user_id IN (
                    SELECT user_id FROM (
                        SELECT user_id, ROW_NUMBER() OVER (
                            PARTITION BY primary_email ORDER BY date_joined
                        ) as rn
                        FROM accounts_user 
                        WHERE primary_email IN (
                            SELECT primary_email 
                            FROM accounts_user 
                            GROUP BY primary_email 
                            HAVING COUNT(*) > 1
                        )
                    ) t WHERE rn > 1
                )
            """)

    def fix_duplicate_phones(self, issue):
        """Fix duplicate phone numbers"""
        self.stdout.write(f'Fixing {issue["count"]} duplicate phones...')
        
        with connection.cursor() as cursor:
            cursor.execute("""
                UPDATE accounts_user 
                SET primary_phone = CONCAT(primary_phone, '_', user_id::text)
                WHERE user_id IN (
                    SELECT user_id FROM (
                        SELECT user_id, ROW_NUMBER() OVER (
                            PARTITION BY primary_phone ORDER BY date_joined
                        ) as rn
                        FROM accounts_user 
                        WHERE primary_phone IN (
                            SELECT primary_phone 
                            FROM accounts_user 
                            GROUP BY primary_phone 
                            HAVING COUNT(*) > 1
                        )
                    ) t WHERE rn > 1
                )
            """)

    def fix_orphaned_records(self, issue):
        """Fix orphaned records by setting user to NULL"""
        self.stdout.write(f'Fixing {issue["count"]} orphaned records in {issue["table"]}...')
        
        with connection.cursor() as cursor:
            cursor.execute(f"""
                UPDATE {issue["table"]} 
                SET user = NULL 
                WHERE user IS NOT NULL 
                AND user NOT IN (SELECT user_id FROM accounts_user)
            """)

    def fix_old_foreign_keys(self, issue):
        """Fix old foreign keys by updating them"""
        self.stdout.write(f'Fixing {issue["count"]} old foreign keys in {issue["table"]}...')
        
        # This would require the update_foreign_keys command
        self.stdout.write(f'Run: python manage.py update_foreign_keys --table {issue["table"]}') 