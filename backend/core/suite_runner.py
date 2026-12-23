"""Test runner for the shared suite (settings_test.TEST_RUNNER).

flaky-antitheft (23 Dec): process-level state outlives a test's rolled-back
DB rows. Under `--parallel` the classes that share a worker change from run
to run, so a test that left state behind made a different, unrelated test
fail each time. Two such stores are reset before AND after every test:

  * the feature-flag cache (core/feature_flags.py, 30 s per process): a test
    that switched a flag on kept it "on" for the next tests of that worker
    after its FeatureFlag rows were rolled back;
  * the Django cache (local memory in tests): rate-limit counters, locks and
    memo keys built from user / row ids, which restart at 1 in every test.

Product code is unchanged; this only runs under the test runner.
"""
from django.test.runner import DiscoverRunner, ParallelTestSuite


def reset_process_state():
    try:
        from core import feature_flags
        feature_flags.invalidate()
    except Exception:
        pass
    try:
        from django.core.cache import caches
        for c in caches.all():
            c.clear()
    except Exception:
        pass


def install_per_test_reset():
    """Wrap SimpleTestCase._setup_and_call (every Django test, incl.
    TestCase / APITestCase) so each test starts and ends clean."""
    from django.test import SimpleTestCase
    if getattr(SimpleTestCase, "_assisto_reset_installed", False):
        return
    orig = SimpleTestCase._setup_and_call

    def _setup_and_call(self, result, debug=False):
        reset_process_state()
        try:
            return orig(self, result, debug)
        finally:
            reset_process_state()

    SimpleTestCase._setup_and_call = _setup_and_call
    SimpleTestCase._assisto_reset_installed = True


def _worker_setup(*args):
    # spawn start method: a worker imports everything afresh (fork inherits
    # the patch installed in the main process).
    install_per_test_reset()


class _ParallelSuite(ParallelTestSuite):
    process_setup = _worker_setup


class AssistoTestRunner(DiscoverRunner):
    parallel_test_suite = _ParallelSuite

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        install_per_test_reset()
