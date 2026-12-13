@echo off
rem Save an API key for another site (stored in %USERPROFILE%\.korea_simz_keys.json, never in the repo).
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
where py >nul 2>nul
if %errorlevel%==0 (py -3 tools\fetch_data.py --add-key) else (python tools\fetch_data.py --add-key)
pause
