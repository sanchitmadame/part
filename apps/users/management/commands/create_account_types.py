from django.core.management.base import BaseCommand
from apps.users.models import AccountType

class Command(BaseCommand):
    help = "Create AccountType records for legacy user migration testing."

    def handle(self, *args, **options):
        # Account types based on the choices in UserAuth model
        account_types = [
            (0, 'Super-admin'),
            (1, 'Admin'),
            (2, 'Guest'),
            (3, 'Family-member'),
            (4, 'Co-owner'),
            (5, 'Broker'),
            (6, 'Agent'),
            (7, 'Landlord'),
            (8, 'Property-developer'),
        ]

        created_count = 0
        for user_type, name in account_types:
            account_type, created = AccountType.objects.get_or_create(
                user_type=user_type,
                defaults={'user_type': user_type}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created AccountType: {name} (ID: {user_type})"))
                created_count += 1
            else:
                self.stdout.write(self.style.WARNING(f"AccountType already exists: {name} (ID: {user_type})"))

        self.stdout.write(self.style.SUCCESS(f"Finished creating {created_count} AccountType records.")) 