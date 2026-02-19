# pyodbc Installation Guide for Windows + Python 3.14

## Problem
`pyodbc` requires Microsoft Visual C++ 14.0+ to build from source on Python 3.14 (no pre-built wheels available yet).

## Quick Solutions

### Option 1: Install Visual C++ Build Tools (Recommended for Development)

1. **Download Build Tools:**
   - Visit: https://visualstudio.microsoft.com/visual-cpp-build-tools/
   - Download "Build Tools for Visual Studio 2022"

2. **Install with Desktop Development workload:**
   - Run the installer
   - Select "Desktop development with C++"
   - Install (requires ~7GB disk space)

3. **Install pyodbc:**
   ```powershell
   .\.venv\Scripts\activate.bat
   pip install pyodbc
   ```

### Option 2: Download Pre-built Wheel (Fastest)

1. **Download pyodbc wheel for Python 3.14:**
   - Visit: https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyodbc
   - Download: `pyodbc‑5.1.0‑cp314‑cp314‑win_amd64.whl`

2. **Install the wheel:**
   ```powershell
   .\.venv\Scripts\activate.bat
   pip install path\to\downloaded\pyodbc‑5.1.0‑cp314‑cp314‑win_amd64.whl
   ```

### Option 3: Use Python 3.12 (Easiest - All Pre-built Wheels Available)

```powershell
# Remove current .venv
Remove-Item -Recurse -Force .venv

# Install Python 3.12 from https://www.python.org/downloads/

# Create new venv with Python 3.12
py -3.12 -m venv .venv

# Run start.bat - will work perfectly
.\start.bat
```

## Current Workaround

The start script now installs dependencies in 3 stages:

1. **Try full requirements.txt** (includes pyodbc + image processing)
2. **Fall back to requirements-minimal.txt** (includes pyodbc, skips Pillow)
3. **Fall back to requirements-no-db.txt** (skips pyodbc entirely)

If you reach stage 3, the app will start but **database features won't work** until you install pyodbc using one of the options above.

## After Installing pyodbc

Once pyodbc is installed:

```powershell
# Verify installation
.\.venv\Scripts\activate.bat
python -c "import pyodbc; print('pyodbc installed successfully')"

# Run the app
python app.py
```

The setup wizard at `http://localhost:5000/setup` will then be able to configure the database connection.

## Recommended for Production

Use **Python 3.11 or 3.12** where all packages have pre-built wheels. Python 3.14 is very new (released Feb 2026) and many packages haven't caught up yet.
