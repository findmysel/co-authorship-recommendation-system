@echo off
REM ==========================================
REM GNN System Launcher (Final Version)
REM ==========================================

REM 1. Set Root Path
set "PROJECT_ROOT=%~dp0"
cd /d "%PROJECT_ROOT%"

echo [INFO] Script initialized.
echo [INFO] Root: %CD%

REM 2. Define Paths
set "PYTHON_EXE=%PROJECT_ROOT%.venv\Scripts\python.exe"
set "BACKEND_DIR=%PROJECT_ROOT%backend"
set "FRONTEND_DIR=%PROJECT_ROOT%frontend"

REM 3. Check Environment
if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python environment [.venv] not found.
    pause
    exit /b
)

REM 4. Sync Dependencies (Fixes registration 500 automatically)
echo [STEP 0] Syncing environment libraries...
"%PYTHON_EXE%" -m pip install -q -r backend\requirements.txt

REM 5. Start Backend
echo [STEP 1] Starting Backend Server...
pushd "%BACKEND_DIR%"
start "GNN_Backend" cmd /k "..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
popd

timeout /t 5

REM 6. Start Frontend
echo [STEP 2] Starting Frontend Server...
pushd "%FRONTEND_DIR%"
if exist "dist\" (
    echo [INFO] Dist folder found. Serving production build...
    start "" cmd /k "..\.venv\Scripts\python.exe -m http.server 5173 --directory dist"
) else (
    echo [WARNING] Dist not found. Starting dev mode...
    start "" cmd /c npm run dev -- --host
)
popd

echo.
echo ==========================================
echo [SUCCESS] System is starting up!
echo Backend: http://localhost:8000/docs
echo Frontend: http://localhost:5173
echo ==========================================
echo.
pause
