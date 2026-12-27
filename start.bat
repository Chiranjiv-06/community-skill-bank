@echo off
setlocal EnableExtensions EnableDelayedExpansion

set "ROOT=%~dp0"

echo ==================================================
echo   Community Skill Bank - Development Launcher
echo ==================================================
echo.

:: Check environment configuration
if not exist "%ROOT%.env" if not exist "%ROOT%backend\.env" (
    echo [WARNING] No .env file found in project root or backend folder.
    echo           Make sure DATABASE_URL and SECRET_KEY are configured.
    echo.
)

:: Locate Python interpreter with FastAPI & Uvicorn
set "PYTHON_EXE="

if exist "%ROOT%venv\Scripts\python.exe" (
    "%ROOT%venv\Scripts\python.exe" -c "import uvicorn, fastapi" >nul 2>&1
    if !errorlevel! equ 0 set "PYTHON_EXE=%ROOT%venv\Scripts\python.exe"
)

if not defined PYTHON_EXE if exist "%ROOT%backend\venv\Scripts\python.exe" (
    "%ROOT%backend\venv\Scripts\python.exe" -c "import uvicorn, fastapi" >nul 2>&1
    if !errorlevel! equ 0 set "PYTHON_EXE=%ROOT%backend\venv\Scripts\python.exe"
)

if not defined PYTHON_EXE (
    where python >nul 2>&1
    if !errorlevel! equ 0 (
        python -c "import uvicorn, fastapi" >nul 2>&1
        if !errorlevel! equ 0 set "PYTHON_EXE=python"
    )
)

if not defined PYTHON_EXE (
    echo [ERROR] Could not find a Python environment with uvicorn and fastapi installed.
    echo         Activate your virtual environment or run:
    echo         pip install -r "%ROOT%backend\requirements.txt"
    echo.
    pause
    exit /b 1
)

:: Verify Node.js / npm availability
where npm >nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm was not found in PATH. Please install Node.js and try again.
    echo.
    pause
    exit /b 1
)

:: Install frontend packages if node_modules is missing
if not exist "%ROOT%frontend\node_modules" (
    echo [INFO] Installing frontend dependencies...
    pushd "%ROOT%frontend"
    call npm install
    if errorlevel 1 (
        popd
        echo [ERROR] Frontend dependency installation failed.
        pause
        exit /b 1
    )
    popd
)

echo [INFO] Using Python: %PYTHON_EXE%
echo [INFO] Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "Community Skill Bank - Backend" /D "%ROOT%backend" cmd /k ""%PYTHON_EXE%" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"

echo [INFO] Starting Vite Frontend on http://localhost:5173 ...
start "Community Skill Bank - Frontend" /D "%ROOT%frontend" cmd /k npm run dev

echo.
echo ==================================================
echo   Servers are launching in separate windows:
echo     Frontend : http://localhost:5173
echo     Backend  : http://127.0.0.1:8000
echo     API Docs : http://127.0.0.1:8000/docs
echo ==================================================
echo.

timeout /t 3 /nobreak >nul
start "" "http://localhost:5173"

endlocal
