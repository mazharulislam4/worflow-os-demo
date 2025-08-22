#!/bin/bash
# Development setup script for Workflow Builder

echo "🚀 Setting up Workflow Builder for Development..."

# Check Python version
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed"
    exit 1
fi

python_version=$(python3 --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
if [[ $(python3 -c "import sys; print(1 if sys.version_info >= (3, 8) else 0)") -eq 0 ]]; then
    echo "❌ Python 3.8+ required. Found: $python_version"
    exit 1
fi
echo "✅ Python version check passed"

# Create virtual environment
echo "📦 Setting up virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create development environment
if [ ! -f ".env" ]; then
    echo "⚙️ Creating development environment..."
    cat > .env << EOF
DJANGO_DEBUG=True
DJANGO_SECRET_KEY=dev-$(openssl rand -base64 32 | tr -d "=+/" | cut -c1-50)
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DB_ENGINE=sqlite
DB_NAME=db.sqlite3
DJANGO_TIME_ZONE=UTC
REDIS_URL=redis://localhost:6379/0
EOF
    echo "✅ Development environment configured"
fi

# Setup database
echo "🗄️ Setting up database..."
python manage.py makemigrations
python manage.py migrate

# Create admin user
echo "👤 Creating admin user..."
python manage.py shell -c "
from django.contrib.auth.models import User
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
    print('Admin user created: admin/admin123')
else:
    print('Admin user already exists')
"

echo ""
echo "🎉 Development setup completed!"
echo ""
echo "🔧 Next steps:"
echo "1. Start Redis: docker run -d -p 6379:6379 redis:alpine"
echo "2. Activate environment: source venv/bin/activate"
echo "3. Start server: python manage.py runserver"
echo ""
echo "🌐 Application: http://localhost:8000"
echo "🔧 Admin panel: http://localhost:8000/admin/ (admin/admin123)"
echo ""
echo "5. Access the system:"
echo "   - Admin: http://localhost:8000/admin/ (admin/admin123)"
echo "   - API: http://localhost:8000/workflow/api/"
echo "   - Monitor: http://localhost:8000/static/workflow_monitor.html"
echo ""
echo "6. Test the system:"
echo "   - Create workflows via the API"
echo "   - Execute workflows with WebSocket real-time updates"
echo "   - Check frontend: http://localhost:3000"
echo ""
echo "📚 See README.md for detailed documentation"
