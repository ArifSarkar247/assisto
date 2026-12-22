"""small-features (21 Dec, P2 #12): Unseen World search bugs found by reading
the code — a division / category word, a common other spelling, or a Bangla
word typed with the precomposed letters য় / ড় found nothing."""
from django.test import SimpleTestCase

from core import unseen as U


def slugs(**kw):
    return {d["slug"] for d in U.destinations(**kw)}


class UnseenSearchTests(SimpleTestCase):
    def test_division_name_finds_its_places(self):
        for q in ("Rajshahi", "রাজশাহী"):
            self.assertEqual(slugs(query=q), {"paharpur", "mahasthangarh"}, q)
        self.assertIn("kuakata", slugs(query="Barishal"))

    def test_category_word_finds_its_places(self):
        self.assertIn("kuakata", slugs(query="beach"))
        self.assertIn("kuakata", slugs(query="সৈকত"))
        self.assertTrue({"paharpur", "mahasthangarh", "mainamati"} <= slugs(query="historical"))
        self.assertTrue({"paharpur", "mahasthangarh"} <= slugs(query="ঐতিহাসিক"))

    def test_common_spelling_and_typo(self):
        self.assertIn("srimangal", slugs(query="Sreemangal"))
        self.assertIn("bisnakandi", slugs(query="bichanakandi"))
        jaf = U.destination("jaflong", "en")
        self.assertIn("Srimangal tea gardens", jaf["nearby"])

    def test_precomposed_bangla_letters_match(self):
        q = "কুয়াকাটা"   # কুয়াকাটা, precomposed য়
        self.assertEqual(slugs(query=q), {"kuakata"})
        self.assertIn("paharpur", slugs(query="পাহাড়পুর"))

    def test_plain_search_unchanged(self):
        self.assertEqual(slugs(query="সাজেক"), {"sajek"})
        self.assertEqual(slugs(query="zzzz"), set())
