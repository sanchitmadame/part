#!/usr/bin/env python
"""
Script to create a superuser for the Django application
"""
import os
import django
import sys

# Setup Django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'partment.settings.development')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

def create_superuser():
    email = 'admin@example.com'
    phone = '+1234567890'
    password = 'admin123'
    
    # Check if superuser already exists
    if User.objects.filter(primary_email=email).exists():
        print(f"Superuser with email {email} already exists!")
        user = User.objects.get(primary_email=email)
        print(f"User ID: {user.user_id}")
        print(f"Email: {user.primary_email}")
        print(f"Phone: {user.primary_phone}")
        print(f"Is staff: {user.is_staff}")
        print(f"Is superuser: {user.is_superuser}")
        print("\nYou can now access Django Admin at: http://127.0.0.1:8000/admin/")
        return
    
    # Check if phone number already exists
    if User.objects.filter(primary_phone=phone).exists():
        print(f"User with phone {phone} already exists!")
        # Use a different phone for the new superuser
        phone = '+1234567891'
    
    try:
        # Create superuser using the manager method
        user = User.objects.create_superuser(
            primary_email=email,
            primary_phone=phone
        )
        
        # Set password using the custom method
        user.set_password(password)
        user.save()
        
        print("Superuser created successfully!")
        print(f"Email: {email}")
        print(f"Phone: {phone}")
        print(f"Password: {password}")
        print("\nYou can now access Django Admin at: http://127.0.0.1:8000/admin/")
        
    except Exception as e:
        print(f"Error creating superuser: {e}")

if __name__ == '__main__':
    create_superuser()