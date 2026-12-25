"""
Reality-audit CI settings (m2-reality). Used ONLY by .github/workflows/reality.yml
(and local smoke checks on a throw-away port) to run a disposable Django INSIDE
the CI runner, which the Android emulator reaches at http://10.0.2.2:8700.

Based on settings_test, with:
  * a FILE sqlite DB (the server process and `seed_reality` must share it;
    settings_test's :memory: DB would vanish between commands),
  * DEBUG off (behave like production: real error handlers, no debug pages),
  * ALLOWED_HOSTS incl. 10.0.2.2 (the emulator's alias for the runner host),
  * every paid / external integration forced OFF — no AI key, no FCM service
    account, no TURN secret, no SMTP, no integrations Fernet key — so a CI flow
    can never spend money or reach a third party, even if a secrets file exists
    on the machine (settings.py loads /home/ubuntu/.assisto_secrets.env).

NEVER point this at the live DB: the DB path is a local sqlite file only.
"""
import os

from .settings_test import *  # noqa: F401,F403
from .settings_test import BASE_DIR, REST_FRAMEWORK  # noqa: F401

# Scrub secrets that settings.py's load_dotenv() may have pulled into the env
# (modules such as core/integrations.py and core/push.py read os.environ).
for _k in ("ANTHROPIC_API_KEY", "AI_API_KEY", "FCM_SERVICE_ACCOUNT_FILE",
           "TURN_STATIC_SECRET", "INTEGRATIONS_FERNET_KEY", "OWNER_ALERT_EMAIL", "OPS_DEADMAN_URL",
           "DB_PASSWORD", "ANALYTICS_HMAC_KEY"):
    os.environ.pop(_k, None)

DEBUG = False

# speed-slow3: the live server keeps the Quran verse page's answers (QuranEnc
# texts + pronunciation) in a shared disk copy (settings.QURAN_QE_DISK_DIR);
# settings_test turns it off. perf2gb opts in so its server is like the live
# one (the quran_prepare step and the runserver share this folder).
if os.getenv("ASSISTO_CI_QURAN_DISK"):
    QURAN_QE_DISK_DIR = os.environ["ASSISTO_CI_QURAN_DISK"]

if os.getenv("ASSISTO_CI_PG_NAME"):
    # rt1: reality.yml runs a throw-away Postgres service container (same
    # engine as production). The threaded dev server + two phones polling
    # every 0.5-5 s made the sqlite file fail writes with "database is
    # locked" (run 39859999833: POST /circle/1/call 500, and rt_publish /
    # touch_presence swallow that error, so a call never rang).
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ["ASSISTO_CI_PG_NAME"],
            "USER": os.getenv("ASSISTO_CI_PG_USER", "postgres"),
            "PASSWORD": os.getenv("ASSISTO_CI_PG_PASSWORD", ""),
            "HOST": os.getenv("ASSISTO_CI_PG_HOST", "127.0.0.1"),
            "PORT": os.getenv("ASSISTO_CI_PG_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.getenv("ASSISTO_CI_DB", str(BASE_DIR / "ci_reality.sqlite3")),
            # Local fallback: WAL (readers never block the writer) + IMMEDIATE
            # transactions (no read->write upgrade deadlock, which fails at
            # once with "database is locked" whatever the timeout).
            "OPTIONS": {
                "timeout": 30,
                "transaction_mode": "IMMEDIATE",
                "init_command": "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;",
            },
        }
    }

ALLOWED_HOSTS = ["10.0.2.2", "127.0.0.1", "localhost", "testserver"]
CSRF_TRUSTED_ORIGINS = ["http://10.0.2.2:8700", "http://127.0.0.1:8700"]
ASSISTO_BASE_URL = os.getenv("ASSISTO_CI_BASE_URL", "http://10.0.2.2:8700")

# Paid / external surfaces OFF (honest "needs key" states are what we audit).
AI_API_KEY = ""
AI_ENABLED = False
SMS_ENABLED = False
TURN_STATIC_SECRET = ""
TURN_HOST = "10.0.2.2"
FCM_SERVICE_ACCOUNT_FILE = ""
PUSH_SYNC = True
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
SECRET_KEY = "ci-reality-not-a-secret"
ANALYTICS_HMAC_KEY = ""
MEDIA_ROOT = BASE_DIR / "ci_media"
MEDIA_X_ACCEL = False
APP_LATEST_FILE = str(BASE_DIR / "ci_app_latest.json")  # absent -> "no update"

# Plain HTTP inside the runner (no Caddy in front).
SECURE_PROXY_SSL_HEADER = None
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "WARNING"},
        "django.server": {"handlers": ["console"], "level": "INFO"},
    },
}

# speedproof: per-request server timing + SQL count for the perf run only
# (perf2gb.yml sets ASSISTO_CI_TIMING_LOG; core/ci_timing.py). Outermost, so
# the time covers every other middleware too.
CI_TIMING_LOG = os.getenv("ASSISTO_CI_TIMING_LOG", "")
if CI_TIMING_LOG:
    MIDDLEWARE = ["core.ci_timing.CiTimingMiddleware", *MIDDLEWARE]  # noqa: F405
