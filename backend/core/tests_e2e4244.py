"""e2e-42-44: bugs the wedding RSVP / farmer mode E2E work found (backend part).

1. a crop-photo answer could carry a spray dose ("Mancozeb 2 g per litre"):
   the crop prompt forbids it but nothing enforced it -> postprocess drops
   every farm-chemical amount for purpose "crop" and says so.
"""
from django.test import SimpleTestCase

from core.logic import chat_vision as CV


class CropDoseTests(SimpleTestCase):
    def _pp(self, answer, lang="bn", purpose="crop"):
        return CV.postprocess({"kind": "plant", "answer": answer}, lang=lang, purpose=purpose)

    def test_bangla_spray_dose_removed(self):
        a = ("পাতায় বাদামি দাগ — সম্ভবত ব্লাস্ট রোগ। আক্রান্ত পাতা তুলে ফেলুন। "
             "ট্রাইসাইক্লাজোল ০.৬ গ্রাম প্রতি লিটার পানিতে মিশিয়ে স্প্রে করুন। জমিতে পানি ধরে রাখুন।")
        out = self._pp(a)
        self.assertNotIn("০.৬", out["answer"])
        self.assertNotIn("প্রতি লিটার", out["answer"])
        self.assertIn("ব্লাস্ট", out["answer"])
        self.assertIn("জমিতে পানি ধরে রাখুন", out["answer"])
        self.assertIn(CV.FARM_DOSE_REMOVED["bn"], out["answer"])
        self.assertEqual(out["doses_removed"], 1)

    def test_english_mix_ratio_removed(self):
        out = self._pp("Likely leaf blight. Spray mancozeb at 2 g/L every 7 days. "
                       "Remove infected leaves.", lang="en")
        self.assertNotIn("2 g", out["answer"])
        self.assertIn("Remove infected leaves.", out["answer"])
        self.assertIn(CV.FARM_DOSE_REMOVED["en"], out["answer"])

    def test_no_dose_untouched(self):
        a = "পাতায় হলুদ দাগ — নাইট্রোজেনের ঘাটতি হতে পারে। ৭ দিন পর আবার দেখুন।"
        out = self._pp(a)
        self.assertEqual(out["answer"], a)
        self.assertEqual(out["doses_removed"], 0)

    # small-features 21 Dec ------------------------------------------------
    def test_layout_kept_when_a_dose_is_removed(self):
        """The old filter joined every line with spaces: headings and numbered
        steps of EVERY crop answer collapsed into one giant heading."""
        a = ("## সম্ভাব্য সমস্যা\nপাতায় দাগ — সম্ভবত ব্লাস্ট।\n\n## যা করবেন\n"
             "1. আক্রান্ত পাতা তুলে ফেলুন।\n"
             "2. ট্রাইসাইক্লাজোল ০.৬ গ্রাম প্রতি লিটারে মিশিয়ে স্প্রে করুন।\n"
             "3. জমিতে পানি ধরে রাখুন।")
        out = self._pp(a)["answer"]
        self.assertTrue(out.startswith("## সম্ভাব্য সমস্যা\nপাতায় দাগ"), out)
        self.assertIn("\n\n## যা করবেন\n1. আক্রান্ত পাতা তুলে ফেলুন।\n3. জমিতে", out)
        self.assertNotIn("ট্রাইসাইক্লাজোল", out)
        self.assertNotIn("\n2.", out)          # no orphan list number left

    def test_multiline_answer_without_dose_is_unchanged(self):
        a = "## কী হয়েছে\nনাইট্রোজেনের ঘাটতি।\n\n## যা করবেন\n1. জৈব সার দিন।\n2. ৭ দিন পর দেখুন।"
        out = self._pp(a)
        self.assertEqual(out["answer"], a)
        self.assertEqual(out["doses_removed"], 0)

    def test_decimal_dose_leaves_no_half_amount(self):
        """'2.5 g/L' was cut at the decimal point: 'Spray mancozeb at 2.' stayed."""
        out = self._pp("Likely leaf blight. Spray mancozeb at 2.5 g/L every 7 days. "
                       "Remove infected leaves.", lang="en")["answer"]
        self.assertNotIn("mancozeb", out)
        self.assertNotIn("2.", out)
        self.assertIn("Likely leaf blight.", out)
        self.assertIn("Remove infected leaves.", out)
        out = self._pp("ব্লাস্ট রোগ। ট্রাইসাইক্লাজোল ০.৬ গ্রাম মিশিয়ে স্প্রে করুন। পানি রাখুন।")["answer"]
        self.assertNotIn("ট্রাইসাইক্লাজোল", out)
        self.assertNotIn("০.", out)

    def test_other_purposes_unchanged(self):
        a = "Rice and dal, about 2 g of salt."
        self.assertEqual(self._pp(a, lang="en", purpose="food")["answer"], a)
        self.assertEqual(self._pp(a, lang="en", purpose="")["answer"], a)
