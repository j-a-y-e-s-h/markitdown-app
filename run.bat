@echo off
title MarkItDown UI Launcher
echo ===================================================
echo             MarkItDown UI App Launcher             
echo ===================================================
echo.

echo [1/3] Checking and installing Python backend dependencies...
python -m pip install -r backend\requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Python dependencies installation failed. Please check python ^& pip.
    pause
    exit /b %errorlevel%
)

echo [2/3] Checking and installing Node frontend dependencies...
cd frontend
call npm install
cd ..
if %errorlevel% neq 0 (
    echo [ERROR] Node dependencies installation failed. Please check Node ^& NPM.
    pause
    exit /b %errorlevel%
)

echo [3/3] Launching servers...
echo.
echo Starting MarkItDown FastAPI backend on port 8000 (0.0.0.0)...
start "MarkItDown Backend API" cmd /c "python backend\app\app.py"

echo Starting Vite React frontend dev server on port 5173 (0.0.0.0)...
start "MarkItDown Frontend" cmd /c "cd frontend && npm run dev"

echo Waiting for servers to initialize...
timeout /t 4 /nobreak > nul

echo Opening browser at http://localhost:5173 ...
start http://localhost:5173

echo.
echo ===================================================
echo   MarkItDown UI is running and hosted on the network!
echo   To access from other devices on the same LAN:
echo   Open: http://<your-computer-ip>:5173
echo   (Run 'ipconfig' in command prompt to find your IP)
echo.
echo   Close the popped terminal windows to stop servers.
echo ===================================================
echo.
pause
