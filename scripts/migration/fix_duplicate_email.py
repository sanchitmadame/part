import os
import sys
from pathlib import Path

import django
from django.core.management.base import BaseCommand
from django.db import transaction

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "partment.settings.local_host")
django.setup()

from apps.users.models import UserAuth


class Command(BaseCommand):
    help = "Detect and fix duplicate emails, keeping the first (lowest id)."

    def handle(self, *args, **options):
        emails_seen = {}
        duplicates_found = 0
        updated_count = 0

        with transaction.atomic():
            for user in UserAuth.objects.order_by("email", "id"):
                email_key = user.email.lower()
                if email_key not in emails_seen:
                    emails_seen[email_key] = user.id
                else:
                    duplicates_found += 1
                    new_email = f"{user.email}__duplicate{user.id}"
                    self.stdout.write(
                        f"Renaming duplicate: id={user.id}, {user.email} -> {new_email}"
                    )
                    user.email = new_email
                    user.save(update_fields=["email"])
                    updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Done. {duplicates_found} duplicates found, {updated_count} renamed."
            )
        )


def main():
    """Run the duplicate email fix directly"""
    emails_seen = {}
    duplicates_found = 0
    updated_count = 0

    print("Starting duplicate email cleanup...")
    
    with transaction.atomic():
        for user in UserAuth.objects.order_by("email", "id"):
            email_key = user.email.lower()
            if email_key not in emails_seen:
                emails_seen[email_key] = user.id
            else:
                duplicates_found += 1
                new_email = f"{user.email}__duplicate{user.id}"
                print(f"Renaming duplicate: id={user.id}, {user.email} -> {new_email}")
                user.email = new_email
                user.save(update_fields=["email"])
                updated_count += 1

    print(f"Done. {duplicates_found} duplicates found, {updated_count} renamed.")


if __name__ == "__main__":
    main()
