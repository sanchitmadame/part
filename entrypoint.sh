#!/bin/bash
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

echo_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

echo_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Debug function to check file structure
debug_file_structure() {
    echo_info "=== DEBUG: File structure check ==="
    echo "Current working directory: $(pwd)"
    echo "USER: $(whoami)"
    echo "PYTHONPATH: $PYTHONPATH"
    
    echo_info "=== Top-level directories ==="
    ls -la /api_development/ || echo "Failed to list /api_development/"
    
    echo_info "=== Apps directory check ==="
    if [ -d "/api_development/apps" ]; then
        echo "apps directory exists"
        ls -la /api_development/apps/ || echo "Failed to list apps/"
    else
        echo "apps directory does not exist"
    fi
    
    echo_info "=== Looking for audit directory ==="
    if [ -d "/api_development/apps/audit" ]; then
        echo "audit directory exists"
        ls -la /api_development/apps/audit/ || echo "Failed to list audit/"
    else
        echo "audit directory does not exist"
    fi
    
    echo_info "=== Looking for constants directory ==="
    if [ -d "/api_development/apps/audit/constants" ]; then
        echo "constants directory exists"
        ls -la /api_development/apps/audit/constants/ || echo "Failed to list constants/"
    else
        echo "constants directory does not exist"
    fi
    
    echo_info "=== Looking for audit_events.py ==="
    if [ -f "/api_development/apps/audit/constants/audit_events.py" ]; then
        echo "audit_events.py exists"
        ls -la /api_development/apps/audit/constants/audit_events.py
    else
        echo "audit_events.py does not exist"
    fi
    
    echo_info "=== Checking for __init__.py files ==="
    echo "apps/__init__.py exists: $([ -f '/api_development/apps/__init__.py' ] && echo 'YES' || echo 'NO')"
    echo "apps/audit/__init__.py exists: $([ -f '/api_development/apps/audit/__init__.py' ] && echo 'YES' || echo 'NO')"
    echo "apps/audit/constants/__init__.py exists: $([ -f '/api_development/apps/audit/constants/__init__.py' ] && echo 'YES' || echo 'NO')"
    
    echo_info "=== Find all Python files ==="
    find /api_development -name "*.py" | grep -E "(audit|constants)" | head -10 || echo "No matching files found"
    
    echo_info "=== Current sys.path from Python ==="
    python -c "import sys; print('\n'.join(sys.path))"
}

# Run debug info
debug_file_structure

# Create missing __init__.py files
create_init_files() {
    echo_info "Creating missing __init__.py files..."
    
    # Create __init__.py files for Python packages
    touch /api_development/apps/__init__.py 2>/dev/null || true
    touch /api_development/apps/audit/__init__.py 2>/dev/null || true
    touch /api_development/apps/audit/constants/__init__.py 2>/dev/null || true
    
    # Find all directories under apps and create __init__.py
    find /api_development/apps -type d -exec touch {}/__init__.py \; 2>/dev/null || true
}

create_init_files

# Wait for Postgres to be ready
DB_HOST=${DB_HOST:-db}
DB_PORT=${DB_PORT:-5432}
DB_USER=${DJANGO_DB_USER:-postgres}
DB_NAME=${DJANGO_DB_NAME:-postgres}

echo_info "Waiting for postgres at $DB_HOST:$DB_PORT..."
attempt=0
max_attempts=60

while ! nc -z $DB_HOST $DB_PORT; do
    attempt=$((attempt + 1))
    if [ $attempt -eq $max_attempts ]; then
        echo_error "PostgreSQL connection failed after $max_attempts attempts"
        exit 1
    fi
    echo_warn "Attempt $attempt/$max_attempts: PostgreSQL not ready, waiting..."
    sleep 1
done

echo_info "PostgreSQL is up!"

# Wait for Redis to be ready (if using Redis)
REDIS_HOST=${REDIS_HOST:-redis}
REDIS_PORT=${REDIS_PORT:-6379}

echo_info "Waiting for Redis at $REDIS_HOST:$REDIS_PORT..."
attempt=0
while ! nc -z $REDIS_HOST $REDIS_PORT; do
    attempt=$((attempt + 1))
    if [ $attempt -eq 30 ]; then
        echo_warn "Redis connection failed after 30 attempts, continuing anyway..."
        break
    fi
    sleep 1
done

if nc -z $REDIS_HOST $REDIS_PORT; then
    echo_info "Redis is up!"
fi

# Check if this is a management command (like migrations)
if [[ "$1" == "python" && "$2" == "manage.py" ]]; then
    echo_info "Running Django management command: $*"
    exec "$@"
    exit 0
fi

# Check if this is a Celery command
if [[ "$1" == "celery" ]]; then
    echo_info "Starting Celery: $*"
    exec "$@"
    exit 0
fi

# For web server, run collect static files
if [[ "$1" == "python" && "$2" == "manage.py" && "$3" == "runserver" ]] || [[ "$1" == "gunicorn" ]]; then
    echo_info "Preparing Django application..."
    
    # Collect static files
    echo_info "Collecting static files..."
    python manage.py collectstatic --noinput || {
        echo_warn "Static files collection failed, continuing..."
    }
    
    # Create superuser if specified
    if [[ -n "$DJANGO_SUPERUSER_USERNAME" && -n "$DJANGO_SUPERUSER_PASSWORD" && -n "$DJANGO_SUPERUSER_EMAIL" ]]; then
        echo_info "Creating superuser..."
        python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(username='$DJANGO_SUPERUSER_USERNAME').exists():
    User.objects.create_superuser('$DJANGO_SUPERUSER_USERNAME', '$DJANGO_SUPERUSER_EMAIL', '$DJANGO_SUPERUSER_PASSWORD')
    print('Superuser created successfully')
else:
    print('Superuser already exists')
"
    fi
fi

echo_info "Starting application: $*"
exec "$@"