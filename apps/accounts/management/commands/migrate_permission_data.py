from django.core.management.base import BaseCommand
import importlib.util
import os

# Import the migration functions dynamically
migration_path = os.path.join(
    os.path.dirname(__file__), 
    '..', '..', 'data_migrations', '0004_migrate_permission_data.py'
)

spec = importlib.util.spec_from_file_location("migration_module", migration_path)
migration_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration_module)

migrate_permission_data = migration_module.migrate_permission_data
reverse_migrate_permission_data = migration_module.reverse_migrate_permission_data

class Command(BaseCommand):
    help = "Migrate legacy permission data to new Persona → AccountRole → UserRole system"

    def add_arguments(self, parser):
        parser.add_argument(
            '--reverse',
            action='store_true',
            help='Reverse the migration (remove migrated data)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be migrated without actually doing it',
        )

    def handle(self, *args, **options):
        from django.apps import apps
        
        if options['reverse']:
            self.stdout.write("🔄 Reversing permission data migration...")
            reverse_migrate_permission_data(apps, None)
            self.stdout.write(self.style.SUCCESS("✅ Permission data migration reversed"))
        elif options['dry_run']:
            self.stdout.write("🔄 Permission data migration dry run...")
            self.stdout.write("   This would migrate:")
            self.stdout.write("   - MainResource → Persona")
            self.stdout.write("   - SubResource → AccountRole")
            self.stdout.write("   - RoleSubAdmin → UserRole")
            self.stdout.write("   - FamilyMemberUsers → UserRole")
            self.stdout.write(self.style.WARNING("   (Dry run - no changes made)"))
        else:
            self.stdout.write("🚀 Starting permission data migration...")
            migrate_permission_data(apps, None)
            self.stdout.write(self.style.SUCCESS("✅ Permission data migration completed")) 