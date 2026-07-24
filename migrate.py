"""
MakeinWood — Idempotent DB migrator (runs on container startup).

Applies every migrations/VN__*.sql that has NOT been applied yet, in version
order, against the app's configured database (env-driven: `db` in Docker, the
dev server locally). Applied files are recorded in dbo._schema_migrations so a
migration runs exactly once — existing tables AND seed data are never touched.

Baseline: an already-populated DB (has `users` but no tracking table) is
treated as if V1 was applied out-of-band, so we never re-run V1's seed inserts.

Migration files must stay additive (new tables/columns, IF NOT EXISTS guards) —
this runner will not drop or rewrite existing data.
"""
import re
import sys
import time

import structlog

from config import Config
from setup.services import _connect, create_database, BASE_DIR

logger = structlog.get_logger("migrate")

MIGRATIONS_DIR = BASE_DIR / "migrations"


def _cfg() -> dict:
    c = Config()
    return {
        "DB_DRIVER": c.DB_DRIVER, "DB_SERVER": c.DB_SERVER, "DB_PORT": c.DB_PORT,
        "DB_NAME": c.DB_NAME, "DB_USER": c.DB_USER, "DB_PASSWORD": c.DB_PASSWORD,
    }


def _migration_files():
    """Return [(version:int, Path)] sorted. Only canonical `V<n>__<name>.sql`;
    excludes backups/old/cleanup variants (V1__initial_schema_BACKUP.sql etc.)."""
    out = []
    for p in MIGRATIONS_DIR.glob("V*.sql"):
        m = re.match(r"V(\d+)__", p.name)
        if m and not re.search(r"_(OLD|BACKUP|CLEANUP)", p.name, re.IGNORECASE):
            out.append((int(m.group(1)), p))
    versions = [v for v, _ in out]
    if len(versions) != len(set(versions)):
        raise SystemExit(f"Duplicate migration version numbers: {sorted(versions)}")
    return sorted(out)


def _wait_for_db(cfg, retries=30, delay=2) -> bool:
    for i in range(retries):
        try:
            _connect(cfg, database="master").close()
            return True
        except Exception as e:  # noqa: BLE001 — retry any connection error
            logger.info("waiting_for_db", attempt=i + 1, error=str(e)[:120])
            time.sleep(delay)
    return False


def _run_sql_file(conn, path) -> int:
    """Execute one .sql file, split on GO batches. Returns batches executed."""
    sql = path.read_text(encoding="utf-8")
    batches = re.split(r"^\s*GO\s*$", sql, flags=re.MULTILINE | re.IGNORECASE) or [sql]
    cur = conn.cursor()
    ran = 0
    for batch in batches:
        batch = batch.strip()
        if not batch:
            continue
        lines = [ln.strip() for ln in batch.splitlines() if ln.strip()]
        if all(ln.startswith("--") for ln in lines):  # comment-only batch
            continue
        cur.execute(batch)
        conn.commit()
        cur.close()
        cur = conn.cursor()  # fresh cursor so metadata cache sees new objects
        ran += 1
    cur.close()
    return ran


def main() -> int:
    cfg = _cfg()
    logger.info("migrate_start", server=cfg["DB_SERVER"], db=cfg["DB_NAME"])

    if not _wait_for_db(cfg):
        logger.error("migrate_db_unreachable", server=cfg["DB_SERVER"])
        return 1

    ok, msg = create_database(cfg)
    logger.info("migrate_database", message=msg)
    if not ok:
        return 1

    conn = _connect(cfg, autocommit=False)
    cur = conn.cursor()

    # Tracking table
    cur.execute(
        "IF OBJECT_ID('dbo._schema_migrations','U') IS NULL "
        "CREATE TABLE dbo._schema_migrations ("
        "  filename NVARCHAR(255) NOT NULL PRIMARY KEY,"
        "  applied_at DATETIME2 NOT NULL DEFAULT GETUTCDATE())"
    )
    conn.commit()

    cur.execute("SELECT filename FROM dbo._schema_migrations")
    applied = {r[0] for r in cur.fetchall()}

    files = _migration_files()

    # Baseline: DB already has the schema (users exists) but no tracking rows →
    # V1 was applied before this runner existed; record it without re-running.
    if not applied and files:
        cur.execute("SELECT OBJECT_ID('dbo.users','U')")
        if cur.fetchone()[0] is not None:
            v1 = files[0][1].name
            cur.execute("INSERT INTO dbo._schema_migrations (filename) VALUES (?)", (v1,))
            conn.commit()
            applied.add(v1)
            logger.info("migrate_baseline_recorded", file=v1)

    pending = [(v, p) for v, p in files if p.name not in applied]
    for _, path in pending:
        ran = _run_sql_file(conn, path)
        cur = conn.cursor()
        cur.execute("INSERT INTO dbo._schema_migrations (filename) VALUES (?)", (path.name,))
        conn.commit()
        logger.info("migrate_applied", file=path.name, batches=ran)

    conn.close()
    logger.info("migrate_complete", total=len(files), newly_applied=len(pending))
    return 0


if __name__ == "__main__":
    sys.exit(main())
