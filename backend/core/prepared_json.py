"""speed (board row 31, perfmem 22 Dec): big read-only JSON answers (the Quran
reader's whole-surah meaning + pronunciation, ~0.3-1.6 MB for Al-Baqarah)
rendered ONCE per worker and kept gzip-compressed.

  * same bytes as DRF's JSONRenderer would write (the renderer itself makes
    them), so the decoded answer never changes;
  * gzip on the wire when the client sends Accept-Encoding: gzip (the app's
    dart:io client always does; nginx here compresses only text/html and
    never proxied answers, so this JSON went out raw before);
  * a repeat request skips JSON rendering entirely (no pickle round trip of
    the surah from the cache either: callers key on small values only).

A byte-budgeted LRU per process; nothing here is user-specific — callers
key only on public, versioned content.
"""
import gzip
import re
import threading
import time
from collections import OrderedDict

from django.http import HttpResponse
from django.utils.cache import patch_vary_headers
from rest_framework.renderers import JSONRenderer

BUDGET_BYTES = 8 * 1024 * 1024   # compressed bytes kept per worker
_GZ_OK = re.compile(r"\bgzip\b")

_lock = threading.Lock()
_lru = OrderedDict()            # key -> (expires at, gzip bytes)
_size = 0


def clear():
    global _size
    with _lock:
        _lru.clear()
        _size = 0


def _get(key):
    global _size
    with _lock:
        e = _lru.get(key)
        if e is None:
            return None
        if e[0] <= time.monotonic():
            del _lru[key]
            _size -= len(e[1])
            return None
        _lru.move_to_end(key)
        return e[1]


def _put(key, gz, ttl):
    global _size
    with _lock:
        old = _lru.pop(key, None)
        if old is not None:
            _size -= len(old[1])
        if len(gz) > BUDGET_BYTES:
            return
        _lru[key] = (time.monotonic() + ttl, gz)
        _size += len(gz)
        while _size > BUDGET_BYTES and _lru:
            _, ev = _lru.popitem(last=False)
            _size -= len(ev[1])


def render(body):
    """The exact bytes DRF's default JSON renderer writes for `body`."""
    return JSONRenderer().render(body)


def respond(request, key, build, ttl, headers=None, refresh=False):
    """HttpResponse for the JSON of `build()` (called only on a miss, or
    always with refresh=True), from the per-worker gzip copy under `key`,
    kept at most `ttl` seconds."""
    gz = None if refresh else _get(key)
    if gz is None:
        gz = gzip.compress(render(build()), compresslevel=6, mtime=0)
        _put(key, gz, ttl)
    if _GZ_OK.search(request.META.get("HTTP_ACCEPT_ENCODING", "")):
        resp = HttpResponse(gz, content_type="application/json")
        resp["Content-Encoding"] = "gzip"
    else:
        resp = HttpResponse(gzip.decompress(gz), content_type="application/json")
    patch_vary_headers(resp, ("Accept-Encoding",))
    for k, v in (headers or {}).items():
        resp[k] = v
    return resp
