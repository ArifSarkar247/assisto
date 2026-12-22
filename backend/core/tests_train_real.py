"""train-real (row 41) — real failures found by searching the way people in
Bangladesh actually type a station (each one a test, written before the fix).

1. The old English names everyone still uses found NOTHING: "Bogra",
   "Chittagong", "Comilla", "Jessore", "Ishurdi", "Srimangal", "Syedpur",
   "Coxs Bazar" — the data only has the new official spellings.
2. "Gazipur" (the city of Joydebpur station), "Airport" / "Biman Bandar"
   (Dhaka Airport station) and "কমলাপুর" (the Bangla data says only "ঢাকা")
   found no station, so no "time at this station" either.
3. "Dhaka" matched three stations by prefix (Kamalapur, Airport, Cantonment)
   while "ঢাকা" matched Kamalapur: the English and Bangla searches gave
   different times. Now both mean Kamalapur.
4. The offline pack had no other names, so with no internet the same
   searches found nothing on the phone: the pack now carries them ("al").
All data is the official timetable already in the repo; nothing is fetched.
"""
import gzip
import json

from django.test import SimpleTestCase

from core import train_data
from core import train_service as TS


def _at(q, no):
    row = next((r for r in TS.search(q) if r["no"] == no), None)
    return (row or {}).get("at") or {}


class OldNamesTests(SimpleTestCase):
    def test_old_english_names_find_the_station_and_its_time(self):
        cases = [
            ("Bogra", "771", "bogura", "15:41"),
            ("bogra", "771", "bogura", "15:41"),
            ("Chittagong", "701", "chattogram", "07:00"),
            ("Comilla", "741", "cumilla", "01:57"),
            ("Ishurdi", "705", None, None),          # Ishwardi Bypass is not Ishwardi
            ("Coxs Bazar", "814", "cox-s-bazar", "07:20"),
            ("Cox Bazar", "814", "cox-s-bazar", "07:20"),
        ]
        for q, no, code, time in cases:
            at = _at(q, no)
            if code is None:
                continue
            self.assertEqual((at.get("id"), at.get("time")), (code, time), q)

    def test_more_old_names_match_a_station(self):
        for q, code in (("Jessore", "jashore"), ("Srimangal", "sreemangal"), ("Syedpur", "saidpur"),
                        ("Ishurdi", "ishwardi"), ("Iswardi", "ishwardi"), ("Joydevpur", "joydebpur"),
                        ("Jaipurhat", "joypurhat"), ("Birol", "biral")):
            self.assertIn(code, TS._station_query(TS._canon(q)), q)

    def test_city_and_landmark_names(self):
        self.assertEqual(_at("Gazipur", "705").get("id"), "joydebpur")
        self.assertEqual(_at("Airport", "771").get("id"), "dhaka-airport")
        self.assertEqual(_at("Biman Bandar", "771").get("id"), "dhaka-airport")
        self.assertEqual(_at("বিমানবন্দর", "771").get("id"), "dhaka-airport")
        self.assertEqual(_at("কমলাপুর", "771").get("id"), "dhaka-kamalapur")
        self.assertEqual(_at("Kamalapur", "771").get("id"), "dhaka-kamalapur")

    def test_dhaka_means_kamalapur_in_both_languages(self):
        self.assertEqual(TS._station_query(TS._canon("Dhaka")), {"dhaka-kamalapur"})
        self.assertEqual(TS._station_query(TS._canon("ঢাকা")), {"dhaka-kamalapur"})
        self.assertEqual(_at("Dhaka", "771"), _at("ঢাকা", "771"))
        self.assertEqual(_at("Dhaka", "771")["time"], "09:10")

    def test_bangla_typed_without_the_dot(self):
        # "বগুরা" (র instead of ড়) is how many people type it
        self.assertEqual(_at("বগুরা", "771").get("id"), "bogura")

    def test_a_train_name_is_still_not_a_station(self):
        self.assertFalse(any(r.get("at") for r in TS.search("Subarna")))
        self.assertFalse(any(r.get("at") for r in TS.search("701")))


class OfflinePackNamesTests(SimpleTestCase):
    def test_pack_carries_the_other_names_by_station_index(self):
        raw, gz, ver = train_data.offline_bundle()
        body = json.loads(gzip.decompress(gz))
        codes = [s[0] for s in body["st"]]
        al = {codes[i]: names for i, names in body["al"]}
        self.assertIn("bogra", al["bogura"])
        self.assertIn("chittagong", al["chattogram"])
        self.assertIn("কমলাপুর", al["dhaka-kamalapur"])
        self.assertIn("gazipur", al["joydebpur"])
        self.assertLess(len(gz), 60 * 1024)
        self.assertEqual(body["ver"], ver)

    def test_every_alias_names_a_real_station(self):
        from core.logic.train_names import STATION_ALIASES
        from core import train_source as SRC
        self.assertTrue(set(STATION_ALIASES) <= set(SRC.stations()), set(STATION_ALIASES) - set(SRC.stations()))
