"""speed-slow3 (board row 31): the Quran verse page never waits for work the
server can do ahead of time.

Opening a surah's verse page asks GET /quran/pron/<s> (Bangla pronunciation,
rule engine) and GET /quran/meaning/<s> (QuranEnc Bangla + English). On a
server that had not prepared that surah the FIRST reader waited for:

  * the rule engine over the whole surah (Al-Baqarah: ~0.9 s of CPU), again
    after every engine change;
  * QuranEnc: the publisher-version check (once a day) and the surah's text
    (1.3 MB) — two round trips in a row to quranenc.com.

perf2gb s15 measured the result as `quran_ayah_cold` 1.25-1.56 s on the 2 GB
emulator (server 0.92 + 1.12 s of it). This job keeps the shared disk copy
(QURAN_QE_DISK_DIR, the same one the API reads) complete:

  1. the publisher-version check is renewed BEFORE its 24 h run out
     (RENEW_AFTER_S), so no reader pays it;
  2. every surah's text of the two meaning books at the current version
     (kept until the version changes, quran_bilingual.QE_SURA_TTL);
  3. the pronunciation of every surah for the current engine fingerprint.

Bounded: `budget_s` per run (minute_jobs: a few seconds a minute; the first
fill takes a while, then a run is ~342 small file checks and no request).
Nothing here changes what the API answers — it only fills the same caches the
API would fill itself on a miss. Never raises (a QuranEnc outage leaves the
pronunciation part running)."""
import time

MEANING_BOOKS = ("bengali_zakaria", "english_saheeh")
RENEW_AFTER_S = 20 * 3600       # renew the daily version check after 20 h
SURAHS = range(1, 115)


def _ver_age(dc, key):
    """Seconds since the disk copy of this book's version check, or None."""
    try:
        w = dc.get("qv:ver:%s" % key)
        return time.time() - w["at"] if w else None
    except Exception:  # noqa: BLE001 — a broken entry is a miss
        return None


def prepare(budget_s=3.0, http=None, clock=time.monotonic, surahs=None):
    """Fill what is missing, within [budget_s] seconds (None = everything);
    [surahs]: only these (default all 114). Returns counts:
    {"versions", "texts", "pron", "missing", "errors"}."""
    from . import quran_bilingual as QB
    from . import quran_pron as QP

    out = {"versions": 0, "texts": 0, "pron": 0, "missing": 0, "errors": 0}
    todo = tuple(SURAHS if surahs is None else surahs)
    dc = QB._disk()
    if dc is None:          # no shared copy configured: nothing to prepare
        return out
    end = None if budget_s is None else clock() + budget_s

    def time_left():
        return end is None or clock() < end

    # 1 + 2: QuranEnc (both books of the meaning answer)
    qe_ok = True
    for key in MEANING_BOOKS:
        age = _ver_age(dc, key)
        try:
            if age is None or age >= RENEW_AFTER_S:
                if not time_left():
                    out["missing"] += 1
                    continue
                QB.qe_version(key, http=http, fresh=True)
                out["versions"] += 1
            ver = QB.qe_version(key, http=http)
        except QB.SourceError:
            out["errors"] += 1
            qe_ok = False
            break
        for s in todo:
            ck = "qv:qe:%s:%s:%s" % (key, ver["version"], s)
            if QB._disk_has(ck):
                continue
            if not time_left():
                out["missing"] += 1
                continue
            try:
                QB.qe_sura(key, s, http=http)
                out["texts"] += 1
            except QB.SourceError:
                out["errors"] += 1
                qe_ok = False
                break
        if not qe_ok:
            break

    # 3: the pronunciation engine's output per surah (shared disk copy)
    try:
        fp = QP._engine_fingerprint()
    except Exception:  # noqa: BLE001 — the engine file must exist; never break the job
        out["errors"] += 1
        return out
    for s in todo:
        ck = "qp:items:%s:%d" % (fp, s)
        try:
            if dc.has_key(ck):  # noqa: W601 — Django cache API
                continue
        except Exception:  # noqa: BLE001
            pass
        if not time_left():
            out["missing"] += 1
            continue
        try:
            # the uncached function: it writes the disk copy (an entry this
            # process already holds in memory would skip that) and keeps
            # nothing in this process
            QP.surah_items.__wrapped__(s)
            out["pron"] += 1
        except Exception:  # noqa: BLE001 — a bad surah must not stop the rest
            out["errors"] += 1
    return out
