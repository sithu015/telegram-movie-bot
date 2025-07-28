#!/bin/bash
# fix-and-start.sh - Script to fix issues and start all services for the Telegram Movie Bot

echo "=== Telegram Movie Bot - Fix and Start Script ==="

# Kill any existing processes
echo "Killing existing processes..."
pkill -f "python.*web.app" 2>/dev/null
pkill -f "python.*bot.bot" 2>/dev/null
pkill -f aria2c 2>/dev/null

# Wait a moment for processes to terminate
sleep 2

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Recreate database
echo "Recreating database..."
rm -f movies.db
python init_db.py

# Start services in order
echo "Starting services..."

# Start aria2c
echo "1. Starting aria2c..."
aria2c --enable-rpc --rpc-listen-all=true --rpc-allow-origin-all --rpc-secret=secret > aria2c.log 2>&1 &
ARIA2C_PID=$!
sleep 2

# Start web application
echo "2. Starting web application..."
python -m web.app > web.log 2>&1 &
WEB_PID=$!
sleep 3

# Show status
echo "Services started:"
echo "  - aria2c PID: $ARIA2C_PID"
echo "  - web app PID: $WEB_PID"

echo ""
echo "=== Services Status ==="
if pgrep -f aria2c > /dev/null; then
    echo "✅ aria2c is running"
else
    echo "❌ aria2c is not running"
fi

if pgrep -f "python.*web.app" > /dev/null; then
    echo "✅ Web application is running"
else
    echo "❌ Web application is not running"
fi

echo ""
echo "=== Access Information ==="
echo "Web Admin Panel: http://localhost:8080"
echo "Default Login: admin / admin"
echo ""
echo "Press Ctrl+C to stop all services"

# Cleanup on exit
trap "echo 'Stopping services...'; kill $ARIA2C_PID $WEB_PID 2>/dev/null; exit" INT TERM

# Keep script running
while true; do
    sleep 60
done