"""Application configuration.

Settings are read from the file `.env` in the project folder (next to run.py),
or from real environment variables, which take priority. Example .env:

    DATABASE_URL=mysql://marhaba:marhaba123@127.0.0.1:3306/marhabadb
    SECRET_KEY=change-me
"""
import os

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))


def load_env_file(path=os.path.join(BASE_DIR, ".env")):
    """Tiny .env reader (KEY=VALUE lines, # comments). Existing variables are not overwritten."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env_file()

DEFAULT_MYSQL_URL = "mysql://marhaba:marhaba123@127.0.0.1:3306/marhabadb"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me-in-production")

    # MySQL is the main database:  mysql://user:password@host:3306/dbname
    # (SQLite, e.g. sqlite:///instance/marhaba.db, is only used by the unit tests)
    DATABASE_URL = os.environ.get("DATABASE_URL", DEFAULT_MYSQL_URL)

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "marhaba", "static", "uploads")
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024  # 4 MB uploads
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

    CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Demo exchange rate used only for showing an approximate CNY price.
    RATE_MAD_TO_CNY = float(os.environ.get("RATE_MAD_TO_CNY", "0.72"))
    # e-mail for "forgot password" (empty MAIL_SERVER = demo mode, the link is shown on the page)
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587") or 587)
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")
    MAIL_FROM = os.environ.get("MAIL_FROM", "")
    MAIL_USE_SSL = os.environ.get("MAIL_USE_SSL", "0").lower() in ("1", "true", "yes")

    # Indicative exchange rates for the currency switcher (1 MAD = …)
    CURRENCIES = {"MAD": [1.0, "MAD"], "CNY": [0.72, "¥"], "EUR": [0.092, "€"], "USD": [0.10, "$"]}

    LANGUAGES = {"en": "English", "fr": "Français", "zh": "简体中文", "ar": "العربية"}
    DEFAULT_LANGUAGE = "en"

    PAGE_SIZE = 9


class TestConfig(Config):
    TESTING = True
    CSRF_ENABLED = False
    SECRET_KEY = "test"
    MAIL_SERVER = ""
