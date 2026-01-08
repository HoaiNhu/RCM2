@echo off
echo ========================================
echo Retraining RCM System Model
echo ========================================
echo.

echo [1/3] Deleting old model files...
del /Q implicit_model.pkl 2>nul
del /Q implicit_mappings.pkl 2>nul
echo Done.
echo.

echo [2/3] Killing old server processes...
taskkill /F /IM python.exe 2>nul
timeout /t 2 /nobreak >nul
echo Done.
echo.

echo [3/3] Starting server (will auto-train)...
start.bat
