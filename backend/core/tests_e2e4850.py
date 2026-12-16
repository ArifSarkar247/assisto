"""e2e-48-50 (board rows 48 + 50) — bugs found while proving channels,
view-once and linked devices on the emulator. Each test failed first.

1. VIEW-ONCE: the one signed download link handed out at open time could be
   fetched again and again for its whole 10-minute life (and a fresh link
   with a valid signature during the 15-minute grace) — "opens once" was
   only true in the app. Now the server serves a view-once file to each
   recipient ONCE: after the last byte went out, the same person gets 404.
   A resume after a network cut (Range from the middle) still works.
2. PRIVATE CHANNELS (privacy): someone who cannot see a private channel
   could still read its follower list, react to / count views on its posts
   and vote in / read its polls by guessing ids. Now every such path asks
   the same can_view() as the channel page (404, never revealing it exists).

Run: manage.py test core.tests_e2e4850 --settings=assisto_backend.settings_test
"""
from urllib.parse import urlparse

from django.core.cache import cache
from django.test import TestCase

from core.models import Channel, ChannelFollower, ChannelPoll, ChannelPost
from core.tests_channels import cl as ccl, mk as cmk
from core.tests_md1_media import CIPHER, V
from core.tests_viewonce import _VoBase


class ViewOnceOneFetchTests(_VoBase):
    def _dl(self, url, rng=None):
        u = urlparse(url)
        extra = {"HTTP_RANGE": rng} if rng else {}
        r = self.client.get(u.path + "?" + u.query, **extra)
        body = b"".join(r.streaming_content) if r.status_code in (200, 206) and \
            hasattr(r, "streaming_content") else b""
        return r.status_code, body

    def test_the_one_link_serves_the_file_once(self):
        ref, mid = self.send_vo()
        r = self.open_(self.cb, mid)
        self.assertEqual(r.status_code, 200, r.content)
        url = r.json()["url"]
        st, body = self._dl(url)
        self.assertEqual((st, body), (200, CIPHER))
        # the SAME link again (still inside its 10 minutes) -> refused
        self.assertEqual(self._dl(url)[0], 404)
        # a whole-file Range request is the same thing -> refused
        self.assertEqual(self._dl(url, "bytes=0-")[0], 404)

    def test_resume_after_a_cut_still_finishes_once(self):
        ref, mid = self.send_vo()
        url = self.open_(self.cb, mid).json()["url"]
        half = len(CIPHER) // 2
        st, a = self._dl(url, "bytes=0-%d" % (half - 1))
        self.assertEqual(st, 206)
        st, b = self._dl(url, "bytes=%d-" % half)     # the rest (resume)
        self.assertEqual((st, a + b), (206, CIPHER))
        self.assertEqual(self._dl(url, "bytes=%d-" % half)[0], 404)

    def test_normal_media_still_downloads_many_times(self):
        ref = self.upload()
        r = self.send_media(ref, cmid="plain")
        self.assertEqual(r.status_code, 201, r.content)
        url = self.url_for(ref, self.cb).json()["url"]
        self.assertEqual(self._dl(url)[0], 200)
        self.assertEqual(self._dl(url)[0], 200)


class PrivateChannelSideDoorTests(TestCase):
    def setUp(self):
        cache.clear()
        self.a, self.b = cmk("01740000001", "A"), cmk("01740000002", "B")
        self.f = cmk("01740000003", "F")
        self.ca, self.cb, self.cf = ccl(self.a), ccl(self.b), ccl(self.f)
        r = self.ca.post("%s/channels" % V, {"name": "Family Secret News",
                                              "is_public": False}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.cid = r.json()["id"]
        ch = Channel.objects.get(pk=self.cid)
        # F follows with the invite code and shows itself in the list
        self.assertEqual(self.cf.post("%s/channels/%d/follow" % (V, self.cid),
                                      {"k": ch.invite_code}, format="json").status_code, 200)
        ChannelFollower.objects.filter(channel=ch, user=self.f).update(visibility="show")
        r = self.ca.post("%s/channels/%d/posts" % (V, self.cid),
                         {"kind": "text", "text": "family only"}, format="json")
        self.pid = r.json()["id"]
        r = self.ca.post("%s/channels/%d/polls" % (V, self.cid),
                         {"question": "Eid where?", "options": ["Dhaka", "Sylhet"]},
                         format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.poll = r.json()["id"]

    def test_outsider_gets_404_everywhere(self):
        c, p, q = self.cid, self.pid, self.poll
        self.assertEqual(self.cb.get("%s/channels/%d/followers" % (V, c)).status_code, 404)
        self.assertEqual(self.cb.post("%s/channels/%d/posts/%d/react" % (V, c, p),
                                      {"emoji": "👍"}, format="json").status_code, 404)
        self.assertEqual(self.cb.post("%s/channels/%d/posts/%d/view" % (V, c, p),
                                      {}, format="json").status_code, 404)
        self.assertEqual(self.cb.post("%s/channels/%d/polls/%d/vote" % (V, c, q),
                                      {"choices": [0]}, format="json").status_code, 404)
        self.assertEqual(self.cb.get("%s/channels/%d/polls/%d/tally" % (V, c, q)
                                     ).status_code, 404)
        post = ChannelPost.objects.get(pk=p)
        self.assertEqual((post.reactions or {}, post.views), ({}, 0))
        self.assertFalse(ChannelPoll.objects.get(pk=q).votes.exists())

    def test_follower_still_can(self):
        c, p, q = self.cid, self.pid, self.poll
        j = self.cf.get("%s/channels/%d/followers" % (V, c)).json()
        self.assertIn("count", str(j))
        self.assertEqual(self.cf.post("%s/channels/%d/posts/%d/react" % (V, c, p),
                                      {"emoji": "👍"}, format="json").status_code, 200)
        self.assertEqual(self.cf.post("%s/channels/%d/posts/%d/view" % (V, c, p),
                                      {}, format="json").status_code, 200)
        self.assertEqual(self.cf.post("%s/channels/%d/polls/%d/vote" % (V, c, q),
                                      {"choices": [1]}, format="json").status_code, 200)
        self.assertEqual(self.cf.get("%s/channels/%d/polls/%d/tally" % (V, c, q)
                                     ).status_code, 200)

    def test_follower_cannot_post_admin_only(self):
        r = self.cf.post("%s/channels/%d/posts" % (V, self.cid),
                         {"kind": "text", "text": "not an admin"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["detail"], "publish_denied")
