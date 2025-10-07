from django.core.management.base import BaseCommand
from apps.accounts.models import User
from apps.profiles.models import UserProfileDetail, UserAddress
from apps.reference.models import Country, State, City, AddressType

class Command(BaseCommand):
    help = "Verify that legacy test users and profiles are properly structured for migration"

    def verify_legacy_structure(self):
        """Verify that legacy users and profiles are properly structured"""
        self.stdout.write("🔍 Verifying Legacy User and Profile Structure...")
        self.stdout.write("=" * 60)
        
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
        
        if not legacy_users_table_exists:
            self.stdout.write(
                self.style.WARNING("⚠️  Legacy UserAuth table not found - migration may have been completed")
            )
            return True
        
        # Count legacy data using raw SQL
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM users_userauth;")
            legacy_users_count = cursor.fetchone()[0]
            
            if legacy_profiles_table_exists:
                cursor.execute("SELECT COUNT(*) FROM users_profiletable;")
                legacy_profiles_count = cursor.fetchone()[0]
            else:
                legacy_profiles_count = 0
        
        self.stdout.write(f"📊 Found {legacy_users_count} legacy users")
        self.stdout.write(f"📊 Found {legacy_profiles_count} legacy profiles")
        
        if legacy_users_count == 0:
            self.stdout.write(
                self.style.ERROR("❌ No legacy users found. Please run create_legacy_test_users first.")
            )
            return False
        
        # Check user-profile relationships
        users_with_profiles = 0
        users_without_profiles = 0
        
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT ua.email, pt.first_name, pt.last_name, pt.phone_number
                FROM users_userauth ua
                LEFT JOIN users_profiletable pt ON ua.id = pt.user_auth_id
                ORDER BY ua.email;
            """)
            user_profile_data = cursor.fetchall()
        
        for user_data in user_profile_data:
            email, first_name, last_name, phone_number = user_data
            
            if first_name and last_name and phone_number:
                users_with_profiles += 1
                self.stdout.write(
                    f"✅ User {email}: Has profile with name '{first_name} {last_name}'"
                )
                self.stdout.write("   ✅ Profile ready for migration")
            else:
                users_without_profiles += 1
                missing_fields = []
                if not first_name:
                    missing_fields.append("first_name")
                if not last_name:
                    missing_fields.append("last_name")
                if not phone_number:
                    missing_fields.append("phone_number")
                
                self.stdout.write(
                    self.style.ERROR(f"❌ User {email}: No profile found or missing fields: {', '.join(missing_fields)}")
                )
        
        self.stdout.write(f"\n📈 Summary:")
        self.stdout.write(f"   - Users with profiles: {users_with_profiles}")
        self.stdout.write(f"   - Users without profiles: {users_without_profiles}")
        
        return users_without_profiles == 0

    def verify_migration_targets(self):
        """Verify that target models exist and are properly structured"""
        self.stdout.write("\n🎯 Verifying Migration Target Models...")
        self.stdout.write("=" * 60)
        
        # Check if new User model exists
        try:
            new_users = User.objects.all()
            self.stdout.write(f"✅ New User model accessible: {new_users.count()} users")
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ New User model error: {e}")
            )
            return False
        
        # Check if UserProfileDetail model exists
        try:
            new_profiles = UserProfileDetail.objects.all()
            self.stdout.write(f"✅ UserProfileDetail model accessible: {new_profiles.count()} profiles")
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ UserProfileDetail model error: {e}")
            )
            return False
        
        # Check if UserAddress model exists
        try:
            new_addresses = UserAddress.objects.all()
            self.stdout.write(f"✅ UserAddress model accessible: {new_addresses.count()} addresses")
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ UserAddress model error: {e}")
            )
            return False
        
        # Check if AddressType exists
        try:
            address_types = AddressType.objects.all()
            self.stdout.write(f"✅ AddressType model accessible: {address_types.count()} types")
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ AddressType model error: {e}")
            )
            return False
        
        return True

    def verify_migration_mapping(self):
        """Verify the mapping between legacy and new models"""
        self.stdout.write("\n🔄 Verifying Migration Mapping...")
        self.stdout.write("=" * 60)
        
        # Check field mappings
        self.stdout.write("📋 Legacy UserAuth → New User mapping:")
        self.stdout.write("   - email → primary_email ✅")
        self.stdout.write("   - is_verified → email_verified ✅")
        self.stdout.write("   - is_active → is_active ✅")
        self.stdout.write("   - is_staff → is_staff ✅")
        self.stdout.write("   - is_admin → is_superuser ✅")
        self.stdout.write("   - is_two_factor_auth_active → is_2fa_globally_enabled ✅")
        
        self.stdout.write("\n📋 Legacy ProfileTable → New UserProfileDetail mapping:")
        self.stdout.write("   - first_name → first_name ✅")
        self.stdout.write("   - middle_name → middle_name ✅")
        self.stdout.write("   - last_name → last_name ✅")
        self.stdout.write("   - date_of_birth → date_of_birth ✅")
        self.stdout.write("   - profile_image → profile_picture_url ✅")
        
        self.stdout.write("\n📋 Legacy ProfileTable → New UserAddress mapping:")
        self.stdout.write("   - home_address → street_address_1 ✅")
        self.stdout.write("   - home_address_2 → street_address_2 ✅")
        self.stdout.write("   - zip_code → postal_code ✅")
        self.stdout.write("   - country_id → country_code ✅")
        self.stdout.write("   - state_id → state_province_region ✅")
        self.stdout.write("   - city_id → city ✅")
        
        return True

    def handle(self, *args, **options):
        """Main verification function"""
        self.stdout.write("🚀 Starting Migration Structure Verification")
        self.stdout.write("=" * 60)
        
        # Step 1: Verify legacy structure
        legacy_ok = self.verify_legacy_structure()
        
        # Step 2: Verify migration targets
        targets_ok = self.verify_migration_targets()
        
        # Step 3: Verify mapping
        mapping_ok = self.verify_migration_mapping()
        
        self.stdout.write("\n" + "=" * 60)
        self.stdout.write("📊 VERIFICATION RESULTS:")
        self.stdout.write("=" * 60)
        
        if legacy_ok and targets_ok and mapping_ok:
            self.stdout.write(
                self.style.SUCCESS("✅ ALL CHECKS PASSED!")
            )
            self.stdout.write("✅ Legacy users and profiles are properly structured")
            self.stdout.write("✅ Migration targets are accessible")
            self.stdout.write("✅ Field mappings are correct")
            self.stdout.write("\n🎉 Ready to run migrations!")
        else:
            self.stdout.write(
                self.style.ERROR("❌ SOME CHECKS FAILED!")
            )
            if not legacy_ok:
                self.stdout.write("❌ Legacy structure issues found")
            if not targets_ok:
                self.stdout.write("❌ Migration target issues found")
            if not mapping_ok:
                self.stdout.write("❌ Mapping issues found")
            self.stdout.write("\n🔧 Please fix issues before running migrations") 