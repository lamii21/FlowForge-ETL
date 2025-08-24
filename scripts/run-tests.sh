#!/bin/bash

# FlowForge ETL System - Test Runner Script

echo "🧪 Running FlowForge ETL System Tests..."

# Change to backend directory
cd backend

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# Run tests with different options based on arguments
case "$1" in
    "unit")
        echo "🔬 Running unit tests only..."
        pytest -m "unit" --cov=app --cov-report=term-missing
        ;;
    "integration")
        echo "🔗 Running integration tests only..."
        pytest -m "integration" --cov=app --cov-report=term-missing
        ;;
    "fast")
        echo "⚡ Running fast tests only..."
        pytest -m "not slow" --cov=app --cov-report=term-missing
        ;;
    "coverage")
        echo "📊 Running tests with detailed coverage..."
        pytest --cov=app --cov-report=html --cov-report=term-missing --cov-fail-under=80
        echo "📈 Coverage report generated in htmlcov/index.html"
        ;;
    "watch")
        echo "👀 Running tests in watch mode..."
        pytest-watch -- --cov=app --cov-report=term-missing
        ;;
    *)
        echo "🚀 Running all tests..."
        pytest --cov=app --cov-report=term-missing
        ;;
esac

# Check test results
if [ $? -eq 0 ]; then
    echo "✅ All tests passed!"
else
    echo "❌ Some tests failed!"
    exit 1
fi

echo ""
echo "📝 Test commands:"
echo "  - Unit tests only: ./scripts/run-tests.sh unit"
echo "  - Integration tests: ./scripts/run-tests.sh integration"
echo "  - Fast tests: ./scripts/run-tests.sh fast"
echo "  - Coverage report: ./scripts/run-tests.sh coverage"
echo "  - Watch mode: ./scripts/run-tests.sh watch"
