# Python 3.14 Compatibility Fix

## Issue
Python 3.14.3 is very new and some packages (especially Pillow 10.2.0) don't have pre-built wheels yet.

## Quick Fix - Option 1: Upgrade Pip First

```powershell
# Activate virtual environment
.\.venv\Scripts\activate.bat

# Upgrade pip to latest version
python -m pip install --upgrade pip

# Try installing again
pip install -r requirements.txt
```

## Option 2: Install Core Dependencies Only

If Option 1 fails, install packages in stages:

```powershell
# Activate venv
.\.venv\Scripts\activate.bat

# Stage 1: Core framework (should work)
pip install Flask==3.0.0 Werkzeug==3.0.1

# Stage 2: Database & Auth
pip install pyodbc==5.1.0 PyJWT==2.8.0 bcrypt==4.1.2

# Stage 3: Essential deps
pip install marshmallow==3.20.2 python-dotenv==1.0.1 structlog==24.1.0

# Stage 4: Optional - Skip Pillow for now (only needed for theme engine)
# The app will work without it - just disable theme color extraction feature

# Stage 5: Try Pillow with latest version
pip install Pillow --upgrade

# Stage 6: AI & Other features
pip install openai==1.12.0 requests==2.31.0 flask-limiter==3.5.0 flask-cors==4.0.0
```

## Option 3: Use Python 3.11 or 3.12 (Recommended)

Python 3.14 is very new (still in development/alpha). For production use:

```powershell
# Download Python 3.12 from https://www.python.org/downloads/
# Install it

# Remove current .venv
Remove-Item -Recurse -Force .venv

# Create new venv with Python 3.12
py -3.12 -m venv .venv

# Activate
.\.venv\Scripts\activate.bat

# Install dependencies (will work perfectly)
pip install -r requirements.txt
```

## What's Updated

I've already updated [requirements.txt](requirements.txt):
- Changed `Pillow==10.2.0` to `Pillow>=10.2.0` (allows newer versions)
- Changed `scikit-learn==1.4.0` to `scikit-learn>=1.4.0`
- Changed `numpy==1.26.3` to `numpy>=1.26.3`

This allows pip to install newer versions compatible with Python 3.14.

## Minimal Setup (Skip Image Processing)

If you just want to test the app without theme engine:

```powershell
# Activate venv
.\.venv\Scripts\activate.bat

# Install minimal requirements
pip install Flask Werkzeug pyodbc PyJWT bcrypt marshmallow python-dotenv structlog openai requests flask-limiter flask-cors

# Run app
python app.py
```

The app will work without:
- Pillow (theme engine logo color extraction)
- scikit-learn (ML features)
- numpy (array processing)
- colormath (color space conversions)

These are only needed for the advanced theme customization feature.

## After Installing

Once dependencies are installed, run:

```powershell
python validate.py --skip-db
python app.py
```

Navigate to `http://localhost:5000/setup` to complete the setup wizard.
