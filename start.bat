@echo off
chcp 65001 >nul
echo 🌤️  Starting Weather Lifestyle Assistant...
echo ==========================================

REM Check if virtual environment exists
if not exist "venv" (
    echo ❌ Virtual environment not found. Please run setup first.
    echo    python -m venv venv
    echo    venv\Scripts\activate
    echo    pip install -r backend\requirements.txt
    pause
    exit /b 1
)

REM Check if .env file exists
if not exist ".env" (
    echo ⚠️  .env file not found. Creating template...
    echo GEMINI_API_KEY=your_gemini_api_key_here > .env
    echo 📝 Please edit .env file and add your Gemini API key
    echo 🔗 Get your API key from: https://makersuite.google.com/app/apikey
    echo.
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate

REM Check if required packages are installed
echo 📦 Checking dependencies...
python -c "import fastapi, uvicorn, google.generativeai" 2>nul
if errorlevel 1 (
    echo ❌ Missing dependencies. Installing...
    pip install -r backend\requirements.txt
)

REM Start the backend server
echo 🚀 Starting backend server...
echo 📡 API will be available at: http://localhost:8000
echo 🌐 Frontend: Open index.html in your browser
echo 📚 API Docs: http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop the server
echo.

cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000 