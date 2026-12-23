from .settings import *  # noqa: F403

# Never run tests against the configured shared database.
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
