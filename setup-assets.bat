@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel%==0 (
  py -3 setup_assets.py
) else (
  python setup_assets.py
)
if errorlevel 1 (
  echo.
  echo Asset setup was incomplete. Read the messages above and README.md.
  pause
  exit /b 1
)
start "" "%~dp0index.html"
