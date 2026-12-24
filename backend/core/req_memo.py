"""speed4252 — a request-scoped memo for READ-ONLY views.

Inside `with scope():` (one GET that changes nothing the memoized helpers
read), `memo(key, fn)` runs `fn` once per key and hands every caller its own
deep copy of the answer, so no caller can see another caller's edits.
Outside a scope `memo` simply calls `fn` — writers and every other caller
behave exactly as before.

Used for answers that one GET used to compute several times over, e.g. a
guardian's children list (safe-plans: is_guardian + the schools list + the
children list each rebuilt it) or the nickname one user sees for another.
"""
import contextvars
import copy

_MEMO = contextvars.ContextVar("speed4252_req_memo", default=None)


class scope:
    def __enter__(self):
        self._tok = _MEMO.set({})
        return self

    def __exit__(self, *exc):
        _MEMO.reset(self._tok)
        return False


def active():
    return _MEMO.get() is not None


def memo(key, fn):
    m = _MEMO.get()
    if m is None:
        return fn()
    if key not in m:
        m[key] = fn()
    return copy.deepcopy(m[key])


def prime(key, value):
    """speed359: pre-fill one answer (read for many keys in ONE query by the
    caller) — only inside a scope, and never over an answer already there."""
    m = _MEMO.get()
    if m is not None and key not in m:
        m[key] = value
