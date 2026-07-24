"""
MakeinWood — Configuration
Environment-based configuration with sensible defaults.
Instance config (instance/config.json) overrides env vars after setup wizard.
"""
import json
import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Instance config path ──
INSTANCE_DIR = Path(__file__).resolve().parent / "instance"
INSTANCE_CONFIG_FILE = INSTANCE_DIR / "config.json"

# ── Cache for instance config (loaded once per process) ──
_instance_config_cache = None
_instance_config_mtime = None


def load_instance_config() -> dict:
    """Load instance/config.json if it exists. Returns {} if not found.
    Caches the result and only reloads if file is modified."""
    global _instance_config_cache, _instance_config_mtime

    if not INSTANCE_CONFIG_FILE.is_file():
        return {}

    try:
        current_mtime = INSTANCE_CONFIG_FILE.stat().st_mtime
        # Return cached config if file hasn't changed
        if _instance_config_cache is not None and _instance_config_mtime == current_mtime:
            return _instance_config_cache

        # Load and cache
        with open(INSTANCE_CONFIG_FILE, "r", encoding="utf-8") as f:
            _instance_config_cache = json.load(f)
            _instance_config_mtime = current_mtime
            return _instance_config_cache
    except (json.JSONDecodeError, OSError):
        return {}


def is_setup_complete() -> bool:
    """Check whether the first-run setup wizard has been completed."""
    cfg = load_instance_config()
    return cfg.get("setup_complete", False) is True


def _ic(key: str, default=None):
    """Get a configuration value with setup-aware precedence.

    Before setup completion: env var > instance config > default
    After setup completion:  instance config > env var > default
    """
    cfg = load_instance_config()

    # After wizard completion, prefer persisted instance settings to avoid
    # accidental overrides from unrelated machine-level environment variables.
    if cfg.get("setup_complete") is True and key in cfg:
        return cfg.get(key, default)

    env = os.getenv(key)
    if env is not None:
        return env
    return cfg.get(key, default)


class Config:
    """Base configuration."""

    # ── Flask ──
    SECRET_KEY = _ic("SECRET_KEY", "dev-secret-change-me")
    DEBUG = False
    TESTING = False

    # ── JWT ──
    JWT_SECRET_KEY = _ic("JWT_SECRET_KEY", "jwt-dev-secret")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        seconds=int(_ic("JWT_ACCESS_TOKEN_EXPIRES", 900))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        seconds=int(_ic("JWT_REFRESH_TOKEN_EXPIRES", 604800))
    )

    # ── Database (SQL Server via pyodbc) ──
    DB_DRIVER = _ic("DB_DRIVER", "SQL Server")
    DB_SERVER = _ic("DB_SERVER", "localhost")
    DB_PORT = _ic("DB_PORT", "1433")
    DB_NAME = _ic("DB_NAME", "makeinwood")
    DB_USER = _ic("DB_USER", "sa")
    DB_PASSWORD = _ic("DB_PASSWORD", "")
    DB_POOL_SIZE = int(_ic("DB_POOL_SIZE", 10))
    DB_POOL_TIMEOUT = int(_ic("DB_POOL_TIMEOUT", 30))

    @property
    def DB_CONNECTION_STRING(self):
        return (
            f"DRIVER={{{self.DB_DRIVER}}};"
            f"SERVER={self.DB_SERVER},{self.DB_PORT};"
            f"DATABASE={self.DB_NAME};"
            f"UID={self.DB_USER};"
            f"PWD={self.DB_PASSWORD};"
            f"TrustServerCertificate=yes;"
        )

    # ── CORS ──
    CORS_ORIGINS = _ic("CORS_ORIGINS", "*")

    # ── Redis ──
    REDIS_URL = _ic("REDIS_URL", "redis://localhost:6379/0")

    # ── AI / OpenAI ──
    OPENAI_API_KEY = _ic("OPENAI_API_KEY", "")
    OPENAI_MODEL = _ic("OPENAI_MODEL", "gpt-4o")

    # ── OAuth (Sign in with Google / Apple) ──
    GOOGLE_CLIENT_ID = _ic("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET = _ic("GOOGLE_CLIENT_SECRET", "")
    APPLE_CLIENT_ID = _ic("APPLE_CLIENT_ID", "")      # Services ID (e.g. com.makeinwood.web)
    APPLE_TEAM_ID = _ic("APPLE_TEAM_ID", "")
    APPLE_KEY_ID = _ic("APPLE_KEY_ID", "")
    APPLE_PRIVATE_KEY = _ic("APPLE_PRIVATE_KEY", "")  # .p8 contents; escape newlines as \n

    # ── Stripe ──
    STRIPE_SECRET_KEY = _ic("STRIPE_SECRET_KEY", "")
    STRIPE_PUBLISHABLE_KEY = _ic("STRIPE_PUBLISHABLE_KEY", "")
    STRIPE_WEBHOOK_SECRET = _ic("STRIPE_WEBHOOK_SECRET", "")

    # ── Razorpay ──
    RAZORPAY_KEY_ID = _ic("RAZORPAY_KEY_ID", "")
    RAZORPAY_KEY_SECRET = _ic("RAZORPAY_KEY_SECRET", "")
    RAZORPAY_WEBHOOK_SECRET = _ic("RAZORPAY_WEBHOOK_SECRET", "")

    # ── WhatsApp ──
    WHATSAPP_API_URL = _ic("WHATSAPP_API_URL", "https://graph.facebook.com/v18.0")
    WHATSAPP_PHONE_NUMBER_ID = _ic("WHATSAPP_PHONE_NUMBER_ID", "")
    WHATSAPP_ACCESS_TOKEN = _ic("WHATSAPP_ACCESS_TOKEN", "")
    WHATSAPP_VERIFY_TOKEN = _ic("WHATSAPP_VERIFY_TOKEN", "")

    # ── SMTP ──
    SMTP_HOST = _ic("SMTP_HOST", "smtp.sendgrid.net")
    SMTP_PORT = int(_ic("SMTP_PORT", 587))
    SMTP_USER = _ic("SMTP_USER", "")
    SMTP_PASSWORD = _ic("SMTP_PASSWORD", "")
    SMTP_FROM_EMAIL = _ic("SMTP_FROM_EMAIL", "hello@makeinwood.com")
    SMTP_FROM_NAME = _ic("SMTP_FROM_NAME", "MakeinWood")
    ADMIN_EMAIL = _ic("ADMIN_EMAIL", "hello@makeinwood.com")

    # ── Upload ──
    UPLOAD_FOLDER = _ic("UPLOAD_FOLDER", "uploads")
    MAX_CONTENT_LENGTH = int(_ic("MAX_CONTENT_LENGTH", 16 * 1024 * 1024))

    # ── Rate Limiting ──
    RATE_LIMIT_DEFAULT = _ic("RATE_LIMIT_DEFAULT", "100/minute")
    RATE_LIMIT_LOGIN = _ic("RATE_LIMIT_LOGIN", "5/minute")

    # ── App ──
    APP_NAME = _ic("APP_NAME", "MakeinWood")
    APP_URL = _ic("APP_URL", "http://localhost:5000")

    # ── Developer Tools ──
    ENABLE_DEV_TOOLS = os.getenv("ENABLE_DEV_TOOLS", "false").lower() == "true"
    BACKUP_DIR = ".backups"
    MAX_FILE_SIZE_MB = 5
    BACKUP_RETENTION_DAYS = 7


class DevelopmentConfig(Config):
    DEBUG = True
    ENABLE_DEV_TOOLS = True  # Always enabled in development
    # Use in-memory rate limiting in development (no Redis required)
    REDIS_URL = os.getenv("REDIS_URL", "memory://")


class ProductionConfig(Config):
    DEBUG = False


class TestingConfig(Config):
    TESTING = True
    DB_NAME = "makeinwood_test"


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}
