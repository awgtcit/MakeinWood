#!/bin/bash

BLUE='\033[94m'
GREEN='\033[92m'
YELLOW='\033[93m'
RED='\033[91m'
RESET='\033[0m'

echo -e "${BLUE}============================================================${RESET}"
echo -e "${BLUE}          MakeinWood - Automated Setup and Launch          ${RESET}"
echo -e "${BLUE}============================================================${RESET}"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}[ERROR] Python 3 is not installed${RESET}"
    echo "Please install Python 3.11+ from https://www.python.org/"
    exit 1
fi

echo "[1/5] Checking Python installation..."
PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo "      Found Python $PYTHON_VERSION"

# Check if .venv exists
echo ""
echo "[2/5] Checking virtual environment..."
if [ -d ".venv" ]; then
    echo "      Virtual environment found"
else
    echo "      Creating virtual environment..."
    python3 -m venv .venv
    if [ $? -ne 0 ]; then
        echo -e "${RED}[ERROR] Failed to create virtual environment${RESET}"
        exit 1
    fi
    echo "      Virtual environment created successfully"
fi

# Activate .venv
echo ""
echo "[3/5] Activating virtual environment..."
source .venv/bin/activate
if [ $? -ne 0 ]; then
    echo -e "${RED}[ERROR] Failed to activate virtual environment${RESET}"
    exit 1
fi
echo "      Virtual environment activated"

# Create minimal .env with only Flask secret
echo ""
echo "[4/5] Preparing environment configuration..."
if [ ! -f ".env" ]; then
    echo "      Creating minimal .env file..."
    cat > .env << 'EOF'
# MakeinWood Environment Configuration
# Database and store settings will be configured via setup wizard

FLASK_ENV=development
ENVIRONMENT=development
SECRET_KEY=temp-secret-key-will-be-regenerated-by-setup-wizard
JWT_SECRET_KEY=temp-jwt-key-will-be-regenerated-by-setup-wizard

# Optional: Set these if you want to enable AI/Payment features immediately
# OPENAI_API_KEY=your-key-here
# STRIPE_SECRET_KEY=your-key-here
# RAZORPAY_KEY_ID=your-key-here
EOF
    echo "      .env created (database config will be set in setup wizard)"
else
    echo "      .env file already exists"
fi

# Install/update dependencies
echo ""
echo "[5/5] Installing dependencies..."

# Check if Flask is already installed
python3 -c "import flask" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "      Installing from requirements.txt..."
    pip install --upgrade pip > /dev/null 2>&1
    pip install -r requirements.txt > /dev/null 2>&1
    if [ $? -ne 0 ]; then
        echo "      Full install failed, trying minimal requirements..."
        pip install -r requirements-minimal.txt > /dev/null 2>&1
        if [ $? -ne 0 ]; then
            echo "      Minimal install failed (pyodbc needs compiler)"
            echo "      Installing without database driver..."
            pip install -r requirements-no-db.txt
            if [ $? -ne 0 ]; then
                echo -e "${RED}[ERROR] Failed to install even basic dependencies${RESET}"
                exit 1
            fi
            echo ""
            echo "      WARNING: pyodbc skipped (requires build tools)"
            echo "      App will start but database features disabled"
            echo "      See PYODBC_FIX.md for installation instructions"
            echo ""
        else
            echo "      Minimal dependencies installed (theme engine disabled)"
        fi
    else
        echo "      All dependencies installed successfully"
    fi
else
    echo "      Dependencies already installed (skipping update check)"
fi

# Start the application directly
echo ""
echo -e "${BLUE}============================================================${RESET}"
echo -e "${BLUE}              Starting MakeinWood Application              ${RESET}"
echo -e "${BLUE}============================================================${RESET}"
echo ""
echo "Application starting at: http://localhost:5000"
echo ""
if [ ! -f "instance/config.json" ]; then
    echo "** FIRST RUN DETECTED **"
    echo ""
    echo "You will be redirected to the Setup Wizard to configure:"
    echo "  - Database connection"
    echo "  - Admin account"
    echo "  - Store settings"
    echo ""
    echo "The wizard will open automatically in your browser."
fi
echo ""
echo "Press Ctrl+C to stop the server"
echo ""
echo "------------------------------------------------------------"
echo ""

python3 wsgi.py

# Check exit code
if [ $? -ne 0 ]; then
    echo ""
    echo -e "${RED}[ERROR] Application failed to start${RESET}"
    echo "Check the error messages above"
fi
