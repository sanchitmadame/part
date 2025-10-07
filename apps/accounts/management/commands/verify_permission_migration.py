from django.core.management.base import BaseCommand
from django.db import transaction
from django.core.exceptions import ObjectDoesNotExist
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Verify that permission data migration was successful"

    def add_arguments(self, parser):
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show detailed logging',
        )
        parser.add_argument(
            '--generate-report',
            action='store_true',
            help='Generate a detailed JSON report',
        )

    def handle(self, *args, **options):
        from django.apps import apps
        
        # Get models
        # Note: These legacy models are accessed even after permission_and_roles module removal
        # Django's apps.get_model() can access models from removed apps if they exist in the database
        try:
            MainResource = apps.get_model('permission_and_roles', 'MainResource')
            SubResource = apps.get_model('permission_and_roles', 'SubResource')
            RoleSubResource = apps.get_model('permission_and_roles', 'RoleSubResource')
            RoleSubAdmin = apps.get_model('permission_and_roles', 'RoleSubAdmin')
            RoleGroup = apps.get_model('permission_and_roles', 'RoleGroup')
            FamilyMemberUsers = apps.get_model('permission_and_roles', 'FamilyMemberUsers')
        except LookupError:
            self.stdout.write(self.style.WARNING("⚠️  Legacy permission models not found - module may have been removed"))
            self.stdout.write("   This is expected after Phase 3C completion")
            return
        
        # Check if legacy UserAuth table exists
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = 'users_userauth'
                );
            """)
            legacy_table_exists = cursor.fetchone()[0]
        
        User = apps.get_model('accounts', 'User')
        Persona = apps.get_model('reference', 'Persona')
        AccountRole = apps.get_model('reference', 'AccountRole')
        UserRole = apps.get_model('accounts', 'UserRole')
        
        verification_results = {
            'legacy_data_counts': {},
            'new_data_counts': {},
            'migration_coverage': {},
            'data_integrity_checks': {},
            'errors': []
        }
        
        def log_error(error_msg, context=""):
            """Log an error with context."""
            error = f"{context}: {error_msg}" if context else error_msg
            self.stdout.write(self.style.ERROR(error))
            verification_results['errors'].append(error)
        
        # Count legacy data
        self.stdout.write("📊 Counting legacy permission data...")
        
        verification_results['legacy_data_counts'] = {
            'main_resources': MainResource.objects.count(),
            'sub_resources': SubResource.objects.count(),
            'role_sub_resources': RoleSubResource.objects.count(),
            'role_sub_admins': RoleSubAdmin.objects.count(),
            'role_groups': RoleGroup.objects.count(),
            'family_members': FamilyMemberUsers.objects.count(),
            'user_auths': 0,  # Will be set below if table exists
        }
        
        # Check legacy UserAuth count if table exists
        if legacy_table_exists:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM users_userauth;")
                verification_results['legacy_data_counts']['user_auths'] = cursor.fetchone()[0]
        
        self.stdout.write(f"   MainResources: {verification_results['legacy_data_counts']['main_resources']}")
        self.stdout.write(f"   SubResources: {verification_results['legacy_data_counts']['sub_resources']}")
        self.stdout.write(f"   RoleSubResources: {verification_results['legacy_data_counts']['role_sub_resources']}")
        self.stdout.write(f"   RoleSubAdmins: {verification_results['legacy_data_counts']['role_sub_admins']}")
        self.stdout.write(f"   RoleGroups: {verification_results['legacy_data_counts']['role_groups']}")
        self.stdout.write(f"   FamilyMembers: {verification_results['legacy_data_counts']['family_members']}")
        self.stdout.write(f"   UserAuths: {verification_results['legacy_data_counts']['user_auths']}")
        
        # Count new data
        self.stdout.write("📊 Counting new permission data...")
        
        verification_results['new_data_counts'] = {
            'personas': Persona.objects.count(),
            'account_roles': AccountRole.objects.count(),
            'user_roles': UserRole.objects.count(),
            'new_users': User.objects.count(),
        }
        
        self.stdout.write(f"   Personas: {verification_results['new_data_counts']['personas']}")
        self.stdout.write(f"   AccountRoles: {verification_results['new_data_counts']['account_roles']}")
        self.stdout.write(f"   UserRoles: {verification_results['new_data_counts']['user_roles']}")
        self.stdout.write(f"   New Users: {verification_results['new_data_counts']['new_users']}")
        
        # Check migration coverage
        self.stdout.write("🔍 Checking migration coverage...")
        
        legacy_counts = verification_results['legacy_data_counts']
        new_counts = verification_results['new_data_counts']
        
        coverage = {}
        
        # MainResource → Persona coverage
        if legacy_counts['main_resources'] > 0:
            coverage['main_resource_to_persona'] = min(
                new_counts['personas'] / legacy_counts['main_resources'], 1.0
            )
        
        # SubResource → AccountRole coverage
        if legacy_counts['sub_resources'] > 0:
            coverage['sub_resource_to_account_role'] = min(
                new_counts['account_roles'] / legacy_counts['sub_resources'], 1.0
            )
        
        # RoleSubAdmin → UserRole coverage
        if legacy_counts['role_sub_admins'] > 0:
            coverage['role_sub_admin_to_user_role'] = min(
                new_counts['user_roles'] / legacy_counts['role_sub_admins'], 1.0
            )
        
        # FamilyMemberUsers → UserRole coverage
        if legacy_counts['family_members'] > 0:
            coverage['family_member_to_user_role'] = min(
                new_counts['user_roles'] / (legacy_counts['family_members'] + legacy_counts['role_sub_admins']), 1.0
            )
        
        verification_results['migration_coverage'] = coverage
        
        for migration_type, coverage_pct in coverage.items():
            self.stdout.write(f"   {migration_type}: {coverage_pct:.1%}")
        
        # Verify data integrity
        self.stdout.write("🔍 Verifying data integrity...")
        
        integrity_checks = {}
        
        # Check for orphaned UserRoles
        orphaned_user_roles = UserRole.objects.filter(user__isnull=True)
        if orphaned_user_roles.exists():
            log_error(f"Found {orphaned_user_roles.count()} orphaned UserRoles")
            integrity_checks['orphaned_user_roles'] = orphaned_user_roles.count()
        else:
            self.stdout.write(self.style.SUCCESS("   ✅ No orphaned UserRoles found"))
            integrity_checks['orphaned_user_roles'] = 0
        
        # Check for UserRoles with missing profiles
        missing_profile_roles = UserRole.objects.filter(profile__isnull=True)
        if missing_profile_roles.exists():
            log_error(f"Found {missing_profile_roles.count()} UserRoles with missing profiles")
            integrity_checks['missing_profile_roles'] = missing_profile_roles.count()
        else:
            self.stdout.write(self.style.SUCCESS("   ✅ No UserRoles with missing profiles found"))
            integrity_checks['missing_profile_roles'] = 0
        
        # Check for duplicate user-profile combinations
        from django.db.models import Count
        duplicates = UserRole.objects.values('user', 'profile').annotate(
            count=Count('user_role_id')
        ).filter(count__gt=1)
        
        if duplicates.exists():
            log_error(f"Found {duplicates.count()} duplicate user-profile combinations")
            integrity_checks['duplicate_combinations'] = duplicates.count()
        else:
            self.stdout.write(self.style.SUCCESS("   ✅ No duplicate user-profile combinations found"))
            integrity_checks['duplicate_combinations'] = 0
        
        # Check for users with no roles
        users_with_roles = UserRole.objects.values_list('user', flat=True).distinct()
        total_users = User.objects.count()
        users_without_roles = total_users - users_with_roles.count()
        
        if users_without_roles > 0:
            self.stdout.write(self.style.WARNING(f"   ⚠️  Found {users_without_roles} users without any roles"))
            integrity_checks['users_without_roles'] = users_without_roles
        else:
            self.stdout.write(self.style.SUCCESS("   ✅ All users have at least one role"))
            integrity_checks['users_without_roles'] = 0
        
        verification_results['data_integrity_checks'] = integrity_checks
        
        # Generate summary
        legacy_total = sum(verification_results['legacy_data_counts'].values())
        new_total = sum(verification_results['new_data_counts'].values())
        success_rate = min(new_total / legacy_total, 1.0) if legacy_total > 0 else 1.0
        
        self.stdout.write("📊 Verification Summary:")
        self.stdout.write(f"   Legacy data total: {legacy_total}")
        self.stdout.write(f"   New data total: {new_total}")
        self.stdout.write(f"   Success rate: {success_rate:.1%}")
        self.stdout.write(f"   Errors: {len(verification_results['errors'])}")
        
        # Print integrity check summary
        integrity = verification_results['data_integrity_checks']
        self.stdout.write("🔍 Data Integrity Summary:")
        self.stdout.write(f"   Orphaned UserRoles: {integrity['orphaned_user_roles']}")
        self.stdout.write(f"   Missing Profile Roles: {integrity['missing_profile_roles']}")
        self.stdout.write(f"   Duplicate Combinations: {integrity['duplicate_combinations']}")
        self.stdout.write(f"   Users without Roles: {integrity['users_without_roles']}")
        
        if verification_results['errors']:
            self.stdout.write(self.style.WARNING("   ⚠️  Some errors were encountered during verification"))
        else:
            self.stdout.write(self.style.SUCCESS("   ✅ No errors encountered"))
        
        # Generate report if requested
        if options['generate_report']:
            import json
            from datetime import datetime
            
            report = {
                'migration_summary': {
                    'legacy_data_total': legacy_total,
                    'new_data_total': new_total,
                    'migration_success_rate': success_rate,
                    'errors_count': len(verification_results['errors'])
                },
                'detailed_counts': {
                    'legacy': verification_results['legacy_data_counts'],
                    'new': verification_results['new_data_counts']
                },
                'coverage': verification_results['migration_coverage'],
                'data_integrity_checks': verification_results['data_integrity_checks'],
                'errors': verification_results['errors'],
                'verification_timestamp': datetime.now().isoformat()
            }
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'permission_migration_verification_report_{timestamp}.json'
            
            with open(filename, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            self.stdout.write(f"📄 Report saved to: {filename}")
        
        self.stdout.write(self.style.SUCCESS("✅ Permission migration verification completed")) 