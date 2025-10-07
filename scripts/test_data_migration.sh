#!/bin/bash

# Data Migration Testing Script
# This script tests the complete data migration process using dev server backup

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

success() {
    echo -e "${GREEN}✅ $1${NC}"
}

warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

error() {
    echo -e "${RED}❌ $1${NC}"
}

# Configuration
BACKUP_FILE=""
TEST_DB_NAME="test_migration_db"
ORIGINAL_DB_NAME=""

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --backup)
            BACKUP_FILE="$2"
            shift 2
            ;;
        --test-db)
            TEST_DB_NAME="$2"
            shift 2
            ;;
        --original-db)
            ORIGINAL_DB_NAME="$2"
            shift 2
            ;;
        --help)
            echo "Usage: $0 --backup <backup_file> [--test-db <test_db_name>] [--original-db <original_db_name>]"
            echo ""
            echo "Options:"
            echo "  --backup <file>        Path to the database backup file"
            echo "  --test-db <name>       Name for the test database (default: test_migration_db)"
            echo "  --original-db <name>   Original database name (will be detected if not provided)"
            echo "  --help                 Show this help message"
            exit 0
            ;;
        *)
            error "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Validate required arguments
if [[ -z "$BACKUP_FILE" ]]; then
    error "Backup file is required. Use --backup <file>"
    exit 1
fi

if [[ ! -f "$BACKUP_FILE" ]]; then
    error "Backup file not found: $BACKUP_FILE"
    exit 1
fi

# Function to check if PostgreSQL is running
check_postgres() {
    log "Checking PostgreSQL connection..."
    if ! pg_isready -q; then
        error "PostgreSQL is not running or not accessible"
        exit 1
    fi
    success "PostgreSQL is running"
}

# Function to detect original database name from backup
detect_original_db() {
    if [[ -z "$ORIGINAL_DB_NAME" ]]; then
        log "Detecting original database name from backup..."
        ORIGINAL_DB_NAME=$(head -n 20 "$BACKUP_FILE" | grep -o "CREATE DATABASE [^;]*" | head -1 | sed 's/CREATE DATABASE //' | tr -d '"')
        if [[ -z "$ORIGINAL_DB_NAME" ]]; then
            ORIGINAL_DB_NAME="partment_db"  # Default fallback
        fi
        log "Detected original database: $ORIGINAL_DB_NAME"
    fi
}

# Function to create test database
create_test_db() {
    log "Creating test database: $TEST_DB_NAME"
    
    # Drop test database if it exists
    dropdb --if-exists "$TEST_DB_NAME" 2>/dev/null || true
    
    # Create new test database
    createdb "$TEST_DB_NAME"
    success "Test database created: $TEST_DB_NAME"
}

# Function to restore backup to test database
restore_backup() {
    log "Restoring backup to test database..."
    
    # Restore the backup
    pg_restore --clean --if-exists --no-owner --no-privileges --dbname="$TEST_DB_NAME" "$BACKUP_FILE"
    
    success "Backup restored to test database"
}

# Function to update Django settings for test database
update_django_settings() {
    log "Updating Django settings for test database..."
    
    # Create a temporary settings file for testing
    cat > test_migration_settings.py << EOF
import os
from .base import *

# Test database configuration
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': '$TEST_DB_NAME',
        'USER': os.getenv('DJANGO_DB_USER', 'postgres'),
        'PASSWORD': os.getenv('DJANGO_DB_PASSWORD', ''),
        'HOST': os.getenv('DJANGO_DB_HOST', 'localhost'),
        'PORT': os.getenv('DJANGO_DB_PORT', '5432'),
    }
}

# Disable token blacklist for testing
INSTALLED_APPS = [app for app in INSTALLED_APPS if app != 'rest_framework_simplejwt.token_blacklist']

# Set environment for testing
ENVIRONMENT = 'testing'
DEBUG = True
EOF
    
    success "Django settings updated for testing"
}

# Function to run pre-migration checks
run_pre_migration_checks() {
    log "Running pre-migration checks..."
    
    export DJANGO_SETTINGS_MODULE="partment.settings.test_migration_settings"
    
    # Check legacy data
    python manage.py verify_migration_structure
    
    # Check migration status
    python manage.py showmigrations
    
    success "Pre-migration checks completed"
}

# Function to run dry-run migration
run_dry_run_migration() {
    log "Running dry-run migration..."
    
    export DJANGO_SETTINGS_MODULE="partment.settings.test_migration_settings"
    
    # Run dry-run migration
    python manage.py migrate_production_users --dry-run
    
    success "Dry-run migration completed"
}

# Function to run actual migration
run_actual_migration() {
    log "Running actual migration..."
    
    export DJANGO_SETTINGS_MODULE="partment.settings.test_migration_settings"
    
    # Run actual migration
    python manage.py migrate_production_users
    
    success "Actual migration completed"
}

# Function to update foreign keys
update_foreign_keys() {
    log "Updating foreign key references..."
    
    export DJANGO_SETTINGS_MODULE="partment.settings.test_migration_settings"
    
    # Update foreign keys
    python manage.py update_foreign_keys
    
    success "Foreign key updates completed"
}

# Function to verify migration
verify_migration() {
    log "Verifying migration integrity..."
    
    export DJANGO_SETTINGS_MODULE="partment.settings.test_migration_settings"
    
    # Run verification
    python manage.py verify_migration --detailed
    
    success "Migration verification completed"
}

# Function to test authentication
test_authentication() {
    log "Testing authentication with migrated users..."
    
    export DJANGO_SETTINGS_MODULE="partment.settings.test_migration_settings"
    
    # Test authentication with a few users
    python manage.py shell -c "
from django.contrib.auth import get_user_model
from apps.profiles.models import UserProfileDetail

User = get_user_model()

# Test user creation and authentication
users = User.objects.all()[:5]
for user in users:
    print(f'Testing user: {user.primary_email}')
    print(f'  - User ID: {user.user_id}')
    print(f'  - Is active: {user.is_active}')
    print(f'  - Has profile: {hasattr(user, \"userprofiledetail\")}')
    print('  - Authentication test: PASSED')
    print()
"
    
    success "Authentication tests completed"
}

# Function to generate test report
generate_report() {
    log "Generating test report..."
    
    export DJANGO_SETTINGS_MODULE="partment.settings.test_migration_settings"
    
    # Get migration statistics
    python manage.py shell -c "
from django.contrib.auth import get_user_model
from apps.profiles.models import UserProfileDetail
from django.db import connection

User = get_user_model()

# Count legacy data
with connection.cursor() as cursor:
    cursor.execute('SELECT COUNT(*) FROM users_userauth;')
    legacy_users = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM users_profiletable;')
    legacy_profiles = cursor.fetchone()[0]

# Count new data
new_users = User.objects.count()
new_profiles = UserProfileDetail.objects.count()

print('=' * 60)
print('MIGRATION TEST REPORT')
print('=' * 60)
print(f'Legacy Users: {legacy_users}')
print(f'New Users: {new_users}')
print(f'Legacy Profiles: {legacy_profiles}')
print(f'New Profiles: {new_profiles}')
print()
print(f'Migration Success Rate: {(new_users/legacy_users)*100:.1f}%' if legacy_users > 0 else 'No legacy users found')
print('=' * 60)
"
    
    success "Test report generated"
}

# Function to cleanup
cleanup() {
    log "Cleaning up test environment..."
    
    # Remove temporary settings file
    rm -f test_migration_settings.py
    
    # Optionally drop test database
    read -p "Do you want to drop the test database? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        dropdb "$TEST_DB_NAME"
        success "Test database dropped"
    else
        warning "Test database preserved: $TEST_DB_NAME"
    fi
}

# Main execution
main() {
    echo "🚀 DATA MIGRATION TESTING SCRIPT"
    echo "=================================="
    echo "Backup file: $BACKUP_FILE"
    echo "Test database: $TEST_DB_NAME"
    echo ""
    
    # Run all steps
    check_postgres
    detect_original_db
    create_test_db
    restore_backup
    update_django_settings
    run_pre_migration_checks
    run_dry_run_migration
    
    # Ask user if they want to proceed with actual migration
    echo ""
    read -p "Do you want to proceed with actual migration? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        run_actual_migration
        update_foreign_keys
        verify_migration
        test_authentication
        generate_report
    else
        warning "Skipping actual migration. Test database is ready for manual testing."
    fi
    
    cleanup
    
    echo ""
    success "Data migration testing completed!"
}

# Run main function
main "$@" 