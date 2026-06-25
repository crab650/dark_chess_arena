@echo off
setlocal

cd /d "%~dp0"

echo Installing requirements...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Failed to install requirements.
    pause
    exit /b 1
)

echo.
echo Starting Dark Chess Arena...
echo Open http://127.0.0.1:5000/ in your browser.
echo Press Ctrl+C in this window to stop the server.
echo.

python app.py

echo.
echo Server stopped.
pause
