"""
Test settings — in-memory SQLite so the suite never touches the shared
Postgres (no CREATEDB needed, no risk to the live server). All models use
only JSONField, which SQLite supports.
"""
from .settings import *  # noqa: F401,F403
import os as _os  # noqa: E402

# publicurl: tests keep the old local base (tests pin the public one with
# override_settings) and never run the production public-URL guard.
ASSISTO_BASE_URL = _os.getenv("ASSISTO_BASE_URL", "http://127.0.0.1:8700")
PUBLIC_URL_GUARD = False

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Fast, deterministic password hashing for tests.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Neutralise DRF's global anon/user rate-throttling in tests. The throttle cache
# persists across the whole test process, so accumulated request counts across
# hundreds of tests (order-dependent) can spuriously 429 an unrelated test. We
# keep the SCOPE KEYS defined (a few views use the 'reset' ScopedRateThrottle and
# require a rate to exist) but raise every rate so high nothing throttles in a
# test run. Product throttling is unchanged in real settings; feature-specific
# rate limits enforced in-view (e.g. registry/check 20/hour) still run + tested.
REST_FRAMEWORK = {**REST_FRAMEWORK,  # noqa: F405
                  "DEFAULT_THROTTLE_RATES": {
                      "anon": "1000000/min",
                      "user": "1000000/min",
                      "reset": "1000000/min",
                  }}

# Push (core/push.py): never read the server's real service-account file in
# tests, and run pushes inline (no worker thread touching the in-memory DB).
FCM_SERVICE_ACCOUNT_FILE = ""
PUSH_SYNC = True
BIZAGENT_SYNC = True   # p1: process Meta webhooks inline (no worker thread in tests)

# Django serves signed media itself in tests (prod uses nginx X-Accel).
MEDIA_X_ACCEL = False
CALLS_FREE_TESTING_DEFAULT = False   # dl1: tests exercise the paid plan gate unless a test flips the switch

# md1: E2E media ciphertext goes to a throw-away temp dir in tests.
import tempfile as _tf  # noqa: E402
CIRCLE_BLOB_ROOT = _tf.mkdtemp(prefix="md1_blobs_")
CIRCLE_BLOB_X_ACCEL = False
QURAN_QE_DISK_DIR = ""   # perfmem: no shared disk copy between tests (tests opt in)

# antitheft2: no in-process escalation timer thread in tests (tests call
# views_antitheft.escalate_due directly).
ANTITHEFT_ESCALATE_TIMER = False

# aibar: chat burst limits off in the shared suite (many tests send several
# turns in a row); core/tests_aibar.py turns them on with override_settings.
AI_CHAT_RATE_PER_MIN = 0
AI_CHAT_RATE_PER_HOUR = 0
AGENT_RATE_PER_MIN = 0
AGENT_RATE_PER_HOUR = 0

SHOPBOX_RELEASE_FETCH = False   # cctvtoday: tests never fetch the GitHub release manifest
TRAIN_LIVE_REDIS_URL = ""   # train-engine: tests use the Django cache, never a real Redis

# halaladz: tests never inherit a real shared secret (each test sets its own
# with override_settings) and never reach the real HalalAdz API.
HALALADZ_SHARED_SECRET = ""
HALALADZ_API_BASE = "https://hz.invalid"

# flaky-antitheft: every test starts and ends with a clean feature-flag cache
# and Django cache (process state outlives the rolled-back rows; with
# --parallel the tests sharing a worker change from run to run).
TEST_RUNNER = "core.suite_runner.AssistoTestRunner"

# ops-alerts (24 Dec): tests never probe the live box (API / tracker port /
# real disk) and never ping the owner's Healthchecks.io URL or email him —
# tests opt in with override_settings(OPS_LIVE_PROBES=True) + mocked probes.
OPS_LIVE_PROBES = False
for _k in ("OPS_DEADMAN_URL", "OWNER_ALERT_EMAIL"):
    _os.environ.pop(_k, None)
