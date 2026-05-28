@echo off
cd /d "%~dp0"
if exist "dist_fixed\LocalAIWorkstation_FIXED.exe" (
    start "" "dist_fixed\LocalAIWorkstation_FIXED.exe"
    exit /b
)
if exist "dist\LocalAIWorkstation.exe" (
    start "" "dist\LocalAIWorkstation.exe"
    exit /b
)
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw -B desktop_workstation.py
) else (
    python -B desktop_workstation.py
    pause
)
