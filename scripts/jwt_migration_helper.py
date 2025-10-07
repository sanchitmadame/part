#!/usr/bin/env python
"""
JWT Token Migration Helper Script

This script helps manage JWT token blacklist during the migration from
users.UserAuth (BIGINT) to accounts.User (UUID).

Usage:
    python scripts/jwt_migration_helper.py --action=backup
    python scripts/jwt_migration_helper.py --action=clear
    python scripts/jwt_migration_helper.py --action=verify
"""

import os
import sys
import django
import argparse
from datetime import datetime

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'partment.settings')
django.setup()

from django.db import connection
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken


def backup_jwt_tokens():
    """Backup JWT token data for audit purposes."""
    print("🔍 Backing up JWT token data...")
    
    outstanding_tokens = OutstandingToken.objects.all()
    blacklisted_tokens = BlacklistedToken.objects.all()
    
    backup_data = {
        'timestamp': datetime.now().isoformat(),
        'outstanding_tokens_count': outstanding_tokens.count(),
        'blacklisted_tokens_count': blacklisted_tokens.count(),
        'outstanding_tokens': list(outstanding_tokens.values()),
        'blacklisted_tokens': list(blacklisted_tokens.values())
    }
    
    # Save to file
    import json
    backup_file = f"jwt_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(backup_file, 'w') as f:
        json.dump(backup_data, f, indent=2, default=str)
    
    print(f"✅ JWT token backup saved to: {backup_file}")
    print(f"   - Outstanding tokens: {backup_data['outstanding_tokens_count']}")
    print(f"   - Blacklisted tokens: {backup_data['blacklisted_tokens_count']}")


def clear_jwt_tokens():
    """Clear all JWT tokens (users will need to re-authenticate)."""
    print("🗑️  Clearing all JWT tokens...")
    
    outstanding_count = OutstandingToken.objects.count()
    blacklisted_count = BlacklistedToken.objects.count()
    
    print(f"   - Outstanding tokens to clear: {outstanding_count}")
    print(f"   - Blacklisted tokens to clear: {blacklisted_count}")
    
    # Ask for confirmation
    response = input("⚠️  This will force all users to re-authenticate. Continue? (yes/no): ")
    if response.lower() != 'yes':
        print("❌ Operation cancelled.")
        return
    
    # Clear tokens
    OutstandingToken.objects.all().delete()
    BlacklistedToken.objects.all().delete()
    
    print("✅ All JWT tokens cleared successfully.")
    print("   - Users will need to re-authenticate on next request")


def verify_jwt_schema():
    """Verify JWT token blacklist schema is correct."""
    print("🔍 Verifying JWT token blacklist schema...")
    
    try:
        # Check if tables exist
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_name IN ('token_blacklist_outstandingtoken', 'token_blacklist_blacklistedtoken')
            """)
            tables = [row[0] for row in cursor.fetchall()]
        
        if not tables:
            print("❌ JWT token blacklist tables not found!")
            return False
        
        # Check created_at field
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name = 'token_blacklist_outstandingtoken' 
                AND column_name = 'created_at'
            """)
            created_at_info = cursor.fetchone()
        
        if not created_at_info:
            print("❌ created_at field not found in OutstandingToken table!")
            return False
        
        column_name, data_type, is_nullable, column_default = created_at_info
        
        print(f"   - created_at field: {data_type}")
        print(f"   - nullable: {is_nullable}")
        print(f"   - default: {column_default}")
        
        # Check if schema is compatible
        if is_nullable == 'NO' and not column_default:
            print("⚠️  Warning: created_at is NOT NULL without default - this may cause issues!")
            return False
        
        print("✅ JWT token blacklist schema looks good!")
        return True
        
    except Exception as e:
        print(f"❌ Error verifying schema: {e}")
        return False


def check_user_model_compatibility():
    """Check if current user model is compatible with JWT tokens."""
    print("🔍 Checking user model compatibility...")
    
    from django.conf import settings
    
    print(f"   - Current AUTH_USER_MODEL: {settings.AUTH_USER_MODEL}")
    
    try:
        # Try to get a sample token
        sample_token = OutstandingToken.objects.first()
        if sample_token and sample_token.user:
            print(f"   - Sample token user type: {type(sample_token.user)}")
            print(f"   - Sample token user ID: {sample_token.user.pk}")
            print(f"   - Sample token user ID type: {type(sample_token.user.pk)}")
            
            # Check if user ID is UUID or BIGINT
            if hasattr(sample_token.user.pk, 'hex'):
                print("   - User ID is UUID format ✅")
            else:
                print("   - User ID is BIGINT format ⚠️")
                
        else:
            print("   - No sample tokens found")
            
    except Exception as e:
        print(f"❌ Error checking compatibility: {e}")


def main():
    parser = argparse.ArgumentParser(description='JWT Token Migration Helper')
    parser.add_argument('--action', choices=['backup', 'clear', 'verify', 'check'], 
                       required=True, help='Action to perform')
    
    args = parser.parse_args()
    
    if args.action == 'backup':
        backup_jwt_tokens()
    elif args.action == 'clear':
        clear_jwt_tokens()
    elif args.action == 'verify':
        verify_jwt_schema()
    elif args.action == 'check':
        check_user_model_compatibility()


if __name__ == '__main__':
    main() 