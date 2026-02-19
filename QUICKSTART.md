# Quick Start Guide

## ⚠️ Python Version Notice

**Python 3.14 Compatibility Issue Detected**

You're running Python 3.14.3, which is very new and some packages (especially Pillow) don't have pre-built wheels yet.

**Recommended Solutions:**

1. **Use Python 3.11 or 3.12** (Recommended)
   - Download from [python.org](https://www.python.org/downloads/)
   - All packages work perfectly
   - Production stable

2. **Continue with Python 3.14** (Advanced)
   - See [PYTHON_314_FIX.md](PYTHON_314_FIX.md) for detailed instructions
   - May need to skip image processing dependencies
   - Theme engine color extraction will be disabled

---

## One Command Launch

```powershell
.\start.bat
```

That's it! The script handles everything automatically.

---

## What It Does

1. ✅ Checks Python 3.11+ installed
2. ✅ Creates `.venv/` virtual environment (if missing)
3. ✅ Activates `.venv` using `.bat` (avoids PowerShell policy issues)
4. ✅ Creates `.env` from `.env.example` (if missing)
5. ✅ Installs all dependencies inside `.venv`
6. ✅ Validates setup
7. ✅ Launches application at `http://localhost:5000`

---

## First Run Flow

**Step 1:** Run the launcher
```powershell
.\start.bat
```

**Step 2:** If `.env` is created, the script will:
- Open Notepad with `.env` file
- Prompt you to update `DB_PASSWORD`
- Wait for you to save and close Notepad

**Step 3:** Script continues to install dependencies and launch app

**Step 4:** Browser opens to `http://localhost:5000/setup`
- Complete the 5-step setup wizard
- Configure database connection
- Create admin account
- Set store details

**Step 5:** Restart the app
```powershell
.\start.bat
```

Now runs in normal mode → `http://localhost:5000` (admin dashboard)

---

## Troubleshooting

### Issue: "Running scripts is disabled" (PowerShell)

**Solution:** Use `start.bat` (not manual PowerShell activation)

The batch script uses `.venv\Scripts\activate.bat` which works without execution policy changes.

If you need to manually activate:
```powershell
# Use .bat instead of .ps1
.\.venv\Scripts\activate.bat
```

Or enable PowerShell scripts (run as Administrator):
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Issue: "marshmallow missing" or other dependencies

**Solution:** The script installs them automatically. If manual install needed:
```powershell
.\.venv\Scripts\activate.bat
pip install -r requirements.txt
```

### Issue: "Cannot connect to database"

**Solution:** This is expected on first run. The setup wizard handles database configuration at `http://localhost:5000/setup`

### Issue: Dependencies installing to global Python

**Solution:** Make sure you're running `start.bat` which activates `.venv` before installing dependencies.

---

## Manual Steps (Advanced)

If you prefer manual control:

```powershell
# 1. Create virtual environment
python -m venv .venv

# 2. Activate (Windows batch - no PowerShell policy issues)
.\.venv\Scripts\activate.bat

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
copy .env.example .env
notepad .env  # Update DB_PASSWORD

# 5. Validate
python validate.py --skip-db

# 6. Run application
python app.py
```

---

## File Structure After Setup

```
MakeinWood/
├── .venv/              ← Virtual environment (isolated dependencies)
├── .env                ← Your local configuration (git-ignored)
├── instance/           ← Created after setup wizard
│   └── config.json     ← Store configuration from wizard
├── start.bat           ← One-command launcher
└── ...
```

---

## Next Steps After First Launch

1. **Login** at `http://localhost:5000/login`
   - Use admin credentials from setup wizard

2. **Admin Dashboard** at `http://localhost:5000/admin`
   - Add products, categories, services
   - Configure payment gateways
   - Customize theme

3. **Storefront** at `http://localhost:5000`
   - Customer-facing shop

4. **API Documentation** → See `API_SPEC.md`

---

## Development Workflow

```powershell
# Start development
.\start.bat

# Make code changes (Flask auto-reloads)

# Stop server: Ctrl+C

# Restart
.\start.bat
```

---

## Production Deployment

See [README.md](README.md#-production-deployment) for:
- Azure deployment guide
- AWS deployment guide  
- Docker deployment
- Environment variable configuration
- Security checklist
