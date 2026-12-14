"""cm-invite-count (6 Dec): plural-correct member / follower counts + the
community / channel web pages' Play fallback carries an install referrer so a
fresh install from the shared link still opens the community."""
from urllib.parse import unquote

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from core.count_text import bn_digits, follower_count_text, member_count_text
from core.logic.family_sharing import family_card_caption
from core.models import Channel, Community, User
from web.views_channels_web import play_with_referrer

V = "/api/v1"
BN_MEMBER = "জন সদস্য"


class CountTextTests(TestCase):
    def test_english_plural(self):
        self.assertEqual(member_count_text(1), "1 member")
        self.assertEqual(member_count_text(2), "2 members")
        self.assertEqual(member_count_text(0), "0 members")
        self.assertEqual(member_count_text(12500), "12,500 members")
        self.assertEqual(follower_count_text(1), "1 follower")
        self.assertEqual(follower_count_text(3), "3 followers")
        self.assertEqual(member_count_text(None), "0 members")

    def test_bangla_digits_no_plural(self):
        self.assertEqual(member_count_text(1, "bn"), "১ " + BN_MEMBER)
        self.assertEqual(member_count_text(2, "bn"), "২ " + BN_MEMBER)
        self.assertEqual(member_count_text(1250, "bn"),
                         "১,২৫০ " + BN_MEMBER)
        self.assertEqual(bn_digits("0"), "০")
        self.assertNotRegex(member_count_text(987654, "bn"), r"[0-9]")

    def test_family_card_caption(self):
        self.assertIn("(1 member)", family_card_caption(
            {"owner_name": "Rina", "member_count": 1}, "en"))
        self.assertIn("(4 members)", family_card_caption(
            {"owner_name": "Rina", "member_count": 4}, "en"))


class InviteReferrerPageTests(TestCase):
    def setUp(self):
        cache.clear()
        self.a = User.objects.create_user(name="Admin A", phone="01740000081",
                                          password="pw12345!", language="en")
        self.ca = APIClient()
        self.ca.force_authenticate(self.a)

    def test_play_with_referrer(self):
        p = "https://play.google.com/store/apps/details?id=com.x"
        self.assertEqual(play_with_referrer(p, "cm=abc"),
                         p + "&referrer=cm%3Dabc")
        self.assertEqual(play_with_referrer(p, ""), p)

    def test_community_page_referrer_and_count(self):
        cm = self.ca.post("%s/community/create" % V, {"name": "Test club"},
                          format="json").json()
        code = Community.objects.get(pk=cm["id"]).invite_code
        body = self.client.get("/cm/%s" % code).content.decode()
        # plain "Get the app" link (HTML-escaped "&")
        self.assertIn("&amp;referrer=cm%%3D%s" % code, body)
        # intent fallback: encoded once more inside the intent URI
        self.assertIn("S.browser_fallback_url=", body)
        intent = body.split('href="intent://', 1)[1].split('"', 1)[0]
        fb = intent.split("S.browser_fallback_url=", 1)[1].split(";end", 1)[0]
        self.assertIn("referrer=cm%3D" + code, unquote(fb))
        self.assertIn("1 member", body)
        self.assertNotIn("1 members", body)
        self.assertIn("১ " + BN_MEMBER, body)

    def test_channel_page_referrer_and_count(self):
        r = self.ca.post("%s/channels" % V, {"name": "Rain news",
                                             "is_public": False}, format="json")
        self.assertIn(r.status_code, (200, 201), r.content)
        ch = Channel.objects.get(pk=r.json()["id"])
        body = self.client.get("/ch/%s?k=%s" % (ch.handle, ch.invite_code)
                               ).content.decode()
        self.assertIn("referrer=ch%%3D%s%%26k%%3D%s" % (ch.handle, ch.invite_code),
                      body)
        self.assertRegex(body, r"\d+ followers?\b")
