"""e2e-51-38 (board row 38): CI-ONLY fake sources for the home Today feed.

Only the HTTP hop (core.world_service._fetch) is replaced; every line between
the source and the phone is the real server code (parsers, shared WorldFeed
cache, freshness / stale rules, the Today assembly, the owner-entered gold /
Bangladesh Bank prices). No real price, weather, news or sports API is ever
called in CI.

  * ExchangeRate-API (currency)  -> the RECORDED core/test_data_p4/er_usd.json,
    stamped "updated now"
  * MET Norway (weather)         -> the RECORDED met_dhaka.json
  * CricketData.org (cricket)    -> one live CI match (Bangla-digit score proof)
  * API-Football (football)      -> one live CI match
  * official RSS feeds           -> the RECORDED Prothom Alo style sample

A source can be made to FAIL (HTTP 503) from a flow:
POST /api/v1/ci-e2e/world-sim {op: down, sources: [fx|weather|cricket|football|news]}
                              {op: up}                     every source works again
                              {op: refresh}                one forced refresh of every source
                              {op: age, slug, minutes}     the last good copy of a feed is N min old
Every fake hop is recorded in the outbox (kind "world").
"""
import json
import threading
from datetime import timedelta
from email.utils import format_datetime
from pathlib import Path

from django.utils import timezone

DATA = Path(__file__).resolve().parent.parent / "core" / "test_data_p4"
SOURCES = ("fx", "weather", "cricket", "football", "news")
_DOWN = set()
_LOCK = threading.Lock()

CRICKET = {"status": "success", "data": [
    {"name": "Bangladesh vs Sri Lanka, 2nd ODI (CI)", "status": "Bangladesh need 47 runs in 38 balls",
     "matchStarted": True, "matchEnded": False,
     "score": [{"inning": "Sri Lanka Inning 1", "r": 251, "w": 8, "o": 50},
               {"inning": "Bangladesh Inning 1", "r": 205, "w": 4, "o": 43.4}]}]}
FOOTBALL = {"errors": [], "response": [
    {"teams": {"home": {"name": "Abahani (CI)"}, "away": {"name": "Mohammedan (CI)"}},
     "goals": {"home": 2, "away": 1},
     "fixture": {"status": {"elapsed": 67, "short": "2H"}},
     "league": {"name": "Bangladesh Premier League (CI)"}}]}


def _kind(url):
    if "open.er-api.com" in url:
        return "fx"
    if "api.met.no" in url:
        return "weather"
    if "cricapi.com" in url:
        return "cricket"
    if "api-sports.io" in url:
        return "football"
    return "news"


def _body(kind):
    now = timezone.now()
    if kind == "fx":
        d = json.loads((DATA / "er_usd.json").read_bytes())
        d["time_last_update_utc"] = format_datetime(now - timedelta(minutes=30), usegmt=True)
        return json.dumps(d).encode()
    if kind == "weather":
        return (DATA / "met_dhaka.json").read_bytes()
    if kind == "cricket":
        return json.dumps(CRICKET).encode()
    if kind == "football":
        return json.dumps(FOOTBALL).encode()
    raw = (DATA / "rss_prothomalo_style.xml").read_text(encoding="utf-8")
    # dated "now" so the 48 h news window keeps the items
    import re
    raw = re.sub(r"<pubDate>[^<]*</pubDate>",
                 "<pubDate>%s</pubDate>" % format_datetime(now - timedelta(minutes=40), usegmt=True), raw)
    return raw.encode("utf-8")


def fake_fetch(method, url, headers=None, body=None, timeout=None):
    from . import fakes
    kind = _kind(url)
    with _LOCK:
        down = kind in _DOWN
    fakes.record("world", source=kind, status=503 if down else 200)
    if down:
        return 503, b"service unavailable (CI)"
    return 200, _body(kind)


def op_down(d):
    srcs = [s for s in (d.get("sources") or []) if s in SOURCES]
    with _LOCK:
        _DOWN.update(srcs)
        return {"down": sorted(_DOWN)}


def op_up(d):
    with _LOCK:
        _DOWN.clear()
    return {"down": []}


def op_refresh(d):
    from core import world_service as W
    out = {"fx": W.refresh_fx(force=True), "weather": W.refresh_weather("dhaka", force=True),
           "news": W.refresh_news(force=True)}
    for k in W.SPORTS:
        out[k] = W.refresh_sports(k, force=True)
    with _LOCK:
        out["down"] = sorted(_DOWN)
    return out


def op_age(d):
    from core.models import WorldFeed
    slug = str(d.get("slug") or "")
    mins = int(d.get("minutes") or 0)
    row = WorldFeed.objects.filter(slug=slug).first()
    if row is None or row.last_ok_at is None:
        raise ValueError("no such feed with data: %s" % slug)
    at = timezone.now() - timedelta(minutes=mins)
    WorldFeed.objects.filter(pk=row.pk).update(last_ok_at=at, fetched_at=timezone.now())
    return {"slug": slug, "last_ok_at": at.isoformat()}


OPS = {"down": op_down, "up": op_up, "refresh": op_refresh, "age": op_age}


def install():
    from core import world_service
    world_service._fetch = fake_fetch
