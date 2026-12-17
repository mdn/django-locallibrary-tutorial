from .settings import *

# E2E tests must never use DATABASE_URL or the normal application database.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "e2e.sqlite3",
    }
}

# Hosts used by Django's live-server test fixture.
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

DEBUG = True
