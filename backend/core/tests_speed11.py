"""rows-3-11 — speed of the endpoints behind board row 11 (anti-theft & lost
phone): SQL ceilings + "the answer is the same" checks. Made-up data only.

Before the fix (pre-branch run named in owner_actions/ROWS_3_11_BN.md):

  * GET security/engine/watching ("phones I watch") loaded EVERY enabled
    anti-theft engine in the country and ran the full who-may-see check on
    each (2+ queries per engine): its SQL grew with other people's phones;
  * GET security/engine/state (the Always-on protection screen) worked out
    the alert list and the nominee count twice and read each trusted
    contact's account one by one: its SQL grew with the number of contacts.

The answers are checked against the same helpers the old code used, so a
speed change cannot change what the screen shows. Each call's SQL count is
printed as `SPEED11 <name> <n>` and held under a ceiling (a ceiling is
never raised).
"""
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from core import views_antitheft as atv
from core.models import (AntiTheftEngine, AntiTheftEvent, CircleMember, Nominee,
                         PhoneHeartbeat, ProtectedPhone, User)

V = "/api/v1"
# SQL per call on the code BEFORE the fix (pre-branch checks 51625376909):
# watching 28 with 3 other protected phones -> 78 with 29; state 19 with one
# trusted contact -> 27 with five; lost_phone 5; timeline 4.
QUERIES_BEFORE = {"watching": 78, "state": 27, "lost_phone": 5, "timeline": 4}
# ceilings after rows-3-11 (checks 51625390376) — never raised
CEILING = {"watching": 20, "state": 9, "lost_phone": 5, "timeline": 4}


def mk(i, name=None):
    return User.objects.create_user(name=name or "Perf User %d" % i,
                                    phone="0171900%04d" % i, password="pw12345!")


class _Base(TestCase):
    def setUp(self):
        self.me = mk(1, "Watcher Me")
        self.n = 100

    def client_for(self, u):
        c = APIClient()
        c.force_authenticate(u)
        return c

    def sql(self, name, client, path):
        with CaptureQueriesContext(connection) as ctx:
            r = client.get(path)
        self.assertEqual(r.status_code, 200, r.content[:300])
        n = len(ctx.captured_queries)
        print("SPEED11 %s %d" % (name, n))
        return r, n

    def owner_with_engine(self, edge_to=None, phone_only=False, enabled=True,
                          nominee=False):
        self.n += 1
        owner = mk(self.n)
        phone = ProtectedPhone.objects.create(owner=owner, model_name="Phone %d" % self.n)
        ids = []
        if edge_to is not None:
            m = CircleMember.objects.create(
                user=owner, peer_user=None if phone_only else edge_to,
                phone=edge_to.phone, name="Helper", state="accepted")
            ids = [m.id]
        AntiTheftEngine.objects.create(phone=phone, enabled=enabled,
                                       enabled_at=timezone.now(),
                                       alert_member_ids=ids, alert_nominee=nominee)
        return phone


class WatchingListTests(_Base):
    def old_answer(self, me):
        """The old algorithm: every enabled engine, the full check on each."""
        ids = set()
        for p in ProtectedPhone.objects.filter(
                family_approver__peer_user=me, family_approver__state="accepted"):
            if p.owner_id != me.id and atv.can_view(p, me):
                ids.add(p.id)
        for eng in AntiTheftEngine.objects.filter(enabled=True).select_related("phone"):
            if eng.phone.owner_id != me.id and atv.can_view(eng.phone, me):
                ids.add(eng.phone_id)
        return ids

    def test_watch_list_does_not_scan_other_peoples_phones(self):
        mine = {self.owner_with_engine(edge_to=self.me).id,
                self.owner_with_engine(edge_to=self.me, phone_only=True).id}
        # a nominee who uses Assisto: alerted when the owner switched it on
        p_nom = self.owner_with_engine(nominee=True)
        Nominee.objects.create(user=p_nom.owner, name="Me", contact=self.me.phone)
        mine.add(p_nom.id)
        for _ in range(3):
            self.owner_with_engine()
        c = self.client_for(self.me)
        r1, q1 = self.sql("watching_3_others", c, V + "/security/engine/watching")
        for _ in range(25):
            self.owner_with_engine()
        self.owner_with_engine(edge_to=self.me, enabled=False)   # protection off
        r2, q2 = self.sql("watching", c, V + "/security/engine/watching")
        got = {w["phone_id"] for w in r2.data["watching"]}
        self.assertEqual(got, mine)
        self.assertEqual(got, self.old_answer(self.me))
        self.assertEqual(r1.data, r2.data)
        self.assertEqual(q2, q1, "SQL grew with other people's phones")
        self.assertLessEqual(q2, CEILING["watching"])


class EngineStateTests(_Base):
    def setUp(self):
        super().setUp()
        self.phone = ProtectedPhone.objects.create(owner=self.me, model_name="Mine")
        self.eng = AntiTheftEngine.objects.create(phone=self.phone, alert_nominee=True)
        Nominee.objects.create(user=self.me, name="Nom", contact="01719009999")
        mk(9999, "Nominee With App")

    def contacts(self, k):
        ids = []
        for i in range(k):
            u = mk(500 + len(self.eng.alert_member_ids or []) + i)
            ids.append(CircleMember.objects.create(
                user=self.me, peer_user=u, phone=u.phone, name="C%d" % i,
                state="accepted").id)
        self.eng.alert_member_ids = list(self.eng.alert_member_ids or []) + ids
        self.eng.save(update_fields=["alert_member_ids"])

    def check_same(self, d):
        self.assertEqual(d["trusted_contacts"], len(atv.trusted_contacts(self.phone)))
        self.assertEqual(d["needs_trusted_contact"], not atv.trusted_contacts(self.phone))
        self.assertEqual(d["alert_members"],
                         [atv._member_brief(m) for m in atv.approved_members(self.phone)])
        self.assertEqual((d["nominees_saved"], d["nominees_reachable"]),
                         atv.nominee_count(self.me))

    def test_state_reads_do_not_grow_with_trusted_contacts(self):
        c = self.client_for(self.me)
        self.contacts(1)
        r1, q1 = self.sql("state_1_contact", c, V + "/security/engine/state")
        self.check_same(r1.data)
        self.contacts(4)
        r2, q2 = self.sql("state", c, V + "/security/engine/state")
        self.check_same(r2.data)
        self.assertEqual(r2.data["trusted_contacts"], 5)
        self.assertEqual((r2.data["nominees_saved"], r2.data["nominees_reachable"]), (1, 1))
        self.assertEqual(q2, q1, "SQL grew with the number of trusted contacts")
        self.assertLessEqual(q2, CEILING["state"])


class LostPhoneScreensTests(_Base):
    def test_my_lost_phone_and_timeline_ceilings(self):
        phone = ProtectedPhone.objects.create(owner=self.me, model_name="Mine",
                                              imei1="350000000000017")
        AntiTheftEngine.objects.create(phone=phone)
        now = timezone.now()
        for i in range(60):
            PhoneHeartbeat.objects.create(phone=phone, lat=23.7 + i / 1000, lng=90.4)
            AntiTheftEvent.objects.create(
                phone=phone, client_id="e%d" % i, kind="low_battery",
                at=now - timezone.timedelta(minutes=i), alerted=True, recipients=1)
        c = self.client_for(self.me)
        self.sql("lost_phone_first", c, V + "/security/lost-phone")
        r, q = self.sql("lost_phone", c, V + "/security/lost-phone")
        self.assertEqual(len(r.data["trail"]), 50)
        self.assertLessEqual(q, CEILING["lost_phone"])
        r, q = self.sql("timeline", c, V + "/security/engine/timeline")
        self.assertEqual(len(r.data["events"]), 60)
        self.assertLessEqual(q, CEILING["timeline"])
