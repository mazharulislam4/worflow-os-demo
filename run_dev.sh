#!/bin/bash

# Development runner script for Workflow Builder
# This script starts all required services for development

set -e

echo "🚀 Starting Workflow Builder Development Environment"
echo "=================================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to check if a service is running
check_service() {
    local service=$1
    local port=$2
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null; then
        echo -e "${GREEN}✅ $service is running on port $port${NC}"
        return 0
    else
        echo -e "${RED}❌ $service is not running on port $port${NC}"
        return 1
    fi
}

# Function to start a service in the background
start_service() {
    local name=$1
    local command=$2
    local logfile=$3
    
    echo -e "${BLUE}🔄 Starting $name...${NC}"
    $command > $logfile 2>&1 &
    local pid=$!
    echo $pid > "${name}.pid"
    echo -e "${GREEN}✅ $name started (PID: $pid)${NC}"
}

# Cleanup function
cleanup() {
    echo -e "\n${YELLOW}🛑 Shutting down services...${NC}"
    
    # Kill background processes
    for pidfile in *.pid; do
        if [ -f "$pidfile" ]; then
            local pid=$(cat "$pidfile")
            local name=$(basename "$pidfile" .pid)
            echo -e "${YELLOW}Stopping $name (PID: $pid)...${NC}"
            kill $pid 2>/dev/null || true
            rm "$pidfile"
        fi
    done
    
    echo -e "${GREEN}👋 All services stopped!${NC}"
    exit 0
}

# Set trap for cleanup
trap cleanup SIGINT SIGTERM

# Activate virtual environment
echo -e "${BLUE}🐍 Activating virtual environment...${NC}"
source venv/bin/activate

# Check if Redis is running
echo -e "\n${BLUE}🔍 Checking Redis...${NC}"
if ! check_service "Redis" 6379; then
    echo -e "${YELLOW}⚠️  Starting Redis...${NC}"
    brew services start redis
    sleep 2
    check_service "Redis" 6379
fi

# Create logs directory
mkdir -p logs

# Start Celery worker
echo -e "\n${BLUE}🔄 Starting Celery worker...${NC}"
celery -A core worker --loglevel=info > logs/celery_worker.log 2>&1 &
CELERY_PID=$!
echo $CELERY_PID > celery.pid
echo -e "${GREEN}✅ Celery worker started (PID: $CELERY_PID)${NC}"

# Start Celery beat (scheduler)
echo -e "\n${BLUE}🔄 Starting Celery beat...${NC}"
celery -A core beat --loglevel=info > logs/celery_beat.log 2>&1 &
BEAT_PID=$!
echo $BEAT_PID > beat.pid
echo -e "${GREEN}✅ Celery beat started (PID: $BEAT_PID)${NC}"

# Start Django development server
echo -e "\n${BLUE}🔄 Starting Django development server...${NC}"
python manage.py runserver > logs/django.log 2>&1 &
DJANGO_PID=$!
echo $DJANGO_PID > django.pid
echo -e "${GREEN}✅ Django server started (PID: $DJANGO_PID)${NC}"

# Wait for services to start
sleep 3

# Check all services
echo -e "\n${BLUE}🔍 Service Status Check:${NC}"
echo "========================"
check_service "Redis" 6379
check_service "Django" 8000

echo -e "\n${GREEN}🎉 All services are running!${NC}"
echo "=========================="
echo -e "${BLUE}📊 Service URLs:${NC}"
echo "• Django Admin:    http://127.0.0.1:8000/admin/"
echo "• Swagger API:     http://127.0.0.1:8000/swagger/"
echo "• ReDoc API:       http://127.0.0.1:8000/redoc/"
echo "• Workflow API:    http://127.0.0.1:8000/workflow/api/"
echo "• SM API:          http://127.0.0.1:8000/api/sm/"
echo ""
echo -e "${BLUE}📝 Logs:${NC}"
echo "• Django:          tail -f logs/django.log"
echo "• Celery Worker:   tail -f logs/celery_worker.log"
echo "• Celery Beat:     tail -f logs/celery_beat.log"
echo ""
echo -e "${YELLOW}⚡ Press Ctrl+C to stop all services${NC}"

# Keep the script running and wait for interruption
while true; do
    sleep 1
done
