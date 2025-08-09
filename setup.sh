#!/bin/bash

# Real-Time AI Voice Chat Setup Script
set -e

echo "🎙️ Setting up Real-Time AI Voice Chat..."

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
echo "Python version: $python_version"

if [[ "$python_version" < "3.11" ]]; then
    echo "❌ Python 3.11 or higher is required"
    exit 1
fi

if [[ "$python_version" == "3.13" ]]; then
    echo "⚠️  Warning: Python 3.13 may have compatibility issues with some dependencies"
    echo "Python 3.11 or 3.12 is recommended"
fi

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file..."
    cp env.example .env
    echo "⚠️  Please edit .env and add your Google API key!"
else
    echo "✅ .env file already exists"
fi

# Create logs directory
mkdir -p logs

echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env and add your Google Gemini API key"
echo "2. Run: source venv/bin/activate"
echo "3. Run: python run.py"
echo "4. Open http://localhost:8000 in your browser"
echo ""
echo "Or use Docker:"
echo "1. Edit .env and add your Google Gemini API key"
echo "2. Run: docker-compose up --build"
