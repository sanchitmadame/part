"""
Unified Permission Migration Command.

This command provides a unified interface for all permission-related migrations.
"""

from django.core.management.base import BaseCommand, CommandError
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Migrate permission data from legacy system to new permissions module'

    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            choices=['admin', 'family', 'all'],
            default='all',
            help='Type of migration to run'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Run in dry-run mode without making changes'
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Enable verbose output'
        )

    def handle(self, *args, **options):
        migration_type = options['type']
        dry_run = options['dry_run']
        verbose = options['verbose']

        if verbose:
            logging.basicConfig(level=logging.INFO)

        self.stdout.write(
            self.style.SUCCESS(f'Starting {migration_type} permission migration...')
        )

        try:
            if migration_type in ['admin', 'all']:
                self._migrate_admin_permissions(dry_run, verbose)
            
            if migration_type in ['family', 'all']:
                self._migrate_family_members(dry_run, verbose)

            self.stdout.write(
                self.style.SUCCESS('Permission migration completed successfully!')
            )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Migration failed: {str(e)}')
            )
            raise CommandError(f'Migration failed: {str(e)}')

    def _migrate_admin_permissions(self, dry_run, verbose):
        """Migrate admin permissions."""
        self.stdout.write('Migrating admin permissions...')
        
        try:
            from apps.permissions.data_migrations.migrate_admin_permissions import migrate_admin_permissions
            result = migrate_admin_permissions(dry_run=dry_run)
            
            if verbose:
                self.stdout.write(f'Admin migration result: {result}')
                
        except ImportError as e:
            self.stdout.write(
                self.style.WARNING(f'Admin migration script not available: {e}')
            )
        except Exception as e:
            raise CommandError(f'Admin migration failed: {str(e)}')

    def _migrate_family_members(self, dry_run, verbose):
        """Migrate family member relationships."""
        self.stdout.write('Migrating family member relationships...')
        
        try:
            from apps.permissions.data_migrations.migrate_family_members import migrate_family_members
            result = migrate_family_members(dry_run=dry_run)
            
            if verbose:
                self.stdout.write(f'Family migration result: {result}')
                
        except ImportError as e:
            self.stdout.write(
                self.style.WARNING(f'Family migration script not available: {e}')
            )
        except Exception as e:
            raise CommandError(f'Family migration failed: {str(e)}')
