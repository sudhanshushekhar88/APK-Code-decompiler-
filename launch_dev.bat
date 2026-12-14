@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
powershell -NoProfile -ExecutionPolicy Bypass -File setup_windows.ps1
if errorlevel 1 exit /b 1
set PYTHONPATH=src
.venv\Scripts\python.exe src\main.py
endlocal
