from django.core.management.base import BaseCommand
from django.core.management import call_command


class Command(BaseCommand):
    help = 'Run all legacy data migrations in the correct order'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reverse',
            action='store_true',
            help='Reverse all migrations (remove migrated data)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be migrated without actually doing it',
        )

    def handle(self, *args, **options):
        self.stdout.write('🚀 Starting legacy data migration process...')
        
        # Define the order of migrations
        migrations = [
            ('accounts', 'migrate_legacy_users'),
            ('profiles', 'migrate_legacy_profiles'),
            ('accounts', 'migrate_permission_data'),
        ]
        
        if options['reverse']:
            # Reverse order for rollback
            migrations.reverse()
        
        for app, command in migrations:
            self.stdout.write(f'🔄 Running {app}.{command}...')
            
            try:
                call_command(
                    command,
                    reverse=options['reverse'],
                    dry_run=options['dry_run'],
                    verbosity=0  # Suppress output from sub-commands
                )
                self.stdout.write(
                    self.style.SUCCESS(f'✅ {app}.{command} completed successfully!')
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'❌ Error in {app}.{command}: {str(e)}')
                )
                if not options['dry_run']:
                    self.stdout.write(
                        self.style.WARNING('⚠️  Stopping migration process due to error')
                    )
                    break
        
        self.stdout.write(
            self.style.SUCCESS('🎉 Legacy data migration process completed!')
        ) 