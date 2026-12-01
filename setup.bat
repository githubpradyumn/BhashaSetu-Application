@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"

set "MODE=offline"

if not "%~2"=="" goto usage
if "%~1"=="" goto check_environment
if /I "%~1"=="offline" goto check_environment

if /I "%~1"=="full" (
    set "MODE=full"
    goto check_environment
)

goto usage

:check_environment

echo.
echo ========================================
echo BhashaSetu Installation
echo Mode: %MODE%
echo ========================================
echo.

if exist ".venv\Scripts\python.exe" goto validate_environment

where py >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python launcher not found.
    echo Install Python 3.13 from https://www.python.org/
    exit /b 1
)

py -3.13 -c "import sys; print(sys.version)"
if errorlevel 1 (
    echo ERROR: Python 3.13 is required.
    echo Install Python 3.13 and run setup.bat again.
    exit /b 1
)

echo Creating virtual environment...

py -3.13 -m venv .venv
if errorlevel 1 goto failed

:validate_environment

set "PYTHON=.venv\Scripts\python.exe"

"%PYTHON%" -c "import sys; print('Python:', sys.version); sys.exit(0 if sys.version_info[:2] == (3, 13) else 1)"

if errorlevel 1 (
    echo ERROR: Existing virtual environment is not Python 3.13.
    echo Back up or rename the existing .venv directory.
    echo Then run setup.bat again.
    exit /b 1
)

echo Upgrading pip...

"%PYTHON%" -m pip install --upgrade pip
if errorlevel 1 goto failed

set "REQ=backend\requirements-lite.txt"

if /I "%MODE%"=="full" set "REQ=backend\requirements.txt"

echo Installing dependencies from %REQ%...

"%PYTHON%" -m pip install -r "%REQ%"
if errorlevel 1 goto failed

echo Checking dependency consistency...

"%PYTHON%" -m pip check
if errorlevel 1 goto failed

if exist "backend\.env" goto frontend

echo Creating local environment configuration...

copy "backend\.env.example" "backend\.env" >nul
if errorlevel 1 goto failed

:frontend

if exist "frontend\dist\index.html" (
    echo Prebuilt frontend found.
    goto ready
)

where npm >nul 2>nul
if errorlevel 1 (
    echo ERROR: Node.js and npm are required to build the frontend.
    echo Install Node.js LTS or use the prebuilt release package.
    exit /b 1
)

echo Installing frontend dependencies...

call npm --prefix frontend ci
if errorlevel 1 goto failed

echo Building frontend...

call npm --prefix frontend run build
if errorlevel 1 goto failed

if not exist "frontend\dist\index.html" goto failed

:ready

echo.
echo ========================================
echo Installation completed successfully.
echo ========================================
echo.

echo Offline mode: start.bat
echo Full mode:    start.bat full
echo.
echo Full mode requires setup.bat full and a Gemini API key.
echo Configure GEMINI_API_KEY in backend\.env.
echo Tesseract with eng and hin is required for scanned PDF OCR.

exit /b 0

:usage

echo Usage: setup.bat [offline^|full]
exit /b 1

:failed

echo.
echo ERROR: Installation failed.
echo Review the error messages above.
exit /b 1
