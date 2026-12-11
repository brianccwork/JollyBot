@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv
    if errorlevel 1 goto fail
)
if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo Created .env. Set DISCORD_TOKEN and GUILD_ID, then run again.
    pause
    exit /b 0
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Read the setup error above. Enable Message Content Intent in the Developer Portal.
pause
exit /b 1
