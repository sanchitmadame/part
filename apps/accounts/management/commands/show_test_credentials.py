from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

class Command(BaseCommand):
    help = "Show credentials for migrated users to test login functionality"

    def add_arguments(self, parser):
        parser.add_argument(
            '--limit', type=int, default=10, help='Number of users to show (default: 10)'
        )
        parser.add_argument(
            '--email', type=str, help='Show credentials for specific email'
        )

    def handle(self, *args, **options):
        User = get_user_model()
        
        if options['email']:
            # Show specific user
            try:
                user = User.objects.get(primary_email=options['email'])
                self.show_user_credentials(user, 1)
            except User.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f"User with email {options['email']} not found")
                )
        else:
            # Show multiple users
            limit = options['limit']
            users = User.objects.all()[:limit]
            
            self.stdout.write("=" * 60)
            self.stdout.write("MIGRATED USER CREDENTIALS FOR LOGIN TESTING")
            self.stdout.write("=" * 60)
            self.stdout.write("Format: # | Email | Password")
            self.stdout.write("-" * 60)
            
            for i, user in enumerate(users, 1):
                self.show_user_credentials(user, i)
            
            self.stdout.write("-" * 60)
            self.stdout.write(f"Showing {users.count()} users out of {User.objects.count()} total")
            self.stdout.write("=" * 60)

    def show_user_credentials(self, user, index):
        """Display credentials for a single user"""
        # Extract user number from email (assuming format user001@domain.com)
        email_parts = user.primary_email.split('@')
        if email_parts[0].startswith('user'):
            try:
                user_num = int(email_parts[0][4:])  # Extract number after 'user'
                password = f"TestPass{user_num:03d}!"
            except (ValueError, IndexError):
                password = "Password unknown (not a test user)"
        else:
            password = "Password unknown (not a test user)"
        
        phone_status = "📱" if not user.primary_phone.startswith('+1000000') else "📱⚠️"
        
        self.stdout.write(
            f"{index:02d}. {user.primary_email} | {password} {phone_status}"
        ) 