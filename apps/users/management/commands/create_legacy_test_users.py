from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from apps.reference.models import Country
from apps.master.models import State, City
import random
import string
from datetime import datetime, timedelta

class Command(BaseCommand):
    help = "Create 25 legacy UserAuth users with comprehensive ProfileTable profiles for migration testing."

    def generate_unique_phone(self):
        """Generate a unique phone number"""
        # Generate a random 10-digit phone number
        return f"+1{random.randint(1000000000, 9999999999)}"

    def generate_unique_email(self, user_num):
        """Generate a unique email"""
        domains = ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'test.com']
        domain = random.choice(domains)
        return f"user{user_num:03d}@{domain}"

    def generate_unique_referral_code(self, user_num):
        """Generate a unique referral code"""
        return f"REF{user_num:03d}{random.randint(100, 999)}"

    def get_random_location_data(self):
        """Get random country, state, and city data"""
        try:
            # Try to get existing location data
            countries = list(Country.objects.all())
            if countries:
                country = random.choice(countries)
                states = list(State.objects.filter(country=country))
                if states:
                    state = random.choice(states)
                    cities = list(City.objects.filter(state=state))
                    if cities:
                        city = random.choice(cities)
                        return country, state, city
        except Exception:
            pass
        
        # Return None if no location data exists
        return None, None, None

    def generate_realistic_address(self, user_num):
        """Generate realistic address data"""
        street_names = [
            "Main Street", "Oak Avenue", "Pine Road", "Elm Street", "Cedar Lane",
            "Maple Drive", "Washington Boulevard", "Park Avenue", "Broadway",
            "Fifth Avenue", "Central Park West", "Madison Avenue", "Lexington Avenue"
        ]
        
        street_name = random.choice(street_names)
        street_number = random.randint(100, 9999)
        apartment = random.choice([None, f"Apt {random.randint(1, 999)}", f"Unit {random.randint(1, 999)}"])
        
        return f"{street_number} {street_name}", apartment

    def generate_realistic_name(self, user_num):
        """Generate realistic names"""
        first_names = [
            "John", "Jane", "Michael", "Sarah", "David", "Emily", "Robert", "Lisa",
            "James", "Jennifer", "William", "Jessica", "Richard", "Amanda", "Thomas",
            "Melissa", "Christopher", "Nicole", "Daniel", "Stephanie", "Matthew",
            "Rebecca", "Anthony", "Laura", "Mark", "Michelle"
        ]
        
        last_names = [
            "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
            "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez",
            "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
            "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez"
        ]
        
        middle_names = [
            "Alexander", "Marie", "Christopher", "Elizabeth", "Michael", "Anne",
            "David", "Grace", "Robert", "Claire", "James", "Victoria", "William",
            "Sophia", "Thomas", "Isabella", "Joseph", "Emma", "Daniel", "Olivia",
            "Matthew", "Ava", "Andrew", "Mia", "Joshua", "Charlotte"
        ]
        
        first_name = random.choice(first_names)
        last_name = random.choice(last_names)
        middle_name = random.choice([None, random.choice(middle_names)])
        
        return first_name, middle_name, last_name

    def handle(self, *args, **options):
        # Check if legacy tables exist
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = 'users_userauth'
                );
            """)
            legacy_users_table_exists = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = 'users_profiletable'
                );
            """)
            legacy_profiles_table_exists = cursor.fetchone()[0]
        
        if not legacy_users_table_exists or not legacy_profiles_table_exists:
            self.stdout.write(
                self.style.WARNING("⚠️  Legacy tables not found - migration may have been completed")
            )
            return

        # Ensure AccountType exists
        from apps.users.models import AccountType
        account_types = list(AccountType.objects.all())
        if not account_types:
            self.stdout.write(self.style.ERROR("No AccountType records found. Please create some first."))
            return

        created_phones = set()  # Track used phone numbers
        created_emails = set()  # Track used emails
        
        for i in range(1, 26):
            user_num = f"{i:03d}"
            
            # Generate unique email
            while True:
                email = self.generate_unique_email(i)
                if email not in created_emails:
                    created_emails.add(email)
                    break
            
            password = f"TestPass{user_num}!"
            first_name, middle_name, last_name = self.generate_realistic_name(i)

            # Generate unique phone number
            while True:
                phone = self.generate_unique_phone()
                if phone not in created_phones:
                    created_phones.add(phone)
                    break

            # Get location data
            country, state, city = self.get_random_location_data()
            
            # Generate realistic address
            street_address, apartment = self.generate_realistic_address(i)

            # Create user if not exists
            from apps.users.models import UserAuth
            user, created = UserAuth.objects.get_or_create(
                email=email,
                defaults={
                    "password": make_password(password),
                    "is_verified": True,
                    "is_active": True,
                    "is_staff": False,
                    "is_admin": False,
                    "is_two_factor_auth_active": False,
                    "is_login_by_social_login": False,
                    "login_count": random.randint(0, 100),
                    "invited_referral_code": self.generate_unique_referral_code(i),
                    "referral_code": self.generate_unique_referral_code(i),
                    "is_referred_user": random.choice([True, False]),
                    "is_referrer": random.choice([True, False]),
                    "hubspot_vid": f"vid_{random.randint(10000, 99999)}",
                    "subsbase_connected": random.choice([True, False]),
                    "otp": None,
                    "otp_expire_at": None,
                    "is_otp_expired": False,
                    "password_update_date": datetime.now().date() - timedelta(days=random.randint(1, 365)),
                    "two_factor_auth_update_date": datetime.now().date() - timedelta(days=random.randint(1, 365)),
                    "user_account_type_id": random.choice(account_types),
                }
            )

            if created:
                self.stdout.write(self.style.SUCCESS(f"Created user: {email}"))
            else:
                self.stdout.write(self.style.WARNING(f"User already exists: {email}"))

            # Create associated profile with comprehensive dummy data
            from apps.users.models import ProfileTable
            profile, prof_created = ProfileTable.objects.get_or_create(
                user_auth=user,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "middle_name": middle_name,
                    "phone_number": phone,
                    "phone_number_country_code": "+1",
                    "zip_code": f"{random.randint(10000, 99999)}",
                    "home_address": street_address,
                    "home_address_2": apartment,
                    "date_of_birth": datetime.now().date() - timedelta(days=random.randint(6570, 25550)),  # 18-70 years old
                    "i_agree_on_terms_and_conditions": True,
                    "is_customer": random.choice([True, False]),
                    "country_id": country,
                    "state_id": state,
                    "city_id": city,
                }
            )
            
            if prof_created:
                location_info = ""
                if country:
                    location_info = f" in {city.name if city else ''}, {state.name if state else ''}, {country.name if country else ''}"
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f"  Created profile for: {email} with phone: {phone}{location_info}"
                    )
                )
            else:
                self.stdout.write(self.style.WARNING(f"  Profile already exists for: {email}"))

        self.stdout.write(self.style.SUCCESS("Finished creating 25 legacy users and comprehensive profiles."))
        self.stdout.write(f"Created {len(created_phones)} unique phone numbers.")
        self.stdout.write(f"Created {len(created_emails)} unique emails.")
        self.stdout.write(self.style.SUCCESS("All profiles include realistic dummy data for testing migrations.")) 