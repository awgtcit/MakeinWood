"""
MakeinWood — Startup Validation Script
Checks prerequisites and configuration before starting the application.
"""
import os
import sys
from pathlib import Path

# Color codes for terminal output
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"
BLUE = "\033[94m"

def check_mark(status):
    return f"{GREEN}✓{RESET}" if status else f"{RED}✗{RESET}"

def print_header(text):
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}{text:^60}{RESET}")
    print(f"{BLUE}{'='*60}{RESET}\n")

def check_python_version():
    """Check if Python version is 3.11+"""
    version = sys.version_info
    is_valid = version.major == 3 and version.minor >= 11
    status = check_mark(is_valid)
    print(f"{status} Python version: {version.major}.{version.minor}.{version.micro}")
    if not is_valid:
        print(f"  {YELLOW}⚠ Python 3.11+ recommended (you have {version.major}.{version.minor}){RESET}")
    return is_valid

def check_env_file():
    """Check if .env file exists"""
    env_path = Path(".env")
    exists = env_path.is_file()
    status = check_mark(exists)
    print(f"{status} .env file: {'Found' if exists else 'Missing'}")
    if not exists:
        print(f"  {YELLOW}⚠ Copy .env.example to .env and configure your settings{RESET}")
    return exists

def check_dependencies():
    """Check if critical dependencies are installed"""
    required = [
        ("flask", "Flask"),
        ("pyodbc", "pyodbc"),
        ("jwt", "PyJWT"),
        ("marshmallow", "marshmallow"),
        ("dotenv", "python-dotenv"),
    ]
    
    all_installed = True
    for module, package in required:
        try:
            __import__(module)
            status = check_mark(True)
            print(f"{status} {package}: Installed")
        except ImportError:
            status = check_mark(False)
            print(f"{status} {package}: Missing")
            print(f"  {YELLOW}⚠ Install with: pip install {package}{RESET}")
            all_installed = False
    
    return all_installed

def check_odbc_driver():
    """Check if ODBC Driver 17 for SQL Server is available"""
    try:
        import pyodbc
        drivers = pyodbc.drivers()
        has_driver = any("SQL Server" in d for d in drivers)
        status = check_mark(has_driver)
        print(f"{status} ODBC Driver: {'Found' if has_driver else 'Not found'}")
        if has_driver:
            matching = [d for d in drivers if "SQL Server" in d]
            print(f"  Available: {', '.join(matching)}")
        else:
            print(f"  {YELLOW}⚠ Download from: https://learn.microsoft.com/en-us/sql/connect/odbc/{RESET}")
        return has_driver
    except ImportError:
        print(f"{RED}✗{RESET} pyodbc not installed")
        return False

def check_env_variables():
    """Check critical environment variables"""
    from dotenv import load_dotenv
    load_dotenv()
    
    critical = [
        ("SECRET_KEY", "Flask secret key"),
        ("JWT_SECRET_KEY", "JWT secret key"),
        ("DB_SERVER", "Database server"),
        ("DB_NAME", "Database name"),
        ("DB_USER", "Database user"),
        ("DB_PASSWORD", "Database password"),
    ]
    
    optional = [
        ("OPENAI_API_KEY", "AI features"),
        ("STRIPE_SECRET_KEY", "Stripe payments"),
        ("RAZORPAY_KEY_ID", "Razorpay payments"),
        ("SMTP_HOST", "Email notifications"),
    ]
    
    all_set = True
    for var, description in critical:
        value = os.getenv(var)
        is_set = bool(value)
        status = check_mark(is_set)
        print(f"{status} {var}: {'Set' if is_set else 'Missing'} ({description})")
        if not is_set:
            all_set = False
    
    print(f"\n{BLUE}Optional Configuration:{RESET}")
    for var, description in optional:
        value = os.getenv(var)
        is_set = bool(value)
        icon = "✓" if is_set else "○"
        print(f"  {icon} {var}: {'Set' if is_set else 'Not set'} ({description})")
    
    return all_set

def check_directory_structure():
    """Check required directories exist"""
    required_dirs = [
        "templates",
        "static",
        "migrations",
        "auth",
        "products",
        "orders",
        "setup",
    ]
    
    all_exist = True
    for dirname in required_dirs:
        path = Path(dirname)
        exists = path.is_dir()
        status = check_mark(exists)
        print(f"{status} {dirname}/ directory: {'Found' if exists else 'Missing'}")
        if not exists:
            all_exist = False
    
    # Check instance directory (created on first run)
    instance_path = Path("instance")
    if instance_path.is_dir():
        config_file = instance_path / "config.json"
        if config_file.is_file():
            print(f"{GREEN}✓{RESET} instance/config.json: Found (setup complete)")
        else:
            print(f"{YELLOW}○{RESET} instance/config.json: Not found (setup pending)")
    else:
        print(f"{YELLOW}○{RESET} instance/ directory: Will be created on first run")
    
    return all_exist

def check_database_connection(skip=False):
    """Test database connection"""
    if skip:
        print(f"{YELLOW}○{RESET} Database connection: Skipped (will be configured in setup wizard)")
        return None
    
    from dotenv import load_dotenv
    load_dotenv()
    
    try:
        import pyodbc
        
        driver = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server")
        server = os.getenv("DB_SERVER", "localhost")
        database = os.getenv("DB_NAME", "makeinwood")
        username = os.getenv("DB_USER")
        password = os.getenv("DB_PASSWORD")
        
        if not all([username, password]):
            print(f"{YELLOW}○{RESET} Database connection: Skipped (credentials not set)")
            return None
        
        conn_str = f"DRIVER={{{driver}}};SERVER={server};UID={username};PWD={password};TrustServerCertificate=yes;"
        
        try:
            conn = pyodbc.connect(conn_str, timeout=5)
            conn.close()
            print(f"{GREEN}✓{RESET} Database connection: Successful")
            return True
        except pyodbc.Error as e:
            print(f"{RED}✗{RESET} Database connection: Failed")
            print(f"  {YELLOW}Error: {str(e)[:100]}{RESET}")
            return False
    except ImportError:
        print(f"{YELLOW}○{RESET} Database connection: Skipped (pyodbc not installed)")
        return None

def main():
    """Run all validation checks"""
    # Check for --skip-db flag
    skip_db = "--skip-db" in sys.argv or "--quick" in sys.argv
    
    print_header("MakeinWood — Startup Validation")
    
    print(f"{BLUE}Checking Prerequisites...{RESET}\n")
    
    results = {
        "Python version": check_python_version(),
        ".env file": check_env_file(),
        "Dependencies": check_dependencies(),
        "ODBC driver": check_odbc_driver(),
    }
    
    print(f"\n{BLUE}Checking Directory Structure...{RESET}\n")
    results["Directories"] = check_directory_structure()
    
    print(f"\n{BLUE}Checking Environment Variables...{RESET}\n")
    results["Environment"] = check_env_variables()
    
    print(f"\n{BLUE}Checking Database Connection...{RESET}\n")
    db_result = check_database_connection(skip=skip_db)
    if db_result is not None:
        results["Database"] = db_result
    
    # Summary
    print_header("Validation Summary")
    
    passed = sum(1 for v in results.values() if v is True)
    failed = sum(1 for v in results.values() if v is False)
    total = len(results)
    
    for check, result in results.items():
        status = check_mark(result) if result is not None else f"{YELLOW}○{RESET}"
        print(f"{status} {check}")
    
    print(f"\n{BLUE}Results: {passed}/{total} passed, {failed} failed{RESET}\n")
    
    if failed == 0:
        print(f"{GREEN}✓ All critical checks passed! Ready to start the application.{RESET}")
        print(f"\n  Run: {BLUE}python app.py{RESET}\n")
        return 0
    else:
        print(f"{YELLOW}⚠ Some checks failed. Fix the issues above before starting.{RESET}\n")
        return 1

if __name__ == "__main__":
    sys.exit(main())
