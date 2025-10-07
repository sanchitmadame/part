#!/usr/bin/env python
"""
Script to add user to legacy system (userapp_userauth table)
"""
import os
import django
import sys

# Setup Django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'partment.settings.development')
django.setup()

from django.db import connection
from django.contrib.auth.hashers import make_password

def add_legacy_user():
    """
    Add user to the legacy userapp_userauth table
    """
    email = 'testadmin@yopmail.com'
    password = 'testadmin@23'
    phone = '+2331132320'
    
    print("Adding user to legacy system...")
    print(f"Email: {email}")
    print(f"Phone: {phone}")
    
    try:
        with connection.cursor() as cursor:
            # First check if user already exists
            cursor.execute("SELECT id, email FROM userapp_userauth WHERE email = %s", [email])
            existing_user = cursor.fetchone()
            
            if existing_user:
                print(f"✅ User already exists!")
                print(f"Legacy User ID: {existing_user[0]}")
                print(f"Email: {existing_user[1]}")
                print(f"\nYou can now book properties using user_id={existing_user[0]}")
                return existing_user[0]
            
            # Hash the password
            hashed_password = make_password(password)
            
            # Insert new user into legacy system
            cursor.execute("""
                INSERT INTO userapp_userauth 
                (email, password, is_active, is_staff, is_superuser, is_verified, 
                 login_count, is_admin, is_login_by_social_login, is_two_factor_auth_active,
                 is_otp_expired, subsbase_connected, is_referred_user, is_referrer, "landlord_tour_Completed")
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
            """, [
                email,
                hashed_password,
                True,  # is_active
                False, # is_staff
                False, # is_superuser
                True,  # is_verified
                0,     # login_count
                False, # is_admin
                False, # is_login_by_social_login
                False, # is_two_factor_auth_active
                False, # is_otp_expired
                False, # subsbase_connected
                False, # is_referred_user
                False, # is_referrer
                False  # landlord_tour_Completed
            ])
            
            new_user_id = cursor.fetchone()[0]
            
            print("✅ Successfully added to legacy system!")
            print(f"🎯 Your Legacy User ID: {new_user_id}")
            print(f"📧 Email: {email}")
            print(f"📱 Phone: {phone}")
            print(f"🔒 Password: {password}")
            print(f"\n🚀 You can now book properties using user_id={new_user_id}")
            print(f"\n📋 Test booking command:")
            print(f"POST http://127.0.0.1:8000/api/v3/booking/allbooking/?property_id=138&user_id={new_user_id}")
            
            return new_user_id
            
    except Exception as e:
        if "duplicate key" in str(e).lower():
            print("⚠️  User might already exist. Let me check...")
            # Check existing user
            with connection.cursor() as cursor:
                cursor.execute("SELECT id, email FROM userapp_userauth WHERE email = %s", [email])
                existing_user = cursor.fetchone()
                if existing_user:
                    print(f"✅ Found existing user!")
                    print(f"Legacy User ID: {existing_user[0]}")
                    return existing_user[0]
        else:
            print(f"❌ Error adding user to legacy system: {e}")
            return None

if __name__ == '__main__':
    add_legacy_user()