"""linkchan (board row 48) — channel post counts that were wrong. Each test
targets a behaviour of the code before migration 0183 / channels_service.record_view +
set_reaction):

1. VIEWS counted every reopen: the app records a view each time the channel
   page opens, so one follower opening it 5 times = 5 views, and the admin's
   own opens counted too. Now one view per PERSON, never the author's own.
2. REACTIONS: the app sends {"emoji", "on": false} to take a reaction away,
   but the server ignored "on" — un-react ADDED one more, every tap added
   one, and the app could never show which chip was "mine" (no
   my_reaction). Now one reaction per person (a new emoji replaces the old,
   on=false removes it), my_reaction comes back on the post list, and no
   API ever says WHO reacted.

Run: manage.py test core.tests_linkchan --settings=assisto_backend.settings_test
"""
from django.core.cache import cache
from django.test import TestCase

from core.models import ChannelPost
from core.tests_channels import cl as ccl, mk as cmk
from core.tests_md1_media import V


class ChannelCountsTests(TestCase):
    def setUp(self):
        cache.clear()
        self.a, self.b = cmk("01750000001", "A"), cmk("01750000002", "B")
        self.c = cmk("01750000003", "C")
        self.ca, self.cb, self.cc = ccl(self.a), ccl(self.b), ccl(self.c)
        r = self.ca.post("%s/channels" % V, {"name": "Bazar Dor"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.cid = r.json()["id"]
        for c in (self.cb, self.cc):
            self.assertEqual(c.post("%s/channels/%d/follow" % (V, self.cid), {},
                                    format="json").status_code, 200)
        r = self.ca.post("%s/channels/%d/posts" % (V, self.cid),
                         {"kind": "text", "text": "alu 40"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.pid = r.json()["id"]

    def view(self, c):
        r = c.post("%s/channels/%d/posts/%d/view" % (V, self.cid, self.pid), {},
                   format="json")
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()["views"]

    def react(self, c, emoji, on=True):
        r = c.post("%s/channels/%d/posts/%d/react" % (V, self.cid, self.pid),
                   {"emoji": emoji, "on": on}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()

    def test_views_count_people_not_reopens(self):
        for _ in range(5):
            self.view(self.cb)
        self.view(self.ca)            # the admin reading their own post
        self.view(self.ca)
        self.assertEqual(self.view(self.cc), 2)
        self.assertEqual(ChannelPost.objects.get(pk=self.pid).views, 2)
        a = self.ca.get("%s/channels/%d/analytics" % (V, self.cid)).json()
        self.assertIn("2", str(a))

    def test_one_reaction_per_person_and_unreact_removes(self):
        j = self.react(self.cb, "👍")
        self.assertEqual((j["reactions"], j["my_reaction"]), ({"👍": 1}, "👍"))
        j = self.react(self.cb, "👍")                 # a double tap
        self.assertEqual(j["reactions"], {"👍": 1})
        j = self.react(self.cc, "👍")
        self.assertEqual(j["reactions"], {"👍": 2})
        j = self.react(self.cb, "❤️")                 # B changes its mind
        self.assertEqual((j["reactions"], j["my_reaction"]), ({"👍": 1, "❤️": 1}, "❤️"))
        j = self.react(self.cb, "❤️", on=False)       # the app's un-react
        self.assertEqual((j["reactions"], j["my_reaction"]), ({"👍": 1}, None))
        # taking away a reaction you never gave changes nothing
        j = self.react(self.cb, "👍", on=False)
        self.assertEqual(j["reactions"], {"👍": 1})
        # the legacy {"remove": true} shape still works
        r = self.cc.post("%s/channels/%d/posts/%d/react" % (V, self.cid, self.pid),
                         {"emoji": "👍", "remove": True}, format="json")
        self.assertEqual(r.json()["reactions"], {})

    def test_my_reaction_on_the_page_and_the_list_only_mine(self):
        self.react(self.cb, "🙏")
        d = self.cb.get("%s/channels/%d" % (V, self.cid)).json()
        self.assertEqual(d["posts"][0]["my_reaction"], "🙏")
        lst = self.cb.get("%s/channels/%d/posts" % (V, self.cid)).json()["results"]
        self.assertEqual(lst[0]["my_reaction"], "🙏")
        # C sees the count but not B's choice as its own, and nobody's name
        d = self.cc.get("%s/channels/%d" % (V, self.cid)).json()
        self.assertIsNone(d["posts"][0]["my_reaction"])
        self.assertEqual(d["posts"][0]["reactions"], {"🙏": 1})
        self.assertNotIn(str(self.b.id), str(d["posts"][0].get("reactions")))
