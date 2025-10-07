"""
Data migration command to migrate legacy users.UserAuth to new accounts.User
"""
import uuid
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.contrib.auth.hashers import make_password
from django.utils import timezone

from apps.users.models import UserAuth as LegacyUser
from apps.accounts.models import User as NewUser
from apps.accounts.models.auth_method import AuthenticationMethod
from apps.reference.models import AuthType


class Command(BaseCommand):
    help = 'Migrate legacy UserAuth users to new accounts.User model'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='Number of users to migrate per batch (default: 100)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be migrated without actually doing it'
        )
        parser.add_argument(
            '--start-id',
            type=int,
            default=1,
            help='Start migration from this legacy user ID'
        )
        parser.add_argument(
            '--end-id',
            type=int,
            help='End migration at this legacy user ID'
        )

    def handle(self, *args, **options):
        batch_size = options['batch_size']
        dry_run = options['dry_run']
        start_id = options['start_id']
        end_id = options['end_id']

        self.stdout.write(
            self.style.SUCCESS(
                f"Starting legacy user migration (batch_size={batch_size}, dry_run={dry_run})"
            )
        )

        # Get legacy users to migrate
        legacy_users_query = LegacyUser.objects.filter(id__gte=start_id)
        if end_id:
            legacy_users_query = legacy_users_query.filter(id__lte=end_id)

        total_users = legacy_users_query.count()
        self.stdout.write(f"Found {total_users} legacy users to migrate")

        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN - No actual migration will occur"))
            self._show_migration_preview(legacy_users_query[:10])
            return

        # Get or create password auth type
        password_auth_type, _ = AuthType.objects.get_or_create(
            auth_type='PASSWORD',
            defaults={'description': 'Password-based authentication'}
        )

        migrated_count = 0
        skipped_count = 0
        error_count = 0

        # Process in batches
        for i in range(0, total_users, batch_size):
            batch = legacy_users_query[i:i + batch_size]
            
            with transaction.atomic():
                for legacy_user in batch:
                    try:
                        # Check if user already migrated
                        if NewUser.objects.filter(primary_email=legacy_user.email).exists():
                            self.stdout.write(f"Skipping {legacy_user.email} - already migrated")
                            skipped_count += 1
                            continue

                        # Create new user
                        new_user = NewUser.objects.create(
                            user_id=uuid.uuid4(),
                            primary_email=legacy_user.email,
                            email_verified=legacy_user.is_verified,
                            is_active=legacy_user.is_active,
                            is_staff=legacy_user.is_staff,
                            is_superuser=legacy_user.is_admin,
                            is_2fa_globally_enabled=legacy_user.is_two_factor_auth_active,
                            date_joined=legacy_user.date_joined if hasattr(legacy_user, 'date_joined') else timezone.now(),
                            last_login=legacy_user.last_login,
                        )

                        # Create authentication method for password
                        if legacy_user.password:
                            AuthenticationMethod.objects.create(
                                user=new_user,
                                auth_method=password_auth_type,
                                password_hash=legacy_user.password,  # Already hashed
                                is_enabled=True,
                                created_at=timezone.now()
                            )

                        # Store mapping for reference
                        self._create_migration_mapping(legacy_user.id, new_user.user_id)

                        migrated_count += 1
                        self.stdout.write(f"Migrated: {legacy_user.email} -> {new_user.user_id}")

                    except Exception as e:
                        error_count += 1
                        self.stdout.write(
                            self.style.ERROR(f"Error migrating {legacy_user.email}: {str(e)}")
                        )

            self.stdout.write(f"Processed batch {i//batch_size + 1}/{(total_users + batch_size - 1)//batch_size}")

        # Summary
        self.stdout.write(
            self.style.SUCCESS(
                f"\nMigration completed!\n"
                f"Migrated: {migrated_count}\n"
                f"Skipped: {skipped_count}\n"
                f"Errors: {error_count}"
            )
        )

    def _show_migration_preview(self, sample_users):
        """Show preview of what would be migrated"""
        self.stdout.write("\n--- MIGRATION PREVIEW ---")
        for user in sample_users:
            self.stdout.write(
                f"Legacy ID: {user.id} | Email: {user.email} | "
                f"Active: {user.is_active} | Verified: {user.is_verified}"
            )
        self.stdout.write("--- END PREVIEW ---\n")

    def _create_migration_mapping(self, legacy_id, new_uuid):
        """Create mapping table entry for reference during migration"""
        # You can create a temporary mapping table or use a simple approach
        # For now, we'll log it for manual tracking
        self.stdout.write(f"MAPPING: {legacy_id} -> {new_uuid}")