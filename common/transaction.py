"""
MakeinWood — Transaction Manager
Provides transactional context for all write operations.
"""
import structlog
from common.database import ConnectionPool

logger = structlog.get_logger(__name__)


class TransactionManager:
    """
    Context manager for database transactions.
    
    Usage:
        with TransactionManager() as txn:
            cursor = txn.cursor()
            cursor.execute("INSERT INTO ...", (...))
            txn.commit()
    
    Automatically rolls back on exception and releases connection to pool.
    """

    def __init__(self):
        self._conn = None
        self._committed = False

    def __enter__(self):
        pool = ConnectionPool.get_instance()
        self._conn = pool.get()
        self._conn.autocommit = False
        self._committed = False
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type is not None:
                self.rollback()
                logger.warning(
                    "transaction_rolled_back",
                    error_type=exc_type.__name__ if exc_type else None,
                    error=str(exc_val) if exc_val else None,
                )
            elif not self._committed:
                # Auto-rollback if commit() was never called
                self.rollback()
                logger.warning("transaction_auto_rolled_back", reason="commit_not_called")
        finally:
            self._release()
        return False  # Do not suppress exceptions

    def cursor(self):
        """Get a cursor from the transaction connection."""
        if self._conn is None:
            raise RuntimeError("Transaction not started. Use 'with TransactionManager() as txn:'")
        return self._conn.cursor()

    def commit(self):
        """Commit the transaction."""
        if self._conn is None:
            raise RuntimeError("No active transaction to commit.")
        self._conn.commit()
        self._committed = True
        logger.debug("transaction_committed")

    def rollback(self):
        """Rollback the transaction."""
        if self._conn is not None:
            try:
                self._conn.rollback()
                logger.debug("transaction_rolled_back")
            except Exception as e:
                logger.error("transaction_rollback_failed", error=str(e))

    def _release(self):
        """Release connection back to pool."""
        if self._conn is not None:
            pool = ConnectionPool.get_instance()
            pool.release(self._conn)
            self._conn = None


class ReadOnlyConnection:
    """
    Context manager for read-only database access.
    Uses autocommit mode (no transaction overhead).
    
    Usage:
        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT ...")
            rows = cursor.fetchall()
    """

    def __init__(self):
        self._conn = None

    def __enter__(self):
        pool = ConnectionPool.get_instance()
        self._conn = pool.get()
        self._conn.autocommit = True
        return self._conn

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._conn is not None:
            pool = ConnectionPool.get_instance()
            pool.release(self._conn)
            self._conn = None
        return False
