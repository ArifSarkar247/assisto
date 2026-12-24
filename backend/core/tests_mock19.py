"""mock19 (owner mockup 19, board row 10): the shared family ledger's
"হিসাবের ইতিহাস" (history) and the "যোগ করেছেন <নাম>" card line.

  * every add / edit / delete / settle-up appends ONE audit row (append-only:
    the app can neither change nor delete one), with who and when; an edit
    keeps before -> after; a retried add adds no second row
  * a removed spend stays in the history with its amount + who first wrote
    it (`counted: false`) and the ledger totals do not count it
  * an edit re-splits the same people so shares still sum to the total, and
    only who wrote it / a family admin may edit (403 otherwise)
  * names are the ones EACH viewer sees (their own My Circle nickname first),
    on the history and on the card's added_by_name
  * only family members read it: a member who was removed or left gets 404,
    a stranger gets 404
"""
from core import chat_decor
from core.models import FamExpense, FamLedgerEvent
from core.tests_famledger import FamLedgerBase
from core.tests_fcscreen import V


class Mock19Base(FamLedgerBase):
    def edit(self, client, eid, **kw):
        return client.post(f"{V}/family/accounting/expenses/edit",
                           {"family": self.fid, "id": eid, **kw}, format="json")

    def delete(self, client, eid):
        return client.post(f"{V}/family/accounting/expenses/delete",
                           {"family": self.fid, "id": eid}, format="json")

    def events(self, client):
        r = self.history(client)
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()["events"]

    def kinds(self):
        return list(FamLedgerEvent.objects.filter(family_id=self.fid)
                    .order_by("id").values_list("kind", flat=True))


class AuditRowsTest(Mock19Base):
    def test_add_edit_delete_each_append_one_row(self):
        r = self.add(self.cb, self.ua, 125000, ["self", self.ua, self.uc],
                     note="Gas bill", client_ref="m19-b-000001")
        self.assertEqual(r.status_code, 201, r.content)
        eid = r.json()["id"]
        # a retry of the same add (lost reply) writes no second audit row
        self.add(self.cb, self.ua, 125000, ["self", self.ua, self.uc],
                 note="Gas bill", client_ref="m19-b-000001")
        self.assertEqual(self.kinds(), ["added"])
        ev = FamLedgerEvent.objects.get(family_id=self.fid, kind="added")
        self.assertEqual((ev.actor_id, ev.expense_id, ev.amount_poisha),
                         (self.b.id, eid, 125000))

        r = self.edit(self.cb, eid, total_poisha=130000, note="Gas bill (Nov)")
        self.assertEqual(r.status_code, 200, r.content)
        row = r.json()
        self.assertEqual(row["total_poisha"], 130000)
        self.assertEqual(sum(s["share_poisha"] for s in row["shares"]), 130000)
        self.assertEqual(sorted(s["share_poisha"] for s in row["shares"]),
                         [43333, 43333, 43334])
        # nothing changed -> no audit row
        self.assertEqual(self.edit(self.cb, eid, note="Gas bill (Nov)").status_code, 200)
        self.assertEqual(self.kinds(), ["added", "edited"])
        ed = FamLedgerEvent.objects.get(family_id=self.fid, kind="edited")
        self.assertEqual((ed.before["total"], ed.after["total"]), (125000, 130000))
        self.assertEqual((ed.before["note"], ed.after["note"]), ("Gas bill", "Gas bill (Nov)"))

        self.assertEqual(self.delete(self.cb, eid).status_code, 200)
        self.assertEqual(self.delete(self.cb, eid).status_code, 200)   # retry: no 2nd row
        self.assertEqual(self.kinds(), ["added", "edited", "removed"])
        rm = FamLedgerEvent.objects.get(family_id=self.fid, kind="removed")
        self.assertEqual((rm.actor_id, rm.before["total"]), (self.b.id, 130000))

    def test_settle_is_logged_and_rows_are_append_only(self):
        self.add(self.ca, "self", 1000, ["self", self.ub])
        r = self.cb.post(f"{V}/family/accounting/settle",
                         {"family": self.fid, "from": "self", "to": self.ua,
                          "amount_poisha": 500}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self.kinds(), ["added", "settled"])
        ev = FamLedgerEvent.objects.filter(family_id=self.fid).first()
        ev.amount_poisha = 1
        with self.assertRaises(ValueError):
            ev.save()
        with self.assertRaises(ValueError):
            ev.delete()
        self.assertEqual(FamLedgerEvent.objects.filter(amount_poisha=1).count(), 0)

    def test_personal_ledger_keeps_no_family_audit(self):
        r = self.ca.post(f"{V}/family/accounting/expenses",
                         {"payer": "self", "total_poisha": 700, "members": ["self"]},
                         format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self.edit(self.ca, r.json()["id"], family="",
                                   note="mine").status_code, 200)
        self.assertEqual(FamLedgerEvent.objects.count(), 0)


class HistoryTest(Mock19Base):
    def test_removed_spend_shown_with_amount_but_not_counted(self):
        keep = self.add(self.cb, self.ua, 125000, ["self", self.ua, self.uc],
                        note="Gas bill").json()["id"]
        gone = self.add(self.cc, "self", 90000, ["self", self.ub], note="Bazar").json()["id"]
        before = self.summary(self.ca).json()
        self.assertEqual(before["total_poisha"], 215000)
        self.assertEqual(self.delete(self.cb, gone).status_code, 403)   # Ammu did not write it
        self.assertEqual(self.delete(self.ca, gone).status_code, 200)   # Rina is the admin
        after = self.summary(self.ca).json()
        self.assertEqual(after["total_poisha"], 125000)
        self.assertEqual(sum(m["net_poisha"] for m in after["members"]), 0)
        ev = self.events(self.cb)
        self.assertEqual([e["kind"] for e in ev], ["removed", "added", "added"])
        rm = ev[0]
        self.assertEqual((rm["id"], rm["amount_poisha"], rm["note"], rm["counted"]),
                         (gone, 90000, "Bazar", False))
        self.assertEqual((rm["by"], rm["by_name"]), (self.ua, "Rina"))
        self.assertEqual((rm["added_by"], rm["added_by_name"]), (self.uc, "Rafi"))
        # Ammu reads her own add as 'self'; Rina paid it
        mine = [e for e in ev if e["id"] == keep][0]
        self.assertEqual((mine["by"], mine["payer"], mine["payer_name"]),
                         ("self", self.ua, "Rina"))
        # the amounts on the remaining row did not change
        rows = self.ca.get(f"{V}/family/accounting/expenses?family={self.fid}").json()
        self.assertEqual([(e["id"], e["total_poisha"]) for e in rows["expenses"]],
                         [(keep, 125000)])
        self.assertEqual(FamExpense.objects.get(pk=gone).total_poisha, 90000)

    def test_edit_shows_before_and_after(self):
        eid = self.add(self.cc, "self", 90000, ["self", self.ub], note="Bazar").json()["id"]
        self.assertEqual(self.edit(self.cc, eid, total_poisha=95000).status_code, 200)
        ev = self.events(self.ca)
        self.assertEqual(ev[0]["kind"], "edited")
        self.assertEqual((ev[0]["before"]["amount_poisha"], ev[0]["amount_poisha"]),
                         (90000, 95000))
        self.assertEqual(ev[0]["changed"], ["amount_poisha"])
        self.assertEqual((ev[0]["by"], ev[0]["by_name"]), (self.uc, "Rafi"))
        s = self.summary(self.ca).json()
        self.assertEqual(s["total_poisha"], 95000)
        self.assertEqual(sum(m["net_poisha"] for m in s["members"]), 0)

    def test_edit_rules(self):
        eid = self.add(self.cc, "self", 90000, ["self", self.ub], note="Bazar").json()["id"]
        self.assertEqual(self.edit(self.cb, eid, note="x").status_code, 403)
        self.assertEqual(self.edit(self.ca, eid, note="Bazar (admin)").status_code, 200)
        self.assertEqual(self.edit(self.cc, eid, total_poisha=0).status_code, 400)
        self.assertEqual(self.edit(self.cc, eid, category="nope").status_code, 400)
        self.assertEqual(self.edit(self.cc, eid, payer="u999999").status_code, 400)
        self.assertEqual(self.edit(self.cx, eid, note="x").status_code, 404)
        x = self.cc.post(f"{V}/family/accounting/expenses",
                         {"family": self.fid, "payer": "self", "mode": "exact",
                          "parts": [{"member": "self", "amount_poisha": 100},
                                    {"member": self.ua, "amount_poisha": 300}]},
                         format="json").json()["id"]
        r = self.edit(self.cc, x, total_poisha=500)
        self.assertEqual((r.status_code, r.json()["detail"]), (400, "resplit_required"))
        self.assertEqual(FamExpense.objects.get(pk=x).total_poisha, 400)
        self.delete(self.cc, eid)
        self.assertEqual(self.edit(self.cc, eid, note="after delete").status_code, 404)

    def test_names_as_each_viewer_sees_them(self):
        # Ammu calls Rafi "Bhaiya" in her own My Circle chat; Rina does not
        row = chat_decor._row("member", chat_decor.pair_key(self.b.id, self.c.id),
                              create=True)
        chat_decor.set_nick(row, self.b, self.c.id, "Bhaiya")
        self.add(self.cc, "self", 40000, ["self", self.ub], note="Medicine")
        e_b = self.events(self.cb)[0]
        e_a = self.events(self.ca)[0]
        self.assertEqual((e_b["by_name"], e_b["payer_name"]), ("Bhaiya", "Bhaiya"))
        self.assertEqual((e_a["by_name"], e_a["payer_name"]), ("Rafi", "Rafi"))
        # the card's "added by" line follows the same rule
        rb = self.cb.get(f"{V}/family/accounting/expenses?family={self.fid}").json()
        ra = self.ca.get(f"{V}/family/accounting/expenses?family={self.fid}").json()
        self.assertEqual(rb["expenses"][0]["added_by_name"], "Bhaiya")
        self.assertEqual(ra["expenses"][0]["added_by_name"], "Rafi")
        # and Rafi himself reads his own add as 'self'
        self.assertEqual(self.events(self.cc)[0]["by"], "self")

    def test_card_added_by_differs_from_payer(self):
        # Ammu writes the bill Rina paid
        self.add(self.cb, self.ua, 125000, ["self", self.ua, self.uc], note="Gas bill")
        e = self.cc.get(f"{V}/family/accounting/expenses?family={self.fid}").json()["expenses"][0]
        self.assertEqual((e["payer"], e["added_by"]), (self.ua, self.ub))
        self.assertEqual((e["payer_name"], e["added_by_name"]), ("Rina", "Ammu"))


class AccessTest(Mock19Base):
    def test_removed_member_and_stranger_get_404(self):
        self.add(self.cb, "self", 900, ["self", self.ua], note="Bazar")
        self.assertEqual(self.history(self.cb).status_code, 200)
        r = self.ca.post(f"{V}/family/v3/families/{self.fid}/remove/{self.b.id}")
        self.assertIn(r.status_code, (200, 204), r.content)
        self.assertEqual(self.history(self.cb).status_code, 404)
        self.assertEqual(self.history(self.cx).status_code, 404)
        self.assertEqual(self.cb.post(f"{V}/family/accounting/expenses/edit",
                                      {"family": self.fid, "id": 1, "note": "x"},
                                      format="json").status_code, 404)
        # the rest of the family still reads it, with Ammu's name kept
        ev = self.events(self.ca)
        self.assertEqual((ev[0]["kind"], ev[0]["by_name"]), ("added", "Ammu"))

    def test_member_who_left_loses_access(self):
        self.assertEqual(self.history(self.cc).status_code, 200)
        self.assertEqual(self.cc.post(f"{V}/family/v3/families/{self.fid}/leave")
                         .status_code, 200)
        self.assertEqual(self.history(self.cc).status_code, 404)

    def test_legacy_rows_without_log_still_listed(self):
        # a row written before the audit log existed (no FamLedgerEvent)
        from django.utils import timezone
        row = FamExpense.objects.create(
            owner=self.a, created_by=self.a, family_id=self.fid, payer=self.ua,
            total_poisha=2000, note="Old", date=timezone.localdate(),
            shares=[{"member": self.ua, "share": 2000}])
        row.deleted_at, row.deleted_by = timezone.now(), self.a
        row.save()
        kinds = sorted(e["kind"] for e in self.events(self.cb))
        self.assertEqual(kinds, ["added", "removed"])
