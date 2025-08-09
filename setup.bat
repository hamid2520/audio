@echo off
REM Real-Time AI Voice Chat Setup Script for Windows
setlocal enabledelayedexpansion

echo 🎙️ Setting up Real-Time AI Voice Chat...

REM Check Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set python_version=%%i
echo Python version: %python_version%

REM Create virtual environment
if not exist "venv" (
    echo 📦 Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo ⬆️ Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies
echo 📥 Installing dependencies...
pip install -r requirements.txt

REM Create .env file if it doesn't exist
if not exist ".env" (
    echo 📝 Creating .env file...
    copy env.example .env
    echo ⚠️ Please edit .env and add your Google API key!
) else (
    echo ✅ .env file already exists
)

REM Create logs directory
if not exist "logs" mkdir logs

echo ✅ Setup complete!
echo.
echo Next steps:
echo 1. Edit .env and add your Google Gemini API key
echo 2. Run: venv\Scripts\activate.bat
echo 3. Run: python run.py
echo 4. Open http://localhost:8000 in your browser
echo.
echo Or use Docker:
echo 1. Edit .env and add your Google Gemini API key
echo 2. Run: docker-compose up --build

pause
