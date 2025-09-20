#!/bin/bash
set -e

echo "🧪 Running AI Startup Evaluator Tests..."

# Activate virtual environment
source venv/bin/activate

# Run tests with coverage
pytest tests/ -v --cov=src --cov-report=html --cov-report=term

echo "✅ Tests completed. Coverage report available in htmlcov/"
