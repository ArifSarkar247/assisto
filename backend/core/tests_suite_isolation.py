"""flaky-antitheft (23 Dec): process state never leaks between tests.

Both tests find a clean feature-flag cache and Django cache, then dirty
both. Whatever order they run in (--shuffle, --reverse), the second one
fails if core/suite_runner.py stops resetting between tests.
"""
from django.core.cache import cache
from django.test import TestCase

from core import feature_flags as FF
from core.models import FeatureFlag


class ProcessStateResetTests(TestCase):
    def _clean_then_dirty(self):
        self.assertIsNone(FF._cache["rows"], "feature-flag cache leaked in")
        self.assertIsNone(cache.get("suite-isolation-probe"), "cache leaked in")
        FF.ensure_seeded()
        key = FF.KEYS[0]
        FeatureFlag.objects.filter(key=key).update(enabled_all=True)
        FF.rows()                       # cached while the row is on
        self.assertIsNotNone(FF._cache["rows"])
        cache.set("suite-isolation-probe", 1, 3600)

    def test_first(self):
        self._clean_then_dirty()

    def test_second(self):
        self._clean_then_dirty()
