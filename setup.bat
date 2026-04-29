@echo off
echo ============================================
echo   HalluciCheck - Setup (Free Groq Version)
echo ============================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Download from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    pause & exit /b 1
)

echo [1/3] Python found:
python --version
echo.

echo [2/3] Upgrading pip...
python -m pip install --upgrade pip
echo.

echo [3/3] Installing dependencies...
python -m pip install streamlit requests pymupdf
echo.

echo ============================================
echo   Done! Double-click run_app.bat to start.
echo ============================================
pause
