#!/bin/bash
set -e

echo "🚀 Starting Development Environment..."

# Start backend
echo "Starting backend server..."
python -m uvicorn src.main:app --reload --port 8000 &
BACKEND_PID=$!

# Start frontend (if exists)
if [ -d "frontend" ]; then
    echo "Starting frontend development server..."
    cd frontend
    npm start &
    FRONTEND_PID=$!
    cd ..
fi

echo "✅ Development servers started"
echo "Backend: http://localhost:8000"
echo "Frontend: http://localhost:3000"
echo "API Docs: http://localhost:8000/api/docs"

# Wait for interrupt
wait $BACKEND_PID $FRONTEND_PID
