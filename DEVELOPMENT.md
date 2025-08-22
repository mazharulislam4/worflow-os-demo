# Development Setup Guide

## Quick Start (Automated)

Run the automated development script:
```bash
./run_dev.sh
```

This will start:
- Redis (if not already running)
- Celery worker
- Celery beat scheduler 
- Django development server

## Manual Setup

If you prefer to run services manually in separate terminals:

### Terminal 1: Redis
```bash
# Start Redis (only needed once per system restart)
brew services start redis

# Or run directly:
# /opt/homebrew/opt/redis/bin/redis-server /opt/homebrew/etc/redis.conf
```

### Terminal 2: Celery Worker
```bash
cd "/path/to/wf-builder"
source venv/bin/activate
celery -A core worker --loglevel=info
```

### Terminal 3: Celery Beat (Scheduler)
```bash
cd "/path/to/wf-builder"
source venv/bin/activate
celery -A core beat --loglevel=info
```

### Terminal 4: Django Development Server
```bash
cd "/path/to/wf-builder"
source venv/bin/activate
python manage.py runserver
```

## Service URLs

Once all services are running:

- **Django Admin**: http://127.0.0.1:8000/admin/
- **Swagger API Documentation**: http://127.0.0.1:8000/swagger/
- **ReDoc API Documentation**: http://127.0.0.1:8000/redoc/
- **Workflow API**: http://127.0.0.1:8000/workflow/api/
- **Service Management API**: http://127.0.0.1:8000/api/sm/

## Monitoring

### Check service status:
```bash
# Check Redis
redis-cli ping

# Check Django
curl http://127.0.0.1:8000/workflow/api/health/

# Check if ports are in use
lsof -i :6379  # Redis
lsof -i :8000  # Django
```

### View logs:
```bash
# If using automated script:
tail -f logs/django.log
tail -f logs/celery_worker.log
tail -f logs/celery_beat.log

# If running manually, logs appear in the respective terminals
```

## Stopping Services

### Automated script:
Press `Ctrl+C` in the terminal running `./run_dev.sh`

### Manual:
Press `Ctrl+C` in each terminal, or:
```bash
# Stop Redis
brew services stop redis

# Kill Django/Celery processes
pkill -f "python manage.py runserver"
pkill -f "celery -A core worker"
pkill -f "celery -A core beat"
```

## Production Deployment

For production, use:
- Docker Compose (see docker-compose.prod.yml)
- Or proper WSGI/ASGI server like Gunicorn/Daphne
- Redis in production mode
- Celery with proper process management (supervisord, systemd)
