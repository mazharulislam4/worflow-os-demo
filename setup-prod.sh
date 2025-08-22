#!/bin/bash
# Production setup script for Workflow Builder

echo "🚀 Setting up Workflow Builder for Production..."

# Check Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is required but not installed"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is required but not installed"
    exit 1
fi

echo "✅ Docker and Docker Compose found"

# Create environment file for production
if [ ! -f ".env.prod" ]; then
    echo "⚙️ Creating production environment file..."
    cat > .env.prod << EOF
# Production Environment Configuration
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=$(openssl rand -base64 32 | tr -d "=+/" | cut -c1-50)
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com

# Database
DB_NAME=wfbuilder
DB_USER=postgres
DB_PASSWORD=$(openssl rand -base64 32 | tr -d "=+/" | cut -c1-16)

# Redis
REDIS_URL=redis://redis:6379/0

# Docker
COMPOSE_PROJECT_NAME=workflow_builder
EOF
    echo "✅ Production environment created (.env.prod)"
else
    echo "✅ Production environment already exists"
fi

# Build and start services
echo "🏗️ Building Docker images..."
docker-compose -f docker-compose.prod.yml build

echo "🚀 Starting services..."
docker-compose -f docker-compose.prod.yml up -d

echo "⏳ Waiting for services to be ready..."
sleep 30

# Check if services are running
if docker-compose -f docker-compose.prod.yml ps | grep -q "Up"; then
    echo "✅ Services are running successfully!"
    echo ""
    echo "🌐 Application available at: http://localhost:8000"
    echo "🔧 Admin panel: http://localhost:8000/admin/"
    echo "📊 API docs: http://localhost:8000/workflow/api/"
    echo ""
    echo "🔐 Default admin credentials:"
    echo "   Username: admin"
    echo "   Password: admin123"
    echo ""
    echo "📋 Useful commands:"
    echo "   View logs: docker-compose -f docker-compose.prod.yml logs -f"
    echo "   Stop: docker-compose -f docker-compose.prod.yml down"
    echo "   Restart: docker-compose -f docker-compose.prod.yml restart"
else
    echo "❌ Some services failed to start. Check logs:"
    docker-compose -f docker-compose.prod.yml logs
fi
