"""A command-only project. Laravel owns the database schema and HTTP authentication."""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
# No HTTP sessions, cookies, or signed data are shared across processes.
SECRET_KEY = secrets.token_urlsafe(64)
DEBUG = False
TIME_ZONE = "UTC"
USE_TZ = True
INSTALLED_APPS = ["overdue"]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
options = {
    "charset": "utf8mb4",
    "init_command": "SET time_zone = '+00:00'",
    "connect_timeout": 10,
    "read_timeout": 30,
    "write_timeout": 30,
}
if os.environ.get("MYSQL_ATTR_SSL_CA"):
    options["ssl"] = {"ca": os.environ["MYSQL_ATTR_SSL_CA"], "check_hostname": True}

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("DB_PORT", "3306"),
        "NAME": os.environ.get("DB_DATABASE", "tasklane"),
        "USER": os.environ.get("DB_USERNAME", "task_worker"),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "OPTIONS": options,
    }
}
