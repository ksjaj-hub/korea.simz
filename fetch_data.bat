@echo off
rem Public API data fetcher. Keys stay in %USERPROFILE%\.korea_simz_keys.json (never in the repo).
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
where py >nul 2>nul
if %errorlevel%==0 (py -3 tools\fetch_data.py %*) else (python tools\fetch_data.py %*)
pause
