@echo off
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
 echo Create a Python environment using README.md first.
 pause
 exit /b 1
)
if not exist data "%PY%" -m backend.demo
echo Open http://127.0.0.1:8019 after startup
"%PY%" -m uvicorn backend.main:app --host 127.0.0.1 --port 8019
pause
