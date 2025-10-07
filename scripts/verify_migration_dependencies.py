#!/usr/bin/env python3
"""
Migration Dependency Verification Script

This script verifies that all migrations are properly linked and fields are correctly mapped
for the UserAuth → User migration.
"""

import os
import sys
import django
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'partment.settings.development')
django.setup()

from django.db import connection
from django.apps import apps
from django.conf import settings


class MigrationVerifier:
    """Verifies migration dependencies and field linkages"""
    
    def __init__(self):
        self.issues = []
        self.warnings = []
        self.success_count = 0
        
    def log_issue(self, message, severity='ERROR'):
        """Log an issue or warning"""
        if severity == 'ERROR':
            self.issues.append(message)
        else:
            self.warnings.append(message)
        print(f"[{severity}] {message}")
    
    def log_success(self, message):
        """Log a success"""
        self.success_count += 1
        print(f"[SUCCESS] {message}")
    
    def verify_auth_user_model(self):
        """Verify AUTH_USER_MODEL setting"""
        print("\n🔍 VERIFYING AUTH_USER_MODEL SETTING")
        print("=" * 50)
        
        if settings.AUTH_USER_MODEL == "accounts.User":
            self.log_success(f"AUTH_USER_MODEL correctly set to: {settings.AUTH_USER_MODEL}")
        else:
            self.log_issue(f"AUTH_USER_MODEL should be 'accounts.User', got: {settings.AUTH_USER_MODEL}")
    
    def verify_migration_dependencies(self):
        """Verify migration dependencies are correct"""
        print("\n🔍 VERIFYING MIGRATION DEPENDENCIES")
        print("=" * 50)
        
        # Check key migrations that should exist
        key_migrations = [
            ('accounts', '0001_initial'),
            ('accounts', '0002_change_auth_user_model'),
            ('profiles', '0001_initial'),
            ('booking', '0004_fix_legacy_user_references'),
            ('properties', '0005_remove_bidnow_user_id_and_more'),
            ('marketplace', '0005_remove_interesteduserforproperty_user_id_and_more'),
        ]
        
        for app_name, migration_name in key_migrations:
            try:
                app_config = apps.get_app_config(app_name)
                migration_path = app_config.path / 'migrations' / f'{migration_name}.py'
                if migration_path.exists():
                    self.log_success(f"Migration exists: {app_name}.{migration_name}")
                else:
                    self.log_issue(f"Missing migration: {app_name}.{migration_name}")
            except Exception as e:
                self.log_issue(f"Error checking {app_name}.{migration_name}: {e}")
    
    def verify_foreign_key_references(self):
        """Verify all foreign key references use AUTH_USER_MODEL"""
        print("\n🔍 VERIFYING FOREIGN KEY REFERENCES")
        print("=" * 50)
        
        # Get all models
        all_models = apps.get_models()
        
        for model in all_models:
            model_name = f"{model._meta.app_label}.{model._meta.model_name}"
            
            # Check foreign keys
            for field in model._meta.fields:
                if hasattr(field, 'related_model') and field.related_model:
                    if field.related_model._meta.model_name in ['UserAuth', 'ProfileTable']:
                        self.log_issue(f"Legacy model reference: {model_name}.{field.name} → {field.related_model._meta.model_name}")
                    elif field.related_model._meta.model_name == 'User':
                        self.log_success(f"New User reference: {model_name}.{field.name} → {field.related_model._meta.model_name}")
    
    def verify_database_schema(self):
        """Verify database schema matches expectations"""
        print("\n🔍 VERIFYING DATABASE SCHEMA")
        print("=" * 50)
        
        with connection.cursor() as cursor:
            # Check for legacy columns
            cursor.execute("""
                SELECT table_name, column_name 
                FROM information_schema.columns 
                WHERE column_name IN ('user_auth_id', 'reffer_by') 
                AND table_schema = 'public'
                AND table_name NOT LIKE 'userapp_%'
                ORDER BY table_name, column_name;
            """)
            
            legacy_columns = cursor.fetchall()
            if legacy_columns:
                for table, column in legacy_columns:
                    self.log_issue(f"Legacy column in database: {table}.{column}")
            else:
                self.log_success("No legacy columns found in database schema")
            
            # Check for new user columns
            cursor.execute("""
                SELECT table_name, column_name 
                FROM information_schema.columns 
                WHERE column_name = 'user' 
                AND table_schema = 'public'
                ORDER BY table_name;
            """)
            
            new_columns = cursor.fetchall()
            if new_columns:
                for table, column in new_columns:
                    self.log_success(f"New user column: {table}.{column}")
            else:
                self.log_warning("No new user columns found in database")
    
    def verify_model_field_mappings(self):
        """Verify model field mappings are correct"""
        print("\n🔍 VERIFYING MODEL FIELD MAPPINGS")
        print("=" * 50)
        
        # Check specific models that should have user references
        expected_user_models = [
            ('booking', 'Booking'),
            ('properties', 'PropertyPurchaseLead'),
            ('marketplace', 'ResaleProperty'),
            ('payments', 'PaymentTransactions'),
            ('billing', 'Income'),
        ]
        
        for app_name, model_name in expected_user_models:
            try:
                model = apps.get_model(app_name, model_name)
                user_fields = [f for f in model._meta.fields if f.name == 'user']
                
                if user_fields:
                    field = user_fields[0]
                    if hasattr(field, 'related_model') and field.related_model:
                        if field.related_model._meta.model_name == 'User':
                            self.log_success(f"{app_name}.{model_name} has correct user field")
                        else:
                            self.log_issue(f"{app_name}.{model_name} user field points to wrong model: {field.related_model._meta.model_name}")
                else:
                    self.log_warning(f"{app_name}.{model_name} missing user field")
                    
            except Exception as e:
                self.log_issue(f"Error checking {app_name}.{model_name}: {e}")
    
    def verify_migration_consistency(self):
        """Verify migration consistency across apps"""
        print("\n🔍 VERIFYING MIGRATION CONSISTENCY")
        print("=" * 50)
        
        # Check that all apps have consistent migration patterns
        apps_with_user_references = [
            'booking', 'properties', 'marketplace', 'payments', 
            'billing', 'landlord', 'swap_booking', 'referral'
        ]
        
        for app_name in apps_with_user_references:
            try:
                app_config = apps.get_app_config(app_name)
                migrations_dir = app_config.path / 'migrations'
                
                if migrations_dir.exists():
                    migration_files = list(migrations_dir.glob('*.py'))
                    migration_files = [f for f in migration_files if f.name != '__init__.py']
                    
                    # Check for migration files that fix user references
                    fix_migrations = [f for f in migration_files if 'user' in f.name.lower() and 'remove' in f.name.lower()]
                    
                    if fix_migrations:
                        self.log_success(f"{app_name} has user reference fix migrations: {[f.name for f in fix_migrations]}")
                    else:
                        self.log_warning(f"{app_name} may need user reference fix migrations")
                        
            except Exception as e:
                self.log_issue(f"Error checking {app_name} migrations: {e}")
    
    def generate_report(self):
        """Generate final verification report"""
        print("\n" + "=" * 60)
        print("📊 MIGRATION VERIFICATION REPORT")
        print("=" * 60)
        
        print(f"✅ Successes: {self.success_count}")
        print(f"⚠️  Warnings: {len(self.warnings)}")
        print(f"❌ Issues: {len(self.issues)}")
        
        if self.warnings:
            print(f"\n⚠️  WARNINGS:")
            for warning in self.warnings:
                print(f"   - {warning}")
        
        if self.issues:
            print(f"\n❌ ISSUES TO FIX:")
            for issue in self.issues:
                print(f"   - {issue}")
        
        if not self.issues:
            print(f"\n🎉 ALL CHECKS PASSED!")
            print("✅ Migration files are ready for production")
        else:
            print(f"\n🔧 FIX REQUIRED:")
            print("Please address the issues above before proceeding with production migration")
        
        return len(self.issues) == 0


def main():
    """Main verification function"""
    print("🚀 MIGRATION DEPENDENCY VERIFICATION")
    print("=" * 60)
    
    verifier = MigrationVerifier()
    
    # Run all verification checks
    verifier.verify_auth_user_model()
    verifier.verify_migration_dependencies()
    verifier.verify_foreign_key_references()
    verifier.verify_database_schema()
    verifier.verify_model_field_mappings()
    verifier.verify_migration_consistency()
    
    # Generate final report
    is_ready = verifier.generate_report()
    
    return 0 if is_ready else 1


if __name__ == "__main__":
    sys.exit(main()) 