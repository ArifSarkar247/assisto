"""famledger (REMAINING_WORK P1 #13, board row 10): the SHARED family ledger
is a real family ledger, not one person's khata.

  * leaving the family removes access at once (summary, rows, history, add)
  * someone who left keeps their name on old rows and on what they still owe,
    but cannot be put on a NEW spend; the nets still sum to exactly 0
  * offline-safe: the same client_ref twice (a retry after a lost reply) adds
    ONE row / ONE goal gift / ONE settle-up; a repeated delete stays {ok}
  * audit: every member reads who added / removed / settled what (history);
    a removed row is kept (soft delete) and no longer counts
  * a member deleting their account no longer wipes the family or the rows
    they wrote (before: FcFamily.created_by + FamExpense.owner CASCADE)
"""
from core.models import FamExpense, FamGoalGift, FcFamily, FcMembership
from core.tests_fcscreen import V, Base


class FamLedgerBase(Base):
    def setUp(self):
        super().setUp()
        self.fid = self.fam()["families"][0]["id"]       # Rina = admin
        self.join(self.ab, self.cb, self.fid)            # Ammu
        self.join(self.ac, self.cc, self.fid)            # Rafi
        self.ua, self.ub, self.uc = ("u%d" % u.id for u in (self.a, self.b, self.c))

    def add(self, client, payer, total, members, **kw):
        return client.post(f"{V}/family/accounting/expenses", {
            "family": self.fid, "payer": payer, "total_poisha": total,
            "category": "groceries", "mode": "equal", "members": members, **kw},
            format="json")

    def summary(self, client):
        return client.get(f"{V}/family/accounting/summary?family={self.fid}")

    def history(self, client):
        return client.get(f"{V}/family/accounting/history?family={self.fid}")


class AccessTest(FamLedgerBase):
    def test_leaving_removes_access_and_keeps_history_named(self):
        self.assertEqual(self.add(self.cc, "self", 900, ["self", self.ua, self.ub])
                         .status_code, 201)
        r = self.cc.post(f"{V}/family/v3/families/{self.fid}/leave")
        self.assertEqual(r.status_code, 200, r.content)
        for resp in (self.summary(self.cc), self.history(self.cc),
                     self.cc.get(f"{V}/family/accounting/expenses?family={self.fid}"),
                     self.add(self.cc, "self", 100, ["self"])):
            self.assertEqual(resp.status_code, 404)
        # Rina still sees Rafi's spend WITH his name, and what she owes him
        s = self.summary(self.ca).json()
        rafi = [m for m in s["members"] if m["member"] == self.uc][0]
        self.assertTrue(rafi["former"])
        self.assertEqual(rafi["name"], "Rafi")
        self.assertEqual(rafi["outstanding_poisha"], 600)
        self.assertEqual(sum(m["net_poisha"] for m in s["members"]), 0)
        rows = self.ca.get(f"{V}/family/accounting/expenses?family={self.fid}").json()
        self.assertEqual(rows["expenses"][0]["payer_name"], "Rafi")
        self.assertTrue(rows["expenses"][0]["payer_former"])
        # ...but he cannot be put on a NEW spend
        self.assertEqual(self.add(self.ca, "self", 100, ["self", self.uc]).status_code, 400)
        self.assertEqual(self.add(self.ca, self.uc, 100, ["self"]).status_code, 400)
        # she can still record paying him back (debts do not vanish)
        r = self.ca.post(f"{V}/family/accounting/settle",
                         {"family": self.fid, "from": "self", "to": self.uc,
                          "amount_poisha": 300}, format="json")
        self.assertEqual(r.status_code, 200, r.content)

    def test_removed_by_admin_loses_access(self):
        r = self.ca.post(f"{V}/family/v3/families/{self.fid}/remove/{self.b.id}")
        self.assertIn(r.status_code, (200, 204), r.content)
        self.assertEqual(self.summary(self.cb).status_code, 404)
        self.assertEqual(self.history(self.cb).status_code, 404)

    def test_stranger_cannot_read_history_or_goals(self):
        self.assertEqual(self.history(self.cx).status_code, 404)
        self.assertEqual(self.cx.get(f"{V}/family/accounting/goals?family={self.fid}")
                         .status_code, 404)
        self.assertEqual(self.ca.get(f"{V}/family/accounting/history").status_code, 400)


class OfflineRetryTest(FamLedgerBase):
    def test_same_client_ref_adds_one_row(self):
        r1 = self.add(self.cb, "self", 1001, ["self", self.ua], client_ref="ph-b-000001")
        r2 = self.add(self.cb, "self", 1001, ["self", self.ua], client_ref="ph-b-000001")
        self.assertEqual((r1.status_code, r2.status_code), (201, 200))
        self.assertEqual(r1.json()["id"], r2.json()["id"])
        self.assertEqual(FamExpense.objects.filter(family_id=self.fid).count(), 1)
        self.assertEqual(self.summary(self.ca).json()["total_poisha"], 1001)
        # another person's identical ref is a different write
        self.assertEqual(self.add(self.ca, "self", 50, ["self"], client_ref="ph-b-000001")
                         .status_code, 201)
        # the same ref may not be replayed into the personal ledger
        r = self.cb.post(f"{V}/family/accounting/expenses",
                         {"payer": "self", "total_poisha": 5, "members": ["self"],
                          "client_ref": "ph-b-000001"}, format="json")
        self.assertEqual(r.status_code, 400)
        # a junk ref is ignored (no dedupe), never an error
        for _ in range(2):
            self.assertEqual(self.add(self.cb, "self", 7, ["self"], client_ref="x").status_code,
                             201)

    def test_settle_and_goal_gift_retry_once(self):
        self.add(self.ca, "self", 1000, ["self", self.ub])
        body = {"family": self.fid, "from": "self", "to": self.ua,
                "amount_poisha": 500, "client_ref": "settle-b-0001"}
        r1 = self.cb.post(f"{V}/family/accounting/settle", body, format="json")
        r2 = self.cb.post(f"{V}/family/accounting/settle", body, format="json")
        self.assertEqual((r1.status_code, r2.status_code), (200, 200), r2.content)
        self.assertEqual(FamExpense.objects.filter(kind="settlement").count(), 1)
        g = self.cb.post(f"{V}/family/accounting/goals",
                         {"family": self.fid, "name": "Eid", "target_poisha": 10000},
                         format="json").json()
        gift = {"member": "self", "amount_poisha": 2500, "client_ref": "gift-b-00001"}
        for _ in range(2):
            r = self.cb.post(f"{V}/family/accounting/goals/{g['id']}/contribute", gift,
                             format="json")
            self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["collected_poisha"], 2500)
        self.assertEqual(FamGoalGift.objects.count(), 1)

    def test_delete_is_kept_for_audit_and_retry_safe(self):
        eid = self.add(self.cb, "self", 900, ["self", self.uc], note="bazar").json()["id"]
        for _ in range(2):
            r = self.cb.post(f"{V}/family/accounting/expenses/delete",
                             {"family": self.fid, "id": eid}, format="json")
            self.assertEqual(r.status_code, 200, r.content)
        row = FamExpense.objects.get(pk=eid)
        self.assertIsNotNone(row.deleted_at)
        self.assertEqual(row.deleted_by_id, self.b.id)
        self.assertEqual(self.summary(self.ca).json()["total_poisha"], 0)
        self.assertEqual(self.ca.get(f"{V}/family/accounting/expenses?family={self.fid}")
                         .json()["expenses"], [])
        # Rafi cannot delete what Ammu wrote, even after it is gone
        r = self.cc.post(f"{V}/family/accounting/expenses/delete",
                         {"family": self.fid, "id": eid}, format="json")
        self.assertEqual(r.status_code, 403)


class HistoryTest(FamLedgerBase):
    def test_everyone_reads_who_did_what(self):
        eid = self.add(self.cb, "self", 900, ["self", self.uc], note="bazar").json()["id"]
        self.cc.post(f"{V}/family/accounting/settle",
                     {"family": self.fid, "from": "self", "to": self.ub,
                      "amount_poisha": 450}, format="json")
        g = self.ca.post(f"{V}/family/accounting/goals",
                         {"family": self.fid, "name": "School fees", "target_poisha": 5000},
                         format="json").json()
        self.cc.post(f"{V}/family/accounting/goals/{g['id']}/contribute",
                     {"member": "self", "amount_poisha": 1000}, format="json")
        self.ca.post(f"{V}/family/accounting/expenses/delete",
                     {"family": self.fid, "id": eid}, format="json")
        r = self.history(self.cb)
        self.assertEqual(r.status_code, 200, r.content)
        ev = r.json()["events"]
        kinds = [e["kind"] for e in ev]
        self.assertEqual(sorted(kinds), ["added", "goal_gift", "removed", "settled"])
        by = {e["kind"]: e for e in ev}
        # for Ammu, she is 'self'; Rina removed it; Rafi settled + gave
        self.assertEqual(by["added"]["by"], "self")
        self.assertEqual((by["added"]["note"], by["added"]["amount_poisha"]), ("bazar", 900))
        self.assertEqual((by["removed"]["by"], by["removed"]["by_name"]), (self.ua, "Rina"))
        self.assertEqual((by["settled"]["from"], by["settled"]["to"]), (self.uc, "self"))
        self.assertEqual((by["goal_gift"]["goal_name"], by["goal_gift"]["by"]),
                         ("School fees", self.uc))
        self.assertEqual(ev[0]["kind"], "removed")      # newest first

    def test_rows_carry_who_added_and_when(self):
        self.add(self.cb, "self", 300, ["self", self.ua])
        e = self.ca.get(f"{V}/family/accounting/expenses?family={self.fid}").json()["expenses"][0]
        self.assertEqual((e["added_by"], e["added_by_name"]), (self.ub, "Ammu"))
        self.assertTrue(e["created_at"])
        self.assertTrue(e["can_delete"])                   # Rina is the admin
        e = self.cc.get(f"{V}/family/accounting/expenses?family={self.fid}").json()["expenses"][0]
        self.assertFalse(e["can_delete"])                  # Rafi did not write it


class AccountDeletionTest(FamLedgerBase):
    def test_creator_deleting_account_keeps_family_and_rows(self):
        from core.account_purge import purge_user
        self.add(self.cb, "self", 600, ["self", self.ua, self.uc])
        self.add(self.ca, "self", 300, ["self", self.ub, self.uc])   # Rina wrote it
        purge_user(self.a)
        fam = FcFamily.objects.get(pk=self.fid)                     # still there
        self.assertIn(fam.created_by_id, (self.b.id, self.c.id))
        self.assertEqual(FamExpense.objects.filter(family_id=self.fid).count(), 2)
        roles = dict(FcMembership.objects.filter(family_id=self.fid, state="active")
                     .values_list("user_id", "role"))
        self.assertIn("admin", roles.values())
        s = self.summary(self.cb).json()
        self.assertEqual(s["total_poisha"], 900)
        self.assertEqual(sum(m["net_poisha"] for m in s["members"]), 0)
        gone = [m for m in s["members"] if m["member"] == self.ua][0]
        self.assertTrue(gone["former"])
        self.assertEqual(gone["name"], "")

    def test_last_member_family_goes_with_account(self):
        from core.account_purge import purge_user
        fid = self.fam(self.cx)["families"][0]["id"]
        purge_user(self.x)
        self.assertFalse(FcFamily.objects.filter(pk=fid).exists())
