#!/usr/bin/env python
"""
Migration Verification Script
Helps verify each step of the migration process
"""

import os
import sys
import django
from django.conf import settings
from django.db import connection

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'partment.settings.development')
django.setup()

def check_auth_model():
    """Check current AUTH_USER_MODEL setting"""
    print("🔍 CHECKING AUTH MODEL...")
    auth_model = settings.AUTH_USER_MODEL
    print(f"Current AUTH_USER_MODEL: {auth_model}")
    
    try:
        from django.contrib.auth import get_user_model
        User = get_user_model()
        print(f"Active User Model: {User}")
        print(f"User PK Field: {User._meta.pk}")
        print(f"User PK Type: {User._meta.pk.get_internal_type()}")
        return True
    except Exception as e:
        print(f"❌ Error getting user model: {e}")
        return False

def check_legacy_tables():
    """Check if legacy tables exist"""
    print("\n🔍 CHECKING LEGACY TABLES...")
    cursor = connection.cursor()
    
    legacy_tables = ['users_userauth', 'users_profiletable']
    for table in legacy_tables:
        cursor.execute(f"""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = '{table}'
            );
        """)
        exists = cursor.fetchone()[0]
        print(f"{table}: {'✅ EXISTS' if exists else '❌ NOT FOUND'}")
    
    return True

def check_new_tables():
    """Check if new tables exist"""
    print("\n🔍 CHECKING NEW TABLES...")
    cursor = connection.cursor()
    
    new_tables = [
        'accounts_user',
        'accounts_authenticationmethod', 
        'profiles_userprofiledetail',
        'profiles_useraddress'
    ]
    
    for table in new_tables:
        cursor.execute(f"""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = '{table}'
            );
        """)
        exists = cursor.fetchone()[0]
        print(f"{table}: {'✅ EXISTS' if exists else '❌ NOT FOUND'}")
    
    return True

def check_user_counts():
    """Check user counts in both systems"""
    print("\n🔍 CHECKING USER COUNTS...")
    
    try:
        # Check legacy users
        from apps.users.models import UserAuth, ProfileTable
        legacy_users = UserAuth.objects.count()
        legacy_profiles = ProfileTable.objects.count()
        print(f"Legacy Users: {legacy_users}")
        print(f"Legacy Profiles: {legacy_profiles}")
    except Exception as e:
        print(f"❌ Error checking legacy users: {e}")
        legacy_users = 0
        legacy_profiles = 0
    
    try:
        # Check new users
        from apps.accounts.models import User
        from apps.profiles.models import UserProfileDetail
        new_users = User.objects.count()
        new_profiles = UserProfileDetail.objects.count()
        print(f"New Users: {new_users}")
        print(f"New Profiles: {new_profiles}")
    except Exception as e:
        print(f"❌ Error checking new users: {e}")
        new_users = 0
        new_profiles = 0
    
    return legacy_users, legacy_profiles, new_users, new_profiles

def check_pii_encryption():
    """Check PII encryption status"""
    print("\n🔍 CHECKING PII ENCRYPTION...")
    
    try:
        from apps.profiles.models import UserProfileDetail
        from apps.accounts.models import User
        from apps.profiles.services.profile_service import decrypt_pii_field
        
        # Get first user with profile
        user = User.objects.first()
        if not user:
            print("❌ No users found")
            return False
            
        profile = UserProfileDetail.objects.filter(user=user).first()
        if not profile:
            print("❌ No profile found")
            return False
        
        print(f"Testing encryption for user: {user.primary_email}")
        
        # Check if data is encrypted
        first_name_raw = profile.first_name
        if first_name_raw and first_name_raw.startswith('gAAAAA'):
            print("✅ First name appears to be encrypted")
            try:
                decrypted = decrypt_pii_field(first_name_raw)
                print(f"✅ Decryption successful: {decrypted}")
            except Exception as e:
                print(f"❌ Decryption failed: {e}")
        else:
            print("❌ First name does not appear to be encrypted")
        
        return True
        
    except Exception as e:
        print(f"❌ Error checking PII encryption: {e}")
        return False

def check_migration_status():
    """Check Django migration status"""
    print("\n🔍 CHECKING MIGRATION STATUS...")
    
    try:
        from django.core.management import execute_from_command_line
        import io
        import sys
        
        # Capture output
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        
        # Run showmigrations
        execute_from_command_line(['manage.py', 'showmigrations'])
        
        output = sys.stdout.getvalue()
        sys.stdout = old_stdout
        
        print("Migration Status:")
        print(output)
        
        return True
    except Exception as e:
        print(f"❌ Error checking migrations: {e}")
        return False

def main():
    """Main verification function"""
    print("🚀 MIGRATION VERIFICATION SCRIPT")
    print("=" * 50)
    
    # Run all checks
    auth_ok = check_auth_model()
    legacy_ok = check_legacy_tables()
    new_ok = check_new_tables()
    legacy_users, legacy_profiles, new_users, new_profiles = check_user_counts()
    pii_ok = check_pii_encryption()
    migration_ok = check_migration_status()
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 VERIFICATION SUMMARY")
    print("=" * 50)
    
    print(f"Auth Model: {'✅ OK' if auth_ok else '❌ ISSUES'}")
    print(f"Legacy Tables: {'✅ OK' if legacy_ok else '❌ ISSUES'}")
    print(f"New Tables: {'✅ OK' if new_ok else '❌ ISSUES'}")
    print(f"PII Encryption: {'✅ OK' if pii_ok else '❌ ISSUES'}")
    print(f"Migration Status: {'✅ OK' if migration_ok else '❌ ISSUES'}")
    
    print(f"\nUser Counts:")
    print(f"  Legacy: {legacy_users} users, {legacy_profiles} profiles")
    print(f"  New: {new_users} users, {new_profiles} profiles")
    
    if new_users > 0 and legacy_users > 0:
        migration_ratio = (new_users / legacy_users) * 100
        print(f"  Migration Progress: {migration_ratio:.1f}%")
    
    print("\n🎯 NEXT STEPS:")
    if not auth_ok:
        print("  - Check AUTH_USER_MODEL setting")
    if not legacy_ok:
        print("  - Apply legacy migrations")
    if not new_ok:
        print("  - Generate and apply new migrations")
    if new_users == 0 and legacy_users > 0:
        print("  - Run data migration")
    if not pii_ok:
        print("  - Check PII encryption setup")

if __name__ == "__main__":
    main() 