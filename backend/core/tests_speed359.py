"""speed359 — characterization + SQL ceilings for the main endpoints of board
rows 3 (voice / video calls), 19 ("Hey Assisto" wake word), 29 (mock
interview), 47 (floating chat bubble) and 59 (kids' watch + child emergency
audio).

A speed change must not change ONE byte of what these endpoints return, nor
what they write. For seeded users (no real user data) on a frozen clock this
test records, per call:

  * the HTTP status and the raw response bytes;
  * the DB side effects that matter for the call;
  * the SQL count of the call (ceiling: QUERIES below; QUERIES_BEFORE = the
    unchanged code, kept for the record).

Goldens: core/test_goldens/speed359/snapshots.json. With the file absent
(or SPEED359_WRITE=1) every snapshot is printed to the log as
`SPEED359-GOLDEN <name> <i>/<n> <chunk>` (base64 of zlib JSON) — recorded
ONLY on the unchanged code (CI run of the characterization commit).
"""
import base64
import json
import os
import time
import zlib
from datetime import datetime, timedelta, timezone as dt_tz
from pathlib import Path
from unittest import mock

from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from core import feature_flags as FF
from core.models import (CircleGroup, CircleGroupMember, CircleMember, FeatureFlag,
                         KidAudioConsent, KidAudioSession, KidsVoiceNote, KidsWatch,
                         PaCollectionItem, SchoolPlan, User, VehicleTracker)

V = "/api/v1"
GOLDEN = Path(__file__).resolve().parent / "test_goldens" / "speed359" / "snapshots.json"
WRITE = os.environ.get("SPEED359_WRITE") == "1" or not GOLDEN.exists()
T0 = datetime(2026, 12, 23, 6, 0, 0, tzinfo=dt_tz.utc)

# SQL per call on the UNCHANGED code (characterization run: checks 51440709948,
# branch ci/speed-3-59-base = origin/main aa47e5736 + this test only)
QUERIES_BEFORE = {
    "row03_calls": {"calls_log": 3, "calls_log_en": 3, "cancel": 23, "incoming_before": 6, "incoming_callee": 6, "place_video": 6, "place_voice": 31, "place_voice_again": 14, "rtc_turn": 0, "status_callee": 3, "status_caller": 2},
    "row19_wake": {"voice_config_bn": 0, "voice_config_en": 0},
    "row29_interview": {"feedback_bn": 0, "feedback_en": 0, "role_bank": 0, "roles_bn": 0, "sessions": 1, "sessions_en": 1},
    "row47_bubble": {"group": 8, "group_peer": 8, "me": 1, "me_en": 1, "members_1": 24, "members_2": 24},
    "row59_kids": {"chips_aunt": 3, "chips_mom": 9, "config_aunt": 2, "config_mom": 2, "ka_config_mom": 11, "ka_config_rina": 3, "ka_config_tomal": 3, "ka_log_mom": 13, "ka_log_mom_en": 13, "ka_log_rina": 13, "ka_log_tomal": 1, "plans_aunt": 10, "plans_mom": 8, "voice_aunt": 3, "voice_mom": 2, "voice_mom_w2": 2, "watches_aunt": 5, "watches_mom": 11},
}
# ceilings after speed359 (measured on the new code, checks 51443662101;
# a ceiling is never raised — a speed fix only ever lowers it)
QUERIES = {
    "row03_calls": {"calls_log": 3, "calls_log_en": 3, "cancel": 23, "incoming_before": 6, "incoming_callee": 6, "place_video": 4, "place_voice": 23, "place_voice_again": 12, "rtc_turn": 0, "status_callee": 3, "status_caller": 2},
    "row19_wake": {"voice_config_bn": 0, "voice_config_en": 0},
    "row29_interview": {"feedback_bn": 0, "feedback_en": 0, "role_bank": 0, "roles_bn": 0, "sessions": 1, "sessions_en": 1},
    "row47_bubble": {"group": 8, "group_peer": 8, "me": 1, "me_en": 1, "members_1": 8, "members_2": 8},
    "row59_kids": {"chips_aunt": 3, "chips_mom": 6, "config_aunt": 2, "config_mom": 2, "ka_config_mom": 7, "ka_config_rina": 3, "ka_config_tomal": 3, "ka_log_mom": 3, "ka_log_mom_en": 3, "ka_log_rina": 3, "ka_log_tomal": 1, "plans_aunt": 6, "plans_mom": 6, "voice_aunt": 3, "voice_mom": 2, "voice_mom_w2": 2, "watches_aunt": 5, "watches_mom": 8},
}


class _Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def _flag(key):
    FeatureFlag.objects.update_or_create(key=key, defaults={
        "enabled_all": True, "enabled_play": True, "rollout_pct": 100})


class Speed359Tests(TestCase):
    maxDiff = None

    def setUp(self):
        cache.clear()
        self.clock = _Clock(T0)
        p = mock.patch("django.utils.timezone.now", side_effect=lambda: self.clock())
        p.start()
        self.addCleanup(p.stop)
        for target in ("core.push.push_to_user", "core.push.safe_push"):
            q = mock.patch(target, return_value=1)
            q.start()
            self.addCleanup(q.stop)
        from core import billing
        billing.get_config()          # the pricing row exists before any call
        FF.ensure_seeded()
        for key in ("kids_watch", "child_emergency_audio", "career_plus", "safe_journey"):
            _flag(key)
        FF.invalidate()
        self.addCleanup(FF.invalidate)
        FF.rows()                     # flag rows warm, like on the live server
        self.n = 0
        self.out = {}
        self.sql = {}
        self.ms = {}   # server time per call (in-process, sqlite; log only)

    # ------------------------------------------------------------ helpers
    def tick(self, minutes=1):
        self.clock.t = self.clock.t + timedelta(minutes=minutes)

    def user(self, name, **kw):
        self.n += 1
        u = User.objects.create_user(name=name, phone="0171359%04d" % self.n,
                                     password="pw12345!", **kw)
        User.objects.filter(pk=u.pk).update(date_joined=T0 - timedelta(days=100 + self.n))
        return User.objects.get(pk=u.pk)

    def api(self, u, lang="bn"):
        c = APIClient()
        if u is not None:
            c.force_authenticate(u)
        c.credentials(HTTP_ACCEPT_LANGUAGE=lang)
        return c

    def pair(self, a, b, rel_ab="friend", rel_ba="friend", **kw):
        ab = CircleMember.objects.create(user=a, peer_user=b, name=b.name, state="accepted",
                                         relation=rel_ab, phone=b.phone,
                                         connected_at=T0 - timedelta(days=30), **kw)
        ba = CircleMember.objects.create(user=b, peer_user=a, name=a.name, state="accepted",
                                         relation=rel_ba, direction="incoming", phone=a.phone,
                                         connected_at=T0 - timedelta(days=30))
        return ab, ba

    def call(self, key, client, method, path, data=None):
        t0 = time.perf_counter()
        with CaptureQueriesContext(connection) as ctx:
            if method == "GET":
                r = client.get(path)
            else:
                r = client.post(path, data or {}, format="json")
        self.ms[key] = round((time.perf_counter() - t0) * 1000, 1)
        body = r.content.decode("utf-8", "replace")
        self.out[key] = {"status": r.status_code, "body": body}
        self.sql[key] = [q["sql"][:300] for q in ctx.captured_queries]
        return r

    def bench(self, name, key, client, path, n=7):
        """Median server time of a steady-state, read-only GET (log only)."""
        xs = []
        for _ in range(n):
            t0 = time.perf_counter()
            r = client.get(path)
            xs.append((time.perf_counter() - t0) * 1000)
            self.assertLess(r.status_code, 500)
        xs.sort()
        print("SPEED359-BENCH %s %s %.1f" % (name, key, xs[n // 2]))

    def finish(self, name, side=None):
        counts = {k: len(v) for k, v in self.sql.items()}
        print("\nSPEED359-QUERIES %s %s" % (name, json.dumps(counts, sort_keys=True)))
        print("SPEED359-MS %s %s" % (name, json.dumps(self.ms, sort_keys=True)))
        # the SQL itself, to find N+1s / repeated reads (CI log only)
        for k, qs in sorted(self.sql.items()):
            for i, q in enumerate(qs):
                print("SPEED359-SQL %s %s %02d %s" % (name, k, i, q.replace("\n", " ")))
        snap = {"calls": self.out, "side": json.loads(json.dumps(side or {}))}
        if WRITE:
            raw = base64.b64encode(zlib.compress(json.dumps(
                snap, sort_keys=True, ensure_ascii=False).encode("utf-8"), 9)).decode()
            parts = [raw[i:i + 3000] for i in range(0, len(raw), 3000)]
            for i, p in enumerate(parts):
                print("SPEED359-GOLDEN %s %d/%d %s" % (name, i + 1, len(parts), p))
            return
        gold = json.loads(GOLDEN.read_text(encoding="utf-8"))[name]
        self.assertEqual(sorted(snap["calls"]), sorted(gold["calls"]), name)
        for k in snap["calls"]:
            self.assertEqual(snap["calls"][k], gold["calls"][k], "%s %s" % (name, k))
        self.assertEqual(snap["side"], gold["side"], "%s side effects" % name)
        for k, ceiling in (QUERIES.get(name) or {}).items():
            self.assertLessEqual(counts[k], ceiling, "%s %s SQL %d > %d\n%s" % (
                name, k, counts[k], ceiling, "\n".join(self.sql[k])))

    # ------------------------------------------------------ row 3: 1:1 calls
    def test_row03_calls(self):
        a = self.user("Caller Rahim")
        b = self.user("Callee Karim")
        c = self.user("Friend Sumi")
        ab, _ = self.pair(a, b, "brother", "brother")
        ac, _ = self.pair(a, c)
        ca = self.api(a)
        self.call("rtc_turn", ca, "GET", V + "/rtc/turn")
        self.tick()
        # the callee's app is open (it polled for calls a moment ago) -> RINGS
        self.call("incoming_before", self.api(b), "GET", V + "/circle/calls/incoming")
        r = self.call("place_voice", ca, "POST", V + "/circle/%d/call" % ab.pk,
                      {"kind": "voice", "client_call_id": "spd359-voice-1"})
        cid = (r.json() or {}).get("call_id")
        self.call("place_voice_again", ca, "POST", V + "/circle/%d/call" % ab.pk,
                  {"kind": "voice", "client_call_id": "spd359-voice-1"})
        if cid:
            self.call("status_caller", ca, "GET", V + "/circle/calls/%d" % cid)
            self.call("status_callee", self.api(b), "GET", V + "/circle/calls/%d" % cid)
            self.call("incoming_callee", self.api(b), "GET", V + "/circle/calls/incoming")
            self.tick()
            self.call("cancel", ca, "POST", V + "/circle/calls/%d/event" % cid,
                      {"event": "cancel"})
        self.tick()
        self.call("place_video", ca, "POST", V + "/circle/%d/call" % ac.pk,
                  {"kind": "video", "client_call_id": "spd359-video-1"})
        self.tick()
        self.call("calls_log", ca, "GET", V + "/circle/calls")
        self.call("calls_log_en", self.api(a, "en"), "GET", V + "/circle/calls")
        self.bench("row03_calls", "rtc_turn", ca, V + "/rtc/turn")
        self.bench("row03_calls", "calls_log", ca, V + "/circle/calls")
        from core.models import CallRecord
        side = {"calls": list(CallRecord.objects.order_by("id").values_list(
            "kind", "state", "duration_sec"))}
        self.finish("row03_calls", side=side)

    # ------------------------------------------------- row 19: wake word config
    def test_row19_wake(self):
        u = self.user("Wake Nadia")
        self.call("voice_config_bn", self.api(u), "GET", V + "/voice/config")
        self.call("voice_config_en", self.api(u, "en"), "GET", V + "/voice/config")
        self.bench("row19_wake", "voice_config", self.api(u), V + "/voice/config")
        self.finish("row19_wake")

    # ------------------------------------------------- row 29: mock interview
    def test_row29_interview(self):
        u = self.user("Job Seeker Rafi")
        cats = ["general", "bank", "it", "sales", "govt"]
        for i in range(30):
            self.tick()
            PaCollectionItem.objects.create(user=u, collection="interview/sessions", data={
                "category": cats[i % 5], "question_id": "q%d" % (i % 12),
                "answer": "Answer %d: আমি দলে কাজ করতে পারি, সময়মতো কাজ শেষ করি।" % i,
                "level": ["short", "ok", "strong"][i % 3], "words": 10 + i,
                "coverage": round((i % 10) / 10, 1), "self_score": 1 + i % 5,
                "date": "2026-12-%02d" % (1 + i % 22)})
        c = self.api(u)
        self.call("sessions", c, "GET", V + "/interview/sessions/")
        self.call("sessions_en", self.api(u, "en"), "GET", V + "/interview/sessions/")
        self.call("roles_bn", c, "GET", V + "/career/interview/roles?lang=bn")
        self.call("role_bank", c, "GET", V + "/career/interview/roles/govt_viva?lang=bn")
        self.call("feedback_bn", c, "POST", V + "/career/interview/feedback",
                  {"qid": "bk1", "answer": "আমি গ্রাহকদের সেবা দিতে চাই, ব্যাংকে তিন বছর কাজ করেছি।",
                   "lang": "bn"})
        self.call("feedback_en", self.api(u, "en"), "POST", V + "/career/interview/feedback",
                  {"qid": "it2", "answer": "I reproduce it, read the log, fix and test.",
                   "lang": "en"})
        self.bench("row29_interview", "sessions", c, V + "/interview/sessions/")
        self.finish("row29_interview")

    # ------------------------------------------------- row 47: chat bubble open
    def test_row47_bubble(self):
        a = self.user("Bubble Owner Lima")
        peers = [self.user("Peer %d" % i) for i in range(6)]
        edges = []
        rel = ["mother", "brother", "friend", "colleague", "sister", "friend"]
        for i, p in enumerate(peers):
            ab, _ = self.pair(a, p, rel[i], "friend", pinned=(i == 1),
                              public_key="cGsl%04d" % i, key_id="k%d" % i, scheme="x25519")
            edges.append(ab)
        CircleMember.objects.create(user=a, name="Pending Phone", phone="01711112222",
                                    state="pending")
        g = CircleGroup.objects.create(creator=a, name="Family group", description="all of us")
        CircleGroupMember.objects.create(group=g, member=a, role="admin")
        for p in peers[:4]:
            self.tick()
            CircleGroupMember.objects.create(group=g, member=p)
        c = self.api(a)
        self.call("me", c, "GET", V + "/me")
        self.call("me_en", self.api(a, "en"), "GET", V + "/me")
        self.call("members_1", c, "GET", V + "/circle/members")
        self.call("members_2", c, "GET", V + "/circle/members")
        self.call("group", c, "GET", V + "/circle/groups/%d" % g.pk)
        self.call("group_peer", self.api(peers[0], "en"), "GET", V + "/circle/groups/%d" % g.pk)
        self.bench("row47_bubble", "me", c, V + "/me")
        self.bench("row47_bubble", "members", c, V + "/circle/members")
        self.bench("row47_bubble", "group", c, V + "/circle/groups/%d" % g.pk)
        self.finish("row47_bubble")

    # ---------------------------------- row 59: kids' watch + child emergency audio
    def test_row59_kids(self):
        mom = self.user("Mom Ayesha")
        rina = self.user("Rina")
        tomal = self.user("Tomal")
        aunt = self.user("Aunt Shila")
        self.pair(mom, rina, "child", "mother")
        self.pair(mom, tomal, "child", "mother")
        self.pair(mom, aunt, "sister", "sister")
        w1 = KidsWatch.objects.create(owner=mom, child_user=rina, child_name="Rina",
                                      imei="8800003591", state="paired", guardian_ids=[aunt.id],
                                      sos_numbers=[mom.phone], sim_phone="01811000359",
                                      paired_at=T0 - timedelta(days=20),
                                      last_seen_at=T0 - timedelta(minutes=4),
                                      last_fix_at=T0 - timedelta(minutes=5),
                                      last_lat=23.78, last_lng=90.41, battery=64)
        w2 = KidsWatch.objects.create(owner=mom, child_user=tomal, child_name="Tomal",
                                      imei="8800003592", state="paired", guardian_ids=[],
                                      paired_at=T0 - timedelta(days=3))
        SchoolPlan.objects.create(owner=mom, child_user=rina, child_name="Rina", watch=w1,
                                  watcher_ids=[aunt.id], accepted_at=T0 - timedelta(days=9))
        SchoolPlan.objects.create(owner=mom, child_user=tomal, child_name="Tomal",
                                  watcher_ids=[aunt.id], accepted_at=T0 - timedelta(days=2))
        for i in range(2):
            VehicleTracker.objects.create(owner=mom, kind="chip", imei="8611003590%d" % i,
                                          name="Bag %d" % i, state="paired",
                                          child_name=["Rina", "Tomal"][i],
                                          child_user=[rina, tomal][i],
                                          paired_at=T0 - timedelta(days=5),
                                          last_seen_at=T0 - timedelta(hours=1 + i),
                                          battery_pct=80 - i)
        for i in range(12):
            KidsVoiceNote.objects.create(watch=w1, direction="up" if i % 2 else "down",
                                         sender=None if i % 2 else mom, size=2000 + i,
                                         duration_s=3.0 + i, at=T0 - timedelta(hours=i),
                                         expires_at=T0 + timedelta(days=7),
                                         heard_by=[mom.id] if i % 3 else [])
        consent = KidAudioConsent.objects.create(guardian=mom, child=rina, birth_year=2015,
                                                 parent_ok_at=T0 - timedelta(days=6),
                                                 child_ok_at=T0 - timedelta(days=5),
                                                 watch=w1, watch_phone="01811000359")
        KidAudioConsent.objects.create(guardian=mom, child=tomal, birth_year=2017,
                                       parent_ok_at=T0 - timedelta(days=1))
        sts = ["ended", "refused", "missed", "ended", "dialled", "ended"]
        for i, st in enumerate(sts):
            self.tick()
            KidAudioSession.objects.create(
                consent=consent, guardian=mom, child=rina, status=st,
                channel="watch" if st == "dialled" else "phone",
                reason="no_emergency" if st == "refused" else "",
                emergency_kind="sos" if st != "refused" else "",
                started_at=(T0 - timedelta(days=i, minutes=3)) if st == "ended" else None,
                ended_at=(T0 - timedelta(days=i)) if st == "ended" else None,
                ended_by="guardian" if st == "ended" else "")
        self.tick()
        for who, u in (("mom", mom), ("aunt", aunt)):
            c = self.api(u, "en" if who == "aunt" else "bn")
            self.call("watches_" + who, c, "GET", V + "/kids-watch/watches")
            self.call("plans_" + who, c, "GET", V + "/school-mode/plans")
            self.call("config_" + who, c, "GET", V + "/kids-watch/config")
            self.call("chips_" + who, c, "GET", V + "/kids-watch/chips")
        cm = self.api(mom)
        self.call("voice_mom", cm, "GET", V + "/kids-watch/watches/%d/voice" % w1.pk)
        self.call("voice_mom_w2", cm, "GET", V + "/kids-watch/watches/%d/voice" % w2.pk)
        self.call("voice_aunt", self.api(aunt), "GET", V + "/kids-watch/watches/%d/voice" % w1.pk)
        for who, u in (("mom", mom), ("rina", rina), ("tomal", tomal)):
            c = self.api(u)
            self.call("ka_config_" + who, c, "GET", V + "/kid-audio/config")
            self.call("ka_log_" + who, c, "GET", V + "/kid-audio/log")
        self.call("ka_log_mom_en", self.api(mom, "en"), "GET", V + "/kid-audio/log")
        for path, key in (("/kids-watch/watches", "watches"), ("/school-mode/plans", "plans"),
                          ("/kids-watch/chips", "chips"), ("/kid-audio/config", "ka_config"),
                          ("/kid-audio/log", "ka_log"),
                          ("/kids-watch/watches/%d/voice" % w1.pk, "voice")):
            self.bench("row59_kids", key, cm, V + path)
        side = {
            "sessions": list(KidAudioSession.objects.order_by("id").values_list("status", "reason")),
            "watches": list(KidsWatch.objects.order_by("id").values_list("imei", "state")),
            "chips": list(VehicleTracker.objects.order_by("id").values_list("imei", "state")),
        }
        self.finish("row59_kids", side=side)
