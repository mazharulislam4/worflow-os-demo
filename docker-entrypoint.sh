#!/bin/bash
set -e

# Wait for database
echo "Waiting for database..."
while ! pg_isready -h ${DB_HOST:-postgres} -p ${DB_PORT:-5432} -U ${DB_USER:-postgres}; do
    echo "Database is unavailable - sleeping"
    sleep 1
done
echo "Database is up!"

# Wait for Redis
echo "Waiting for Redis..."
while ! curl -f redis://${REDIS_HOST:-redis}:${REDIS_PORT:-6379}/ping; do
    echo "Redis is unavailable - sleeping"
    sleep 1
done
echo "Redis is up!"

# Run migrations
echo "Running database migrations..."
python manage.py migrate --noinput

# Create superuser if it doesn't exist
echo "Creating superuser..."
python manage.py shell -c "
from django.contrib.auth.models import User
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
    print('Superuser created: admin/admin123')
else:
    print('Superuser already exists')
"

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Starting application..."
exec "$@"
