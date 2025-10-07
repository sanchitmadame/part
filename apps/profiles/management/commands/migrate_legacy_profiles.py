"""
Data migration command to migrate legacy users.ProfileTable to new profiles.UserProfileDetail
"""
import uuid
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.users.models import ProfileTable as LegacyProfile
from apps.profiles.models import UserProfileDetail as NewProfile
from apps.accounts.models import User as NewUser


class Command(BaseCommand):
    help = 'Migrate legacy ProfileTable to new UserProfileDetail model'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='Number of profiles to migrate per batch (default: 100)'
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
            help='Start migration from this legacy profile ID'
        )

    def handle(self, *args, **options):
        batch_size = options['batch_size']
        dry_run = options['dry_run']
        start_id = options['start_id']

        self.stdout.write(
            self.style.SUCCESS(
                f"Starting legacy profile migration (batch_size={batch_size}, dry_run={dry_run})"
            )
        )

        # Get legacy profiles to migrate
        legacy_profiles_query = LegacyProfile.objects.filter(id__gte=start_id).select_related('user_auth')
        total_profiles = legacy_profiles_query.count()
        self.stdout.write(f"Found {total_profiles} legacy profiles to migrate")

        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN - No actual migration will occur"))
            self._show_migration_preview(legacy_profiles_query[:10])
            return

        migrated_count = 0
        skipped_count = 0
        error_count = 0

        # Process in batches
        for i in range(0, total_profiles, batch_size):
            batch = legacy_profiles_query[i:i + batch_size]
            
            with transaction.atomic():
                for legacy_profile in batch:
                    try:
                        # Find corresponding new user by email
                        try:
                            new_user = NewUser.objects.get(primary_email=legacy_profile.user_auth.email)
                        except NewUser.DoesNotExist:
                            self.stdout.write(
                                self.style.WARNING(
                                    f"Skipping profile for {legacy_profile.user_auth.email} - "
                                    f"new user not found (migrate users first)"
                                )
                            )
                            skipped_count += 1
                            continue

                        # Check if profile already migrated
                        if NewProfile.objects.filter(user=new_user).exists():
                            self.stdout.write(f"Skipping profile for {new_user.primary_email} - already migrated")
                            skipped_count += 1
                            continue

                        # Create new profile
                        new_profile = NewProfile.objects.create(
                            profile_detail_id=uuid.uuid4(),
                            user=new_user,
                            first_name=legacy_profile.first_name,
                            middle_name=legacy_profile.middle_name,
                            last_name=legacy_profile.last_name,
                            display_name=self._generate_display_name(
                                legacy_profile.first_name, 
                                legacy_profile.last_name
                            ),
                            date_of_birth=legacy_profile.date_of_birth,
                            profile_picture_url=self._convert_image_to_url(legacy_profile.profile_image),
                            bio=None,  # Legacy doesn't have bio
                            preferred_language="en-US",  # Default
                            preferred_timezone="UTC",    # Default
                            preferred_currency="EUR",    # Default
                            created_at=legacy_profile.created_date if hasattr(legacy_profile, 'created_date') else timezone.now(),
                            updated_at=legacy_profile.last_updated_date if hasattr(legacy_profile, 'last_updated_date') else timezone.now(),
                        )

                        migrated_count += 1
                        self.stdout.write(f"Migrated profile: {new_user.primary_email} -> {new_profile.profile_detail_id}")

                    except Exception as e:
                        error_count += 1
                        self.stdout.write(
                            self.style.ERROR(f"Error migrating profile for {legacy_profile.user_auth.email}: {str(e)}")
                        )

            self.stdout.write(f"Processed batch {i//batch_size + 1}/{(total_profiles + batch_size - 1)//batch_size}")

        # Summary
        self.stdout.write(
            self.style.SUCCESS(
                f"\nProfile migration completed!\n"
                f"Migrated: {migrated_count}\n"
                f"Skipped: {skipped_count}\n"
                f"Errors: {error_count}"
            )
        )

    def _show_migration_preview(self, sample_profiles):
        """Show preview of what would be migrated"""
        self.stdout.write("\n--- PROFILE MIGRATION PREVIEW ---")
        for profile in sample_profiles:
            self.stdout.write(
                f"Legacy ID: {profile.id} | User: {profile.user_auth.email} | "
                f"Name: {profile.first_name} {profile.last_name} | "
                f"DOB: {profile.date_of_birth}"
            )
        self.stdout.write("--- END PREVIEW ---\n")

    def _generate_display_name(self, first_name, last_name):
        """Generate display name from first and last name"""
        if first_name and last_name:
            return f"{first_name} {last_name}"
        elif first_name:
            return first_name
        elif last_name:
            return last_name
        return None

    def _convert_image_to_url(self, image_field):
        """Convert legacy ImageField to URL string"""
        if image_field and hasattr(image_field, 'url'):
            return image_field.url
        return None