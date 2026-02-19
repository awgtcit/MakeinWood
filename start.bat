@echo off
setlocal enabledelayedexpansion

REM Note: This batch script uses .bat activation (not .ps1) to avoid PowerShell execution policy issues

echo ============================================================
echo          MakeinWood - Automated Setup and Launch
echo ============================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.11+ from https://www.python.org/
    pause
    exit /b 1
)

echo [1/5] Checking Python installation...
for /f "tokens=2" %%i in ('python --version') do set PYTHON_VERSION=%%i
echo       Found Python %PYTHON_VERSION%

REM Check if .venv exists
echo.
echo [2/5] Checking virtual environment...
if exist ".venv\" (
    echo       Virtual environment found
) else (
    echo       Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
    echo       Virtual environment created successfully
)

REM Activate .venv
echo.
echo [3/5] Activating virtual environment...
call .venv\Scripts\activate.bat
if errorlevel 1 (
    echo [ERROR] Failed to activate virtual environment
    pause
    exit /b 1
)
echo       Virtual environment activated

REM Create minimal .env with only Flask secret (DB config will be in setup wizard)
echo.
echo [4/5] Preparing environment configuration...
if not exist ".env" (
    echo       Creating minimal .env file...
    (
        echo # MakeinWood Environment Configuration
        echo # Database and store settings will be configured via setup wizard
        echo.
        echo FLASK_ENV=development
        echo ENVIRONMENT=development
        echo SECRET_KEY=temp-secret-key-will-be-regenerated-by-setup-wizard
        echo JWT_SECRET_KEY=temp-jwt-key-will-be-regenerated-by-setup-wizard
        echo.
        echo # Optional: Set these if you want to enable AI/Payment features immediately
        echo # OPENAI_API_KEY=your-key-here
        echo # STRIPE_SECRET_KEY=your-key-here
        echo # RAZORPAY_KEY_ID=your-key-here
    ) > .env
    echo       .env created (database config will be set in setup wizard)
) else (
    echo       .env file already exists
)

REM Install/update dependencies
echo.
echo [5/5] Installing dependencies...

REM Check if Flask is already installed
python -c "import flask" 2>nul
if errorlevel 1 (
    echo       Installing from requirements.txt...
    pip install --upgrade pip >nul 2>&1
    pip install -r requirements.txt >nul 2>&1
    if errorlevel 1 (
        echo       Full install failed, trying minimal requirements...
        pip install -r requirements-minimal.txt >nul 2>&1
        if errorlevel 1 (
            echo       Minimal install failed (pyodbc needs Visual C++^)
            echo       Installing without database driver...
            pip install -r requirements-no-db.txt
            if errorlevel 1 (
                echo [ERROR] Failed to install even basic dependencies
                pause
                exit /b 1
            )
            echo.
            echo       WARNING: pyodbc skipped (requires Visual C++ Build Tools^)
            echo       App will start but database features disabled
            echo       See PYODBC_FIX.md for installation instructions
            echo.
        ) else (
            echo       Minimal dependencies installed (theme engine disabled^)
        )
    ) else (
        echo       All dependencies installed successfully
    )
) else (
    echo       Dependencies already installed (skipping update check^)
)

REM Start the application directly (no validation pause)
echo.
echo ============================================================
echo              Starting MakeinWood Application
echo ============================================================
echo.
echo Application starting at: http://localhost:5000
echo.
if not exist "instance\config.json" (
    echo ** FIRST RUN DETECTED **
    echo.
    echo You will be redirected to the Setup Wizard to configure:
    echo   - Database connection
    echo   - Admin account
    echo   - Store settings
    echo.
    echo The wizard will open automatically in your browser.
)
echo.
echo Press Ctrl+C to stop the server
echo.
echo ------------------------------------------------------------
echo.

python wsgi.py

REM Keep window open if there's an error
if errorlevel 1 (
    echo.
    echo [ERROR] Application failed to start
    echo Check the error messages above
    pause
)
