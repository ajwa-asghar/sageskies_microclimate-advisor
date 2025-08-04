#!/bin/bash

# Weather Lifestyle Assistant Startup Script

echo "🌤️  Starting Weather Lifestyle Assistant..."
echo "=========================================="

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run setup first."
    echo "   python3 -m venv venv"
    echo "   source venv/bin/activate"
    echo "   pip install -r backend/requirements.txt"
    exit 1
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found. Creating template..."
    echo "GEMINI_API_KEY=your_gemini_api_key_here" > .env
    echo "📝 Please edit .env file and add your Gemini API key"
    echo "🔗 Get your API key from: https://makersuite.google.com/app/apikey"
    echo ""
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Check if required packages are installed
echo "📦 Checking dependencies..."
python -c "import fastapi, uvicorn, google.generativeai" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ Missing dependencies. Installing..."
    pip install -r backend/requirements.txt
fi

# Start the backend server
echo "🚀 Starting backend server..."
echo "📡 API will be available at: http://localhost:8000"
echo "🌐 Frontend: Open index.html in your browser"
echo "📚 API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000 