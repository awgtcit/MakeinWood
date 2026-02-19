"""
MakeinWood — Setup Services
Backend logic for the first-run setup wizard:
  - DB connection testing
  - Database / table creation
  - Admin user bootstrap
  - Store settings initialization
  - Instance config persistence
"""
import json
import os
import re
import secrets
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Try to import pyodbc - gracefully handle if not available
try:
    import pyodbc
    PYODBC_AVAILABLE = True
except ImportError:
    PYODBC_AVAILABLE = False
    # Mock pyodbc module when not installed
    class pyodbc:
        """Mock pyodbc module when not installed"""
        Error = ImportError
        
        @staticmethod
        def connect(*args, **kwargs):
            raise ImportError(
                "pyodbc is not installed. "
                "Install it with: pip install pyodbc\n"
                "Or see PYODBC_FIX.md for Visual C++ Build Tools installation."
            )

import structlog

logger = structlog.get_logger(__name__)

# ── Paths ──
BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_CONFIG_FILE = INSTANCE_DIR / "config.json"
MIGRATION_FILE = BASE_DIR / "migrations" / "V1__initial_schema.sql"


# ─────────────────────────────────────────────
# Connection helpers
# ─────────────────────────────────────────────

def _build_conn_str(cfg: dict, database: str = None) -> str:
    """Build an ODBC connection string from config dict."""
    db = database or cfg.get("DB_NAME", "master")
    return (
        f"DRIVER={{{cfg['DB_DRIVER']}}};"
        f"SERVER={cfg['DB_SERVER']},{cfg['DB_PORT']};"
        f"DATABASE={db};"
        f"UID={cfg['DB_USER']};"
        f"PWD={cfg['DB_PASSWORD']};"
        f"TrustServerCertificate=yes;"
    )


def _connect(cfg: dict, database: str = None, autocommit: bool = True) -> pyodbc.Connection:
    """Get a raw pyodbc connection."""
    return pyodbc.connect(_build_conn_str(cfg, database), autocommit=autocommit, timeout=15)


# ─────────────────────────────────────────────
# Step 1 — Test connection
# ─────────────────────────────────────────────

def test_connection(cfg: dict) -> tuple:
    """
    Verify we can reach the SQL Server instance (connects to master).

    Args:
        cfg: dict with DB_DRIVER, DB_SERVER, DB_PORT, DB_USER, DB_PASSWORD

    Returns:
        (success: bool, message: str)
    """
    if not PYODBC_AVAILABLE:
        return False, (
            "pyodbc is not installed. Database features are currently unavailable.\\n\\n"
            "To fix this:\\n"
            "1. Install Visual C++ Build Tools from: https://visualstudio.microsoft.com/visual-cpp-build-tools/\\n"
            "2. Then run: pip install pyodbc\\n"
            "3. Or download pre-built wheel from: https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyodbc\\n"
            "4. Or use Python 3.11/3.12 instead of 3.14\\n\\n"
            "See PYODBC_FIX.md for detailed instructions."
        )
    
    try:
        conn = _connect(cfg, database="master")
        cursor = conn.cursor()
        cursor.execute("SELECT @@VERSION")
        version = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        # Extract short version string
        short = version.split("\n")[0].strip() if version else "SQL Server"
        return True, f"Connected to {short}"
    except pyodbc.InterfaceError as e:
        return False, f"Driver error — is '{cfg.get('DB_DRIVER')}' installed?  ({e})"
    except pyodbc.OperationalError as e:
        return False, f"Cannot reach server {cfg.get('DB_SERVER')}:{cfg.get('DB_PORT')} — {e}"
    except Exception as e:
        return False, f"Connection failed: {e}"


# ─────────────────────────────────────────────
# Step 2 — Create database & run migration
# ─────────────────────────────────────────────

def create_database(cfg: dict) -> tuple:
    """Create the application database if it doesn't exist.
    
    Returns:
        (success: bool, message: str)
    """
    db_name = cfg["DB_NAME"]
    try:
        conn = _connect(cfg, database="master")
        cursor = conn.cursor()
        cursor.execute("SELECT DB_ID(?)", (db_name,))
        row = cursor.fetchone()
        if row and row[0] is not None:
            cursor.close()
            conn.close()
            return True, f"Database '{db_name}' already exists."
        cursor.execute(f"CREATE DATABASE [{db_name}]")
        cursor.close()
        conn.close()
        logger.info("database_created", db_name=db_name)
        return True, f"Database '{db_name}' created successfully."
    except Exception as e:
        logger.error("database_create_failed", error=str(e))
        return False, f"Failed to create database: {e}"


def run_migration(cfg: dict) -> tuple:
    """
    Execute the V1 migration SQL against the application database.
    Splits on 'GO' batch separators and executes each batch.

    Returns:
        (success: bool, message: str, tables_created: int)
    """
    if not MIGRATION_FILE.is_file():
        return False, f"Migration file not found: {MIGRATION_FILE}", 0

    sql_content = MIGRATION_FILE.read_text(encoding="utf-8")

    # Split on GO statements (case-insensitive, on their own line)
    batches = re.split(r'^\s*GO\s*$', sql_content, flags=re.MULTILINE | re.IGNORECASE)

    # If no GO separators, try splitting on double-newline followed by CREATE/INSERT/SET
    if len(batches) <= 1:
        # Execute as individual statements separated by semicolons
        # But some statements (CREATE TABLE) span multiple lines, so use GO-less approach
        batches = [sql_content]

    conn = None
    tables_created = 0
    try:
        # Use explicit transactions (autocommit=False) for better FK constraint handling
        conn = _connect(cfg, autocommit=False)
        cursor = conn.cursor()

        for i, batch in enumerate(batches, 1):
            batch = batch.strip()
            if not batch:
                logger.debug("batch_empty", batch_num=i)
                continue
            # Skip batches that are ONLY comments (all lines start with --)
            lines = [line.strip() for line in batch.split('\n') if line.strip()]
            if all(line.startswith('--') for line in lines):
                logger.debug("batch_all_comments", batch_num=i)
                continue
            try:
                # List existing tables before executing batch (for debugging)
                cursor.execute("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME")
                existing_tables = [row[0] for row in cursor.fetchall()]
                logger.debug("before_batch", batch_num=i, existing_tables=existing_tables)
                
                # Check if this batch has IF OBJECT_ID - if so, check table existence in Python
                if 'IF OBJECT_ID' in batch:
                    # Extract table name from IF OBJECT_ID('dbo.table_name','U')
                    import re as regex
                    match = regex.search(r"IF OBJECT_ID\('dbo\.(\w+)','U'\)\s+IS NULL", batch)
                    if match:
                        table_name = match.group(1)
                        if table_name in existing_tables:
                            logger.info("table_exists_skip", table_name=table_name, batch_num=i)
                            continue
                        # Remove the IF check and just execute CREATE TABLE
                        batch = regex.sub(r"IF OBJECT_ID\('dbo\.\w+','U'\)\s+IS NULL\s+", "", batch)
                        logger.info("executing_batch", batch_num=i, table_name=table_name, batch_size=len(batch))
                else:
                    logger.info("executing_batch_no_if", batch_num=i, batch_preview=batch[:100])
                
                cursor.execute(batch)
                # Commit after each batch so tables are visible to subsequent FK constraints
                conn.commit()
                
                # Create a new cursor after commit to refresh metadata cache
                cursor.close()
                cursor = conn.cursor()
                
                # Count CREATE TABLE statements in this batch
                table_count = len(re.findall(r'CREATE\s+TABLE', batch, re.IGNORECASE))
                tables_created += table_count
                
                # Verify tables were created by listing them
                if table_count > 0:
                    cursor.execute("SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE='BASE TABLE'")
                    actual_tables = cursor.fetchone()[0]
                    logger.debug("batch_executed", batch_num=i, tables_in_batch=table_count, total_tables=actual_tables)
                
            except pyodbc.ProgrammingError as e:
                err_msg = str(e)
                # Skip "already exists" errors for idempotency
                if "already an object named" in err_msg.lower() or "already exists" in err_msg.lower():
                    logger.warning("migration_object_exists", detail=err_msg[:200])
                    conn.rollback()  # Rollback failed batch
                    continue
                # Log the failing batch for debugging
                logger.error("batch_failed", batch_num=i, batch_preview=batch[:500], error=err_msg[:300])
                raise

        cursor.close()
        conn.close()
        logger.info("migration_completed", tables_created=tables_created)
        return True, f"Migration completed. {tables_created} table(s) created.", tables_created

    except Exception as e:
        if conn:
            try:
                conn.rollback()  # Rollback any uncommitted changes
                conn.close()
            except Exception:
                pass
        logger.error("migration_failed", error=str(e))
        return False, f"Migration failed: {e}", tables_created


# ─────────────────────────────────────────────
# Step 3 — Create admin user
# ─────────────────────────────────────────────

def create_admin_user(cfg: dict, email: str, password: str, first_name: str, last_name: str) -> tuple:
    """
    Create the first admin user and assign super_admin role.

    Returns:
        (success: bool, message: str, user_id: str | None)
    """
    from common.security import hash_password

    user_id = str(uuid.uuid4())
    password_hash = hash_password(password)
    now = datetime.now(timezone.utc).isoformat()

    conn = None
    try:
        conn = _connect(cfg)
        cursor = conn.cursor()

        # Check if any admin already exists
        cursor.execute(
            "SELECT COUNT(*) FROM users u JOIN user_roles ur ON u.id = ur.user_id "
            "JOIN roles r ON ur.role_id = r.id WHERE r.name = 'super_admin'"
        )
        count = cursor.fetchone()[0]
        if count > 0:
            cursor.close()
            conn.close()
            return True, "An admin user already exists.", None

        # Insert user
        cursor.execute(
            """
            INSERT INTO users (id, email, password_hash, first_name, last_name,
                               email_verified, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 1, 1, GETUTCDATE(), GETUTCDATE())
            """,
            (user_id, email.lower().strip(), password_hash, first_name.strip(), last_name.strip()),
        )

        # Get super_admin role id
        cursor.execute("SELECT id FROM roles WHERE name = 'super_admin'")
        role_row = cursor.fetchone()
        if not role_row:
            cursor.close()
            conn.close()
            return False, "Role 'super_admin' not found. Did the migration seed data run?", None
        role_id = role_row[0]

        # Assign role
        cursor.execute(
            "INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)",
            (user_id, role_id),
        )

        cursor.close()
        conn.close()
        logger.info("admin_user_created", user_id=user_id, email=email)
        return True, f"Admin user '{email}' created successfully.", user_id

    except Exception as e:
        if conn:
            try:
                conn.close()
            except Exception:
                pass
        logger.error("admin_user_creation_failed", error=str(e))
        return False, f"Failed to create admin user: {e}", None


# ─────────────────────────────────────────────
# Step 4 — Save store settings
# ─────────────────────────────────────────────

def save_store_settings(cfg: dict, settings: dict) -> tuple:
    """
    Upsert store settings into the store_settings table.
    Uses MERGE for SQL Server upserts.

    Args:
        cfg: DB connection config
        settings: dict of setting_key → setting_value pairs

    Returns:
        (success: bool, message: str)
    """
    conn = None
    try:
        conn = _connect(cfg)
        cursor = conn.cursor()

        for key, value in settings.items():
            cursor.execute(
                """
                MERGE store_settings AS target
                USING (SELECT ? AS setting_key, ? AS setting_value) AS source
                ON target.setting_key = source.setting_key
                WHEN MATCHED THEN
                    UPDATE SET setting_value = source.setting_value, updated_at = GETUTCDATE()
                WHEN NOT MATCHED THEN
                    INSERT (setting_key, setting_value, created_at, updated_at)
                    VALUES (source.setting_key, source.setting_value, GETUTCDATE(), GETUTCDATE());
                """,
                (key, str(value)),
            )

        cursor.close()
        conn.close()
        logger.info("store_settings_saved", count=len(settings))
        return True, f"Saved {len(settings)} store setting(s)."

    except Exception as e:
        if conn:
            try:
                conn.close()
            except Exception:
                pass
        logger.error("store_settings_save_failed", error=str(e))
        return False, f"Failed to save store settings: {e}"


# ─────────────────────────────────────────────
# Instance config file
# ─────────────────────────────────────────────

def generate_secrets() -> dict:
    """Generate cryptographically strong secrets for Flask and JWT."""
    return {
        "SECRET_KEY": secrets.token_urlsafe(64),
        "JWT_SECRET_KEY": secrets.token_urlsafe(64),
    }


def write_instance_config(config: dict):
    """
    Write instance/config.json.  Creates the instance/ directory if needed.

    The config dict should contain at minimum:
        DB_DRIVER, DB_SERVER, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD,
        SECRET_KEY, JWT_SECRET_KEY, setup_complete (bool)
    """
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    with open(INSTANCE_CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    logger.info("instance_config_written", path=str(INSTANCE_CONFIG_FILE))


def read_instance_config() -> dict:
    """Read instance/config.json.  Returns {} if absent."""
    if INSTANCE_CONFIG_FILE.is_file():
        try:
            with open(INSTANCE_CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}
