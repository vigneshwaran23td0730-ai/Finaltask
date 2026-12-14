@echo off
setlocal
cd /d "%~dp0"
echo === Looking for Python 3.10 or newer ===
set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1 && set "PY=python"
if not defined PY if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set PY="%LocalAppData%\Programs\Python\Python312\python.exe"
if not defined PY (
    echo Python not found. Installing Python 3.12 for the current user with winget...
    winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
    if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set PY="%LocalAppData%\Programs\Python\Python312\python.exe"
)
if not defined PY (
    echo Could not set up Python automatically. Install it from https://www.python.org/downloads/ and run setup.bat again.
    exit /b 1
)
echo === Creating virtual environment ===
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv || exit /b 1
echo === Installing packages ===
".venv\Scripts\python.exe" -m pip install -r requirements.txt || exit /b 1
echo === Running tests ===
".venv\Scripts\python.exe" -m pytest -v || exit /b 1
echo.
echo Setup complete. Start the app with:  .\run.bat
