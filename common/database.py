"""
MakeinWood — Database Connection Pool
SQL Server via pyodbc with connection pooling.
"""
# Try to import pyodbc - gracefully handle if not available
try:
    import pyodbc
    PYODBC_AVAILABLE = True
except ImportError:
    PYODBC_AVAILABLE = False
    # Create mock exception classes so code doesn't break
    class MockPyodbcError(Exception):
        pass
    
    class pyodbc:
        """Mock pyodbc module when not installed"""
        Error = MockPyodbcError
        InterfaceError = MockPyodbcError
        OperationalError = MockPyodbcError
        ProgrammingError = MockPyodbcError
        SQL_CHAR = None
        SQL_WCHAR = None
        Connection = object
        
        @staticmethod
        def connect(*args, **kwargs):
            raise ImportError(
                "pyodbc is not installed. "
                "Install it with: pip install pyodbc\n"
                "Or see PYODBC_FIX.md for Visual C++ Build Tools installation."
            )

import threading
import queue
import time
import structlog
from contextlib import contextmanager

logger = structlog.get_logger(__name__)


def test_db_connection(driver: str, server: str, port: str, db_name: str, user: str, password: str) -> tuple:
    """
    Test a database connection without initialising the pool.
    
    Returns:
        (success: bool, message: str)
    """
    if not PYODBC_AVAILABLE:
        return False, (
            "pyodbc is not installed. Database features are currently unavailable.\n\n"
            "To fix this:\n"
            "1. Install Visual C++ Build Tools (see PYODBC_FIX.md)\n"
            "2. Or download pre-built pyodbc wheel\n"
            "3. Or use Python 3.11/3.12 instead of 3.14"
        )
    
    conn_str = (
        f"DRIVER={{{driver}}};"
        f"SERVER={server},{port};"
        f"DATABASE={db_name};"
        f"UID={user};"
        f"PWD={password};"
        f"TrustServerCertificate=yes;"
    )
    try:
        conn = pyodbc.connect(conn_str, autocommit=True, timeout=10)
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.close()
        conn.close()
        return True, "Connection successful."
    except pyodbc.InterfaceError as e:
        return False, f"Driver error: {e}. Is '{driver}' installed?"
    except pyodbc.OperationalError as e:
        return False, f"Cannot reach server: {e}"
    except pyodbc.ProgrammingError as e:
        return False, f"Database error: {e}"
    except Exception as e:
        return False, f"Connection failed: {e}"


def test_server_connection(driver: str, server: str, port: str, user: str, password: str) -> tuple:
    """
    Test a connection to the SQL Server instance (no database specified).
    Used during setup to verify credentials before creating the database.
    
    Returns:
        (success: bool, message: str)
    """
    if not PYODBC_AVAILABLE:
        return False, (
            "pyodbc is not installed. Database features are currently unavailable.\n\n"
            "To fix this:\n"
            "1. Install Visual C++ Build Tools (see PYODBC_FIX.md)\n"
            "2. Or download pre-built pyodbc wheel\n"
            "3. Or use Python 3.11/3.12 instead of 3.14"
        )
    
    conn_str = (
        f"DRIVER={{{driver}}};"
        f"SERVER={server},{port};"
        f"UID={user};"
        f"PWD={password};"
        f"TrustServerCertificate=yes;"
    )
    try:
        conn = pyodbc.connect(conn_str, autocommit=True, timeout=10)
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.close()
        conn.close()
        return True, "Server connection successful."
    except Exception as e:
        return False, f"Server connection failed: {e}"


def create_database_if_not_exists(driver: str, server: str, port: str, db_name: str, user: str, password: str) -> tuple:
    """
    Connect to master and create the database if it does not exist.
    
    Returns:
        (success: bool, message: str)
    """
    if not PYODBC_AVAILABLE:
        return False, (
            "pyodbc is not installed. Database features are currently unavailable.\n\n"
            "To fix this:\n"
            "1. Install Visual C++ Build Tools (see PYODBC_FIX.md)\n"
            "2. Or download pre-built pyodbc wheel\n"
            "3. Or use Python 3.11/3.12 instead of 3.14"
        )
    
    conn_str = (
        f"DRIVER={{{driver}}};"
        f"SERVER={server},{port};"
        f"DATABASE=master;"
        f"UID={user};"
        f"PWD={password};"
        f"TrustServerCertificate=yes;"
    )
    try:
        conn = pyodbc.connect(conn_str, autocommit=True, timeout=15)
        cursor = conn.cursor()
        # Check if DB exists
        cursor.execute("SELECT DB_ID(?)", (db_name,))
        row = cursor.fetchone()
        if row and row[0] is not None:
            cursor.close()
            conn.close()
            return True, f"Database '{db_name}' already exists."
        # Create it
        cursor.execute(f"CREATE DATABASE [{db_name}]")
        cursor.close()
        conn.close()
        return True, f"Database '{db_name}' created successfully."
    except Exception as e:
        return False, f"Failed to create database: {e}"


class ConnectionPool:
    """Thread-safe connection pool for SQL Server via pyodbc."""

    _instance = None
    _lock = threading.Lock()

    def __init__(self, connection_string: str, pool_size: int = 10, timeout: int = 30):
        self._connection_string = connection_string
        self._pool_size = pool_size
        self._timeout = timeout
        self._pool: queue.Queue = queue.Queue(maxsize=pool_size)
        self._active_count = 0
        self._pool_lock = threading.Lock()
        self._initialized = False

    @classmethod
    def initialize(cls, connection_string: str, pool_size: int = 10, timeout: int = 30):
        """Initialize the singleton pool."""
        if not PYODBC_AVAILABLE:
            raise ImportError(
                "pyodbc is not installed. Database connection pool cannot be initialized.\n"
                "See PYODBC_FIX.md for installation instructions."
            )
        
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls(connection_string, pool_size, timeout)
                logger.info("connection_pool_initialized", pool_size=pool_size)
            return cls._instance

    @classmethod
    def get_instance(cls) -> "ConnectionPool":
        if cls._instance is None:
            raise RuntimeError("ConnectionPool not initialized. Call initialize() first.")
        return cls._instance

    def _create_connection(self) -> pyodbc.Connection:
        """Create a new database connection."""
        conn = pyodbc.connect(self._connection_string, autocommit=True, timeout=self._timeout)
        conn.setdecoding(pyodbc.SQL_CHAR, encoding="utf-8")
        conn.setdecoding(pyodbc.SQL_WCHAR, encoding="utf-8")
        conn.setencoding(encoding="utf-8")
        return conn

    def _validate_connection(self, conn: pyodbc.Connection) -> bool:
        """Check if connection is still alive."""
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
            return True
        except Exception:
            return False

    def get(self) -> pyodbc.Connection:
        """Get a connection from the pool."""
        # Try to get from pool
        try:
            conn = self._pool.get_nowait()
            if self._validate_connection(conn):
                return conn
            else:
                # Connection is stale, close and create new
                try:
                    conn.close()
                except Exception:
                    pass
                with self._pool_lock:
                    self._active_count -= 1
        except queue.Empty:
            pass

        # Create new connection if pool isn't full
        with self._pool_lock:
            if self._active_count < self._pool_size:
                self._active_count += 1
                try:
                    conn = self._create_connection()
                    return conn
                except Exception as e:
                    self._active_count -= 1
                    logger.error("connection_create_failed", error=str(e))
                    raise

        # Pool is full, wait for a connection
        try:
            conn = self._pool.get(timeout=self._timeout)
            if self._validate_connection(conn):
                return conn
            try:
                conn.close()
            except Exception:
                pass
            with self._pool_lock:
                self._active_count -= 1
            return self._create_connection()
        except queue.Empty:
            raise TimeoutError(
                f"Could not get connection from pool within {self._timeout}s. "
                f"Pool size: {self._pool_size}, active: {self._active_count}"
            )

    def release(self, conn: pyodbc.Connection):
        """Return a connection to the pool."""
        try:
            if self._validate_connection(conn):
                conn.autocommit = True  # Reset state
                self._pool.put_nowait(conn)
            else:
                conn.close()
                with self._pool_lock:
                    self._active_count -= 1
        except queue.Full:
            conn.close()
            with self._pool_lock:
                self._active_count -= 1
        except Exception:
            with self._pool_lock:
                self._active_count -= 1

    def close_all(self):
        """Close all connections in the pool."""
        while not self._pool.empty():
            try:
                conn = self._pool.get_nowait()
                conn.close()
            except Exception:
                pass
        with self._pool_lock:
            self._active_count = 0
        logger.info("connection_pool_closed")

    @property
    def stats(self) -> dict:
        return {
            "pool_size": self._pool_size,
            "active_connections": self._active_count,
            "available": self._pool.qsize(),
        }


def init_db(app):
    """Initialize database connection pool from Flask app config.
    
    Gracefully skips initialization if DB config is missing or connection
    fails (allows setup wizard to run without a configured database).
    """
    # Check if pyodbc is available
    if not PYODBC_AVAILABLE:
        logger.warning(
            "db_init_skipped", 
            reason="pyodbc not installed — database features disabled. See PYODBC_FIX.md"
        )
        return False
    
    config = app.config
    db_password = config.get("DB_PASSWORD", "")
    
    # Skip if no password configured (setup not yet done)
    if not db_password:
        logger.warning("db_init_skipped", reason="No DB_PASSWORD configured — setup may be pending.")
        return False

    conn_str = (
        f"DRIVER={{{config['DB_DRIVER']}}};"
        f"SERVER={config['DB_SERVER']},{config['DB_PORT']};"
        f"DATABASE={config['DB_NAME']};"
        f"UID={config['DB_USER']};"
        f"PWD={db_password};"
        f"TrustServerCertificate=yes;"
    )
    try:
        ConnectionPool.initialize(
            connection_string=conn_str,
            pool_size=config.get("DB_POOL_SIZE", 10),
            timeout=config.get("DB_POOL_TIMEOUT", 30),
        )
        return True
    except Exception as e:
        logger.error("db_init_failed", error=str(e))
        return False
