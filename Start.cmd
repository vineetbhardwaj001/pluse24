@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.12 or 3.13 and add it to PATH.
  pause
  exit /b 1
)
if not exist ".runtime\Scripts\python.exe" python -m venv .runtime
if errorlevel 1 goto failed
".runtime\Scripts\python.exe" -c "import fastapi,uvicorn,pypdf,httpx,dotenv" >nul 2>&1
if errorlevel 1 ".runtime\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
if not exist ".env" copy /Y ".env.example" ".env" >nul
echo Open http://127.0.0.1:8080 in your browser. Keep this window open.
".runtime\Scripts\python.exe" -m uvicorn server.main:app --host 127.0.0.1 --port 8080
if errorlevel 1 goto failed
exit /b 0
:failed
echo Startup failed. Check Python, your internet connection and port 8080.
pause
exit /b 1
