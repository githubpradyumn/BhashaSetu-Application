@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"

set "BHASHASETU_MODE=offline"

if not "%~2"=="" goto usage
if "%~1"=="" goto validate
if /I "%~1"=="offline" goto validate

if /I "%~1"=="full" (
    set "BHASHASETU_MODE=full"
    goto validate
)

goto usage

:validate

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found.
    echo Run setup.bat first.
    exit /b 1
)

set "PYTHON=.venv\Scripts\python.exe"

"%PYTHON%" -c "import fastapi, uvicorn, pypdf, rank_bm25, dotenv, pymupdf, pytesseract" >nul 2>nul

if errorlevel 1 (
    echo ERROR: Backend dependencies are missing.
    echo Run setup.bat first.
    exit /b 1
)

if /I not "%BHASHASETU_MODE%"=="full" goto launch

"%PYTHON%" -c "import sentence_transformers, chromadb; import google.genai" >nul 2>nul

if errorlevel 1 (
    echo ERROR: Full-mode dependencies are missing.
    echo Run setup.bat full first.
    exit /b 1
)

:launch

if not defined PORT set "PORT=8000"

echo.
echo ========================================
echo BhashaSetu
echo Mode: %BHASHASETU_MODE%
echo ========================================
echo.
echo Application: http://127.0.0.1:%PORT%
echo Backup UI:   http://127.0.0.1:%PORT%/demo
echo.
echo Press Ctrl+C to stop.
echo.

"%PYTHON%" backend\src\api.py

exit /b %ERRORLEVEL%

:usage

echo Usage: start.bat [offline^|full]
exit /b 1
