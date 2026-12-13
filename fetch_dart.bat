@echo off
rem Fetch only OpenDART (company accounts). Keys stay outside the repo.
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
where py >nul 2>nul
if %errorlevel%==0 (py -3 tools\fetch_data.py dart) else (python tools\fetch_data.py dart)
pause
