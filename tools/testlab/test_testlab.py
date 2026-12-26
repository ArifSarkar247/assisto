#!/usr/bin/env python3
"""tl1: dry-run tests for the Test Lab tooling (no credentials needed).

  python3 tools/testlab/test_testlab.py      (from the repo root)

Covers: the summary parser on a fixture of gcloud's --format=json outcome +
the run's stderr + per-device logcats; the device picker on a catalog
fixture (smoke = 3, brand round-robin, deprecated / wrong-ABI skipped,
virtual fill for uncovered API levels); the Robo script lint (incl. every
tl_* id existing in app/lib); and that testlab.yml parses with the inputs
and secrets the owner doc promises.
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FIX = os.path.join(HERE, "fixtures")
sys.path.insert(0, HERE)

import pick_devices  # noqa: E402
import quota_guard  # noqa: E402
import robo_lint  # noqa: E402
import special_sets  # noqa: E402
import summarize  # noqa: E402
import tl_group  # noqa: E402


def load(name):
    with open(os.path.join(FIX, name)) as f:
        return json.load(f)


class SummaryTest(unittest.TestCase):
    def setUp(self):
        self.md, self.rows = summarize.summarize(
            load("outcome_sample.json"),
            open(os.path.join(FIX, "run_stderr_sample.txt")).read(),
            load("catalog_sample.json"),
            os.path.join(FIX, "results"),
            "physical")
        self.by = {r["model"]: r for r in self.rows}

    def test_rows_and_versions(self):
        self.assertEqual(len(self.rows), 4)
        self.assertEqual(self.by["a10"]["android"], "10 (API 29)")
        self.assertEqual(self.by["MediumPhone.arm"]["android"], "8.0 (API 26)")
        self.assertEqual(self.by["a10"]["device"], "samsung Galaxy A10")

    def test_verdicts(self):
        self.assertEqual(self.by["a10"]["verdict"], "PASS")
        self.assertEqual(self.by["RMX3393"]["verdict"], "FAIL")
        # another app's crash in our logcat must NOT fail our device
        self.assertEqual(self.by["oriole"]["verdict"], "PASS")
        self.assertEqual(self.by["oriole"]["crash"], "no")
        # a native crash of OUR process fails it even if Test Lab said Inconclusive
        self.assertEqual(self.by["MediumPhone.arm"]["verdict"], "FAIL")

    def test_crash_top_frames(self):
        c = self.by["RMX3393"]["crash"]
        self.assertTrue(c.startswith("yes (java)"), c)
        self.assertIn("java.lang.SecurityException", c)
        self.assertIn("Instrumentation.checkStartActivityResult", c)
        n = self.by["MediumPhone.arm"]["crash"]
        self.assertIn("native", n)
        self.assertIn("libflutter.so", n)

    def test_links_and_table(self):
        self.assertIn("console.firebase.google.com/project/assisto-247", self.md)
        self.assertIn("test-lab-abc123xyz/tl-1234-1-physical/a10-29-en-portrait/",
                      self.by["a10"]["shots"])
        self.assertIn("| Device | Android | Robo outcome | Crash (top frame) | Screenshots | Result |", self.md)
        self.assertIn("2/4 devices passed.", self.md)

    def test_per_axis_results_dir_wins_for_the_screenshot_link(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "a10-29-en-portrait"))
            with open(os.path.join(d, "a10-29-en-portrait", "gcs.txt"), "w") as f:
                f.write("https://console.developers.google.com/storage/browser/b/tl-9-1-physical-2/a10-29-en-portrait/\n")
            _, rows = summarize.summarize(load("outcome_sample.json"), "", load("catalog_sample.json"), d, "physical")
            by = {r["model"]: r for r in rows}
            self.assertIn("tl-9-1-physical-2/a10-29-en-portrait/", by["a10"]["shots"])

    def test_empty_outcome_is_fail(self):
        md, rows = summarize.summarize([], "", [], None, "virtual")
        self.assertEqual(rows, [])
        self.assertIn("**FAIL**", md)

    def test_reported_crash_without_logcat(self):
        _, rows = summarize.summarize(
            [{"axis_value": "zz-30-en-portrait", "outcome": "Failed",
              "test_details": "Application crashed."}], "", [], None, "x")
        self.assertEqual(rows[0]["verdict"], "FAIL")
        self.assertTrue(rows[0]["crash"].startswith("yes (reported)"))

    def test_cli_fail_on_fail(self):
        out = os.path.join(FIX, "outcome_sample.json")
        with self.assertRaises(SystemExit) as cm:
            summarize.main(["--outcome", out, "--fail-on-fail",
                            "--results", os.path.join(FIX, "results")])
        self.assertEqual(cm.exception.code, 1)


class PickerTest(unittest.TestCase):
    def setUp(self):
        self.cat = load("catalog_sample.json")

    def models(self, devs):
        return [d.split(",")[0].split("=")[1] for d in devs]

    def test_smoke_is_three(self):
        devs, _ = pick_devices.pick(self.cat, "smoke")
        self.assertEqual(len(devs), 3)
        m = self.models(devs)
        self.assertIn(m[0], ("a10", "a51", "dm1q"))          # Samsung first
        self.assertIn(m[1], ("begonia", "OP4ED5", "RMX3393"))  # a Chinese OEM
        self.assertEqual(m[2], "MediumPhone.arm")              # virtual, arm64 APK
        self.assertIn("version=26", devs[2])

    def test_full_brand_round_robin_and_caps(self):
        devs, report = pick_devices.pick(self.cat, "full", max_physical=5, max_virtual=10)
        m = self.models(devs)
        phys = m[:5]
        # first round = one model per brand present (Samsung, Xiaomi, OPPO, realme, Google)
        self.assertEqual(len(set(phys)), 5)
        self.assertIn("begonia", phys)
        self.assertIn("OP4ED5", phys)
        self.assertIn("RMX3393", phys)
        self.assertNotIn("old_j7", m)  # deprecated + 32-bit only
        self.assertTrue(any("NOT in Test Lab" in r for r in report))  # e.g. vivo
        self.assertTrue(any(r.startswith("catalog brands:") for r in report))
        # every API 26..35 has a device; 36 only on Pixel 9 (not picked: cap)
        apis = {int(d.split("version=")[1].split(",")[0]) for d in devs}
        for a in range(26, 36):
            self.assertIn(a, apis)

    def test_excluded_model_never_picked(self):
        cat = load("catalog_sample.json") + [{
            "id": "a16x", "brand": "samsung", "manufacturer": "Samsung", "form": "PHYSICAL",
            "supportedVersionIds": ["24", "25", "26", "27", "28", "34"], "supportedAbis": ["arm64-v8a"]}]
        for dset in ("smoke", "full"):
            devs, report = pick_devices.pick(cat, dset)
            self.assertFalse(any("model=a16x," in d for d in devs), devs)
        self.assertTrue(any("excluded a16x" in r for r in report))

    def test_x86_apk_uses_x86_virtual(self):
        devs, _ = pick_devices.pick(self.cat, "smoke", abi="x86_64")
        self.assertTrue(all("MediumPhone," in d for d in devs), devs)


class RoboLintTest(unittest.TestCase):
    def test_committed_script_is_clean(self):
        doc = json.load(open(os.path.join(HERE, "robo_mycircle.json")))
        ids = robo_lint.flutter_ids(os.path.join(ROOT, "app", "lib"))
        self.assertEqual(robo_lint.lint(doc, ids), [])
        for want in ("tl_login_id", "tl_login_password", "tl_login_submit",
                     "tl_drawer_my_circle", "tl_chat_row", "tl_chat_input",
                     "tl_chat_send", "tl_chat_voice_call", "tl_call_hangup",
                     "tl_lang_en", "tl_oem_later"):
            self.assertIn(want, ids)
        # placeholders are present (secrets are filled only at run time)
        text = json.dumps(doc)
        for ph in ("__TL_PHONE__", "__TL_PASSWORD__", "__TL_MSG__"):
            self.assertIn(ph, text)
        self.assertTrue(robo_lint.lint(doc, ids, filled=True))

    def test_first_run_prompts_are_dismissed_before_their_targets(self):
        # Run 51854908684 (25 Dec): ring checklist -> bubbles install-day
        # screen -> (My Circle) full-screen-calls ask / bubbles card, and on
        # EEA phones Google's ad-consent form, each covered the next target.
        acts = json.load(open(os.path.join(HERE, "robo_mycircle.json")))[0]["actions"]

        def first(pred):
            return next(i for i, a in enumerate(acts) if pred(a))

        def desc(a, key):
            return "".join(d.get(key, "") for d in a.get("elementDescriptors", []))

        menu = first(lambda a: "Open menu" in desc(a, "contentDescriptionRegex"))
        row = first(lambda a: desc(a, "resourceId") == "tl_chat_row")
        later = [i for i, a in enumerate(acts) if a["eventType"] == "VIEW_CLICKED"
                 and "Later" in desc(a, "contentDescriptionRegex")]
        consent = [i for i, a in enumerate(acts) if "Accept all" in desc(a, "textRegex")]
        self.assertGreaterEqual(len([i for i in later if i < menu]), 2)  # checklist + bubbles
        self.assertTrue(any(menu < i < row for i in later))  # My Circle modal
        self.assertTrue(any("Not now" in desc(acts[i], "contentDescriptionRegex")
                            for i in later if menu < i < row))
        self.assertTrue(consent and consent[0] < menu)
        # dismissals are optional; the real path never is
        for i in later + consent:
            self.assertTrue(acts[i].get("optional"))
        for i in (menu, row):
            self.assertFalse(acts[i].get("optional", False))

    def test_lint_catches_mistakes(self):
        bad = [{"actions": [
            {"eventType": "VIEW_CLIKED", "elementDescriptors": [{"resourceId": "x"}]},
            {"eventType": "VIEW_TEXT_CHANGED", "elementDescriptors": [{"resourceId": "tl_nope"}]},
            {"eventType": "WAIT"},
            {"eventType": "VIEW_CLICKED", "elementDescriptors": [{"textRegex": "("}]},
        ]}]
        errs = robo_lint.lint(bad, {"tl_login_id"})
        joined = "\n".join(errs)
        self.assertIn("unknown eventType", joined)
        self.assertIn("needs replacementText", joined)
        self.assertIn("not found as a Semantics identifier", joined)
        self.assertIn("integer delayTime", joined)
        self.assertIn("bad regex", joined)


class WorkflowTest(unittest.TestCase):
    def test_yaml_parses_with_inputs_and_secrets(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML not installed")
        p = os.path.join(ROOT, ".github", "workflows", "testlab.yml")
        with open(p) as f:
            raw = f.read()
        doc = yaml.safe_load(raw)
        on = doc.get("on", doc.get(True))
        inputs = on["workflow_dispatch"]["inputs"]
        for k in ("apk_source", "device_set", "robo_timeout"):
            self.assertIn(k, inputs)
        self.assertEqual(inputs["device_set"]["options"],
                         ["smoke", "full", "eea-consent", "notif-closed-real"])
        for s in ("GCP_TESTLAB_SA", "CALL_PROOF_A_PHONE", "CALL_PROOF_A_PASSWORD"):
            self.assertIn("secrets." + s, raw)
        self.assertIn("google-github-actions/auth@v2.", raw)  # pinned by version
        self.assertIn("testlab-summary.md", raw)
        self.assertIn("assisto-247", raw)

    def test_callee_b_is_kept_reachable_during_robo(self):
        # run 51854908684: B offline -> server ended the call as "offline",
        # tl_call_hangup never appeared. The Robo step keeps B present.
        raw = open(os.path.join(ROOT, ".github", "workflows", "testlab.yml")).read()
        robo = raw[raw.index("- name: Run Robo on the matrix"):]
        robo = robo[:robo.index("- name: Fetch per-device logcats")]
        self.assertIn("tools/testlab/callee_keeper.py", robo)
        for s in ("CALL_PROOF_B_PHONE", "CALL_PROOF_B_PASSWORD"):
            self.assertIn("secrets." + s, robo)
        self.assertLess(robo.index("callee_keeper.py"), robo.index("run_matrix \"physical-"))

    def test_physical_phones_run_one_matrix_each(self):
        # run 51860877868: two phones as account A in ONE matrix called B at
        # the same moment; houji's hang-up ended a35x's (deduped) call.
        raw = open(os.path.join(ROOT, ".github", "workflows", "testlab.yml")).read()
        robo = raw[raw.index("- name: Run Robo on the matrix"):]
        robo = robo[:robo.index("- name: Fetch per-device logcats")]
        self.assertIn('run_matrix "physical-$i" "phys_$i.txt"', robo)
        self.assertNotIn("run_matrix physical phys.txt", robo)
        self.assertIn("out_physical.json", robo)
        fetch = raw[raw.index("- name: Fetch per-device logcats"):]
        fetch = fetch[:fetch.index("- name: Summary table")]
        self.assertNotIn("head -1", fetch)  # every matrix's results, not the first
        self.assertIn("gcs.txt", fetch)

    def test_callee_keeper_without_credentials_is_a_quiet_no_op(self):
        import callee_keeper
        old = {k: os.environ.pop(k, None) for k in ("CALL_PROOF_B_PHONE", "CALL_PROOF_B_PASSWORD")}
        try:
            self.assertEqual(callee_keeper.main(["--max-seconds", "0"]), 0)
        finally:
            for k, v in old.items():
                if v is not None:
                    os.environ[k] = v
        with open(os.path.join(HERE, "callee_keeper.py")) as f:
            src = f.read()
        self.assertNotIn("/accept", src)   # never answers
        self.assertNotIn("decline", src.split('"""', 2)[2])


class GapG5CoverTest(unittest.TestCase):
    """G5: the x86 APK must not change which API levels count as covered."""
    def test_virtual_fill_skips_real_physical_levels(self):
        cat = load("catalog_sample.json")
        phys, _ = pick_devices.pick(cat, "full", max_physical=4, max_virtual=0)
        cover = {int(d.split("version=")[1].split(",")[0]) for d in phys}
        devs, _ = pick_devices.pick(cat, "full", abi="x86_64", max_physical=4,
                                    max_virtual=10, cover_apis=sorted(cover))
        phys_ids = {m["id"] for m in cat if m.get("form") == "PHYSICAL"}
        virt = [d for d in devs if d.split(",")[0][6:] not in phys_ids]
        vapis = [int(d.split("version=")[1].split(",")[0]) for d in virt]
        self.assertTrue(virt)
        self.assertFalse(cover & set(vapis), (cover, vapis))   # no repeated level
        self.assertEqual(len(vapis), len(set(vapis)))


E2E_YML = os.path.join(ROOT, ".github", "workflows", "e2e.yml")


class GapG1GroupTest(unittest.TestCase):
    def setUp(self):
        self.txt = open(E2E_YML).read()

    def test_dispatch_group_is_honoured_with_its_seed(self):
        r = tl_group.resolve("workflow_dispatch", "start+bizasst", "", 0, self.txt)
        self.assertTrue(r["ok"])
        self.assertEqual(r["only"], "start,bizasst")
        self.assertEqual(r["seeds"], "seed_biz_assist")
        r = tl_group.resolve("workflow_dispatch", "start+kidaudio", "", 0, self.txt)
        self.assertEqual(r["seeds"], "seed_rows_18_59")   # (callmoney || kidaudio)
        r = tl_group.resolve("workflow_dispatch", "start+photofood", "", 0, self.txt)
        self.assertEqual(r["flags"], ["E2E_PHOTO_MODELS", "PHOTO_WORKER"])

    def test_nightly_default_unchanged_and_rotation(self):
        r = tl_group.resolve("schedule", "", "", 123, self.txt)
        self.assertEqual((r["groups"], r["only"], r["seeds"]), (["e2e"], "e2e", ""))
        for doy in range(len(tl_group.ROTATION)):
            r = tl_group.resolve("schedule", "", "rotate", doy, self.txt)
            self.assertTrue(r["ok"], r)          # every rotation bundle passes DENY
            self.assertEqual(r["groups"], tl_group.ROTATION[doy])
        for g in tl_group.NEEDS_G10:             # still valid group names, by hand OK
            self.assertTrue(tl_group.resolve("workflow_dispatch", g, "", 0, self.txt)["ok"], g)

    def test_rotation_groups_send_no_host_command(self):
        import re
        proof = open(os.path.join(ROOT, "tools", "e2e", "proof.py")).read()
        for bundle in tl_group.ROTATION[1:]:
            for g in bundle:
                tok = g.split("+")[-1]
                m = re.search(r'if "%s" in os\.environ\.get\("REALITY_ONLY", ""\)'
                              r'(?:\.split\("\+"\))?:\n(?:\s*#.*\n)?\s*files = \[([^\]]*)\]' % tok, proof)
                self.assertTrue(m, tok)
                for f in re.findall(r'"([^"]+)"', m.group(1)):
                    txt = open(os.path.join(ROOT, f)).read()
                    self.assertNotRegex(txt, r"REALITY_(NET|NETSPEED|SHADE)\b", f)

    def test_emulator_only_groups_refused_not_crashing(self):
        for g in ("start+gcall3", "start+lk2emu", "start+callmoney", "start+homenet",
                  "start+trainproof", "start+atproof+atnine", "start+sjproof"):
            r = tl_group.resolve("workflow_dispatch", g, "", 0, self.txt)
            self.assertFalse(r["ok"], g)
            self.assertTrue(r["reason"])

    def test_dispatch_bundle_override(self):
        r = tl_group.resolve("workflow_dispatch", "e2e", "start+payproof start+itag", 0, self.txt)
        self.assertEqual(r["groups"], ["start+payproof", "start+itag"])
        self.assertEqual(r["only"], "start,payproof,itag")

    def test_bad_bundle_is_a_config_error(self):
        with self.assertRaises(SystemExit):
            tl_group.resolve("schedule", "", "start+nope", 0, self.txt)

    def test_every_option_resolves_and_flags_still_mirror_e2e(self):
        for g in tl_group.group_options(self.txt):
            tl_group.resolve("workflow_dispatch", g, "", 0, self.txt)
        for tok, flags in tl_group.FLAGS:
            for f in flags:
                self.assertIn("%s: ${{ contains(matrix.group, '%s') && '1'" % (f, tok), self.txt)


class GapG2QuotaTest(unittest.TestCase):
    def step(self, name, status="completed", conclusion="success",
             started="2026-12-24T10:00:00Z"):
        return {"name": name, "status": status, "conclusion": conclusion, "started_at": started}

    def test_count(self):
        since = quota_guard.parse_time("2026-12-23T12:00:00Z")
        jobs = [
            {"run_id": 1, "run_attempt": 1, "name": "testlab", "steps": [
                self.step("Run Robo on the matrix [quota 2P+1V]")]},
            {"run_id": 2, "run_attempt": 1, "name": "testlab", "steps": [
                self.step("Run the proof flows on the phones (instrumentation) [quota 3P+0V]",
                          conclusion="failure")]},
            {"run_id": 3, "run_attempt": 1, "name": "testlab", "steps": [   # skipped: no spend
                self.step("Run Robo on the matrix [quota P+V]", conclusion="skipped")]},
            {"run_id": 4, "run_attempt": 1, "name": "testlab", "steps": [   # too old
                self.step("Run Robo on the matrix [quota 4P+8V]", started="2026-12-23T11:00:00Z")]},
            {"run_id": 5, "run_attempt": 1, "name": "testlab", "steps": [   # this run
                self.step("Run Robo on the matrix [quota 4P+8V]", status="in_progress",
                          conclusion=None)]},
            {"run_id": 6, "run_attempt": 1, "name": "testlab", "steps": [   # not started
                self.step("Run Robo on the matrix [quota 4P+8V]", status="pending",
                          conclusion=None)]},
            {"run_id": 7, "run_attempt": 1, "name": "testlab", "steps": [   # main, pre-marker
                self.step("Run the 8 proof flows on the phones (instrumentation)")]},
        ]
        p, v, lines = quota_guard.count(jobs, since, me=(5, 1))
        self.assertEqual((p, v), (8, 1))
        self.assertEqual(len(lines), 3)

    def test_workflows_carry_the_marker_and_share_the_group(self):
        for wf in ("testlab.yml", "e2e.yml"):
            raw = open(os.path.join(ROOT, ".github", "workflows", wf)).read()
            self.assertRegex(raw, r"name: Run .*\[quota \$\{\{ steps\.devs\.outputs\.np \}\}P\+")
            self.assertIn("group: testlab-quota", raw)
            self.assertIn("quota_guard.py", raw)
            self.assertIn("GCP_TESTLAB_SA not set — owner step:", raw)


class Tl2RoboIdTest(unittest.TestCase):
    """tl2: every first-run dismiss button has a RoboId; the script clicks it
    by resource id BEFORE its label fallback (kept for older APKs)."""
    IDS = ("tl_ring_later", "tl_ring_done", "tl_bbl_later", "tl_fsi_later",
           "tl_mc_update_later", "tl_update_later", "tl_rmx_later", "tl_call_pip_later",
           "tl_ring_banner_later")

    def test_ids_exist_in_app_lib(self):
        ids = robo_lint.flutter_ids(os.path.join(ROOT, "app", "lib"))
        for k in self.IDS:
            self.assertIn(k, ids)

    def test_roboid_click_precedes_each_label_fallback(self):
        acts = json.load(open(os.path.join(HERE, "robo_mycircle.json")))[0]["actions"]

        def desc(a, key):
            return "".join(d.get(key, "") for d in a.get("elementDescriptors", []))

        def click(rid):
            return [i for i, a in enumerate(acts)
                    if a["eventType"] == "VIEW_CLICKED" and desc(a, "resourceId") == rid]

        later = [i for i, a in enumerate(acts) if a["eventType"] == "VIEW_CLICKED"
                 and "Later" in desc(a, "contentDescriptionRegex")]
        menu = next(i for i, a in enumerate(acts) if "Open menu" in desc(a, "contentDescriptionRegex"))
        row = next(i for i, a in enumerate(acts) if desc(a, "resourceId") == "tl_chat_row")
        before_menu = [i for i in later if i < menu]
        in_circle = [i for i in later if menu < i < row]
        self.assertTrue(click("tl_ring_later") and click("tl_ring_later")[0] < before_menu[0])
        self.assertTrue(any(i < before_menu[-1] for i in click("tl_bbl_later")))
        self.assertTrue(any(menu < i < in_circle[0] for i in click("tl_fsi_later")))
        self.assertTrue(any(menu < i < in_circle[0] for i in click("tl_bbl_later")))
        self.assertTrue(any(menu < i < in_circle[0] for i in click("tl_mc_update_later")))
        for k in ("tl_ring_later", "tl_bbl_later", "tl_fsi_later", "tl_mc_update_later", "tl_update_later"):
            for i in click(k):
                self.assertTrue(acts[i].get("optional"), k)

    def test_lint_checks_resource_id_regex(self):
        ids = {"tl_ring_later", "tl_bbl_later"}
        ok = [{"actions": [{"eventType": "WAIT_FOR_ELEMENT", "delayTime": 10,
                            "elementDescriptors": [{"resourceIdRegex": "^tl_(ring|nope)_later$"}]}]}]
        bad = [{"actions": [{"eventType": "WAIT_FOR_ELEMENT", "delayTime": 10,
                             "elementDescriptors": [{"resourceIdRegex": "^tl_(gone|nope)_later$"}]}]}]
        self.assertEqual(robo_lint.lint(ok, ids), [])
        self.assertIn("matches no Semantics identifier", "\n".join(robo_lint.lint(bad, ids)))


CAT_PIN = [
    {"id": "houji", "brand": "Xiaomi", "name": "Xiaomi 14", "form": "PHYSICAL",
     "supportedVersionIds": ["34", "35"], "tags": []},
    {"id": "OP4F39L1", "brand": "OPPO", "name": "OPPO phone", "form": "PHYSICAL",
     "supportedVersionIds": ["33", "34"], "tags": []},
    {"id": "oldie", "brand": "X", "form": "PHYSICAL", "supportedVersionIds": ["30"],
     "tags": ["deprecated=30"]},
]


class Tl2SpecialSetsTest(unittest.TestCase):
    def test_pinned_devices_newest_level(self):
        devs, rep = special_sets.pin_devices(CAT_PIN, ["OP4F39L1", "houji"])
        self.assertEqual(devs, [
            "model=OP4F39L1,version=34,locale=en,orientation=portrait",
            "model=houji,version=35,locale=en,orientation=portrait"])
        self.assertEqual(special_sets.SETS["notif-closed-real"]["pin"], ["OP4F39L1", "houji"])
        self.assertEqual(special_sets.SETS["eea-consent"]["pin"], ["houji"])

    def test_missing_or_deprecated_model_is_skipped_never_guessed(self):
        devs, rep = special_sets.pin_devices(CAT_PIN[:1] + CAT_PIN[2:], ["OP4F39L1", "houji", "oldie"])
        self.assertEqual(devs, ["model=houji,version=35,locale=en,orientation=portrait"])
        joined = "\n".join(rep)
        self.assertIn("OP4F39L1: NOT in the live Test Lab catalog", joined)
        self.assertIn("oldie: deprecated", joined)
        # catalog query failed -> the static fallback list
        devs, rep = special_sets.pin_devices([], ["houji"])
        self.assertEqual(devs, ["model=houji,version=35,locale=en,orientation=portrait"])
        self.assertIn("STATIC", rep[0])

    def test_dry_run_plan_shows_cost_decision_and_command(self):
        devs, _ = special_sets.pin_devices(CAT_PIN, ["OP4F39L1", "houji"])
        md = special_sets.plan_md("notif-closed-real", devs, True, "within quota", True)
        self.assertIn("DRY RUN", md)
        self.assertIn("no quota used", md)
        self.assertIn("**2P+0V**", md)
        self.assertIn("Quota decision: **OK** — within quota", md)
        self.assertIn("-f device_set=notif-closed-real", md)
        for d in devs:
            self.assertIn(d, md)
        md = special_sets.plan_md("eea-consent", devs[1:], False,
                                  "physical quota: 5 used in the last 24h + 1 wanted > 5/day", True)
        self.assertIn("**1P+0V**", md)
        self.assertIn("Quota decision: **STOP**", md)
        self.assertIn("Do not consent", md)

    def test_cli_devices_and_plan(self):
        import io
        import tempfile
        from contextlib import redirect_stderr, redirect_stdout
        with tempfile.TemporaryDirectory() as td:
            cat = os.path.join(td, "catalog.json")
            json.dump(CAT_PIN, open(cat, "w"))
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                special_sets.main(["devices", "--set", "eea-consent", "--catalog", cat])
            self.assertEqual(out.getvalue().split(), ["model=houji,version=35,locale=en,orientation=portrait"])
            phys = os.path.join(td, "phys.txt")
            open(phys, "w").write(out.getvalue())
            out = io.StringIO()
            with redirect_stdout(out):
                special_sets.main(["plan", "--set", "eea-consent", "--phys", phys,
                                   "--quota-ok", "true", "--why", "within quota", "--dry"])
            self.assertIn("**1P+0V**", out.getvalue())

    def test_env_flag_survives_commas_and_delimiters(self):
        f = special_sets.env_flag({"tl_phone": "017", "tl_password": "a,b=c", "tl_run": "1-1"})
        self.assertEqual(f, "^|^tl_phone=017|tl_password=a,b=c|tl_run=1-1")
        f = special_sets.env_flag({"tl_phone": "017", "tl_password": "p|q", "tl_run": "1-1"})
        self.assertTrue(f.startswith("^~^"))
        self.assertEqual(special_sets.env_flag({"a": "|~`%#!;"}), "")


LOG_EEA_PASS = """12-26 22:00:01.000  900  930 I UserMessagingPlatform: Use new ConsentDebugSettings.Builder().addTestDeviceHashedId("33BE2250B43518CCDA7DE426D04EE231") to set this as a debug device.
12-26 22:00:09.000  900  930 I flutter : ASSISTO_UMP status=obtained debugEea=false form=true updated=true
12-26 22:00:10.000  900  930 I flutter : ASSISTO_AD_REQ npa=1 consent=obtained
12-26 22:01:10.000  900  930 I flutter : ASSISTO_AD_REQ npa=1 consent=obtained
"""


class Tl2EeaCheckTest(unittest.TestCase):
    def test_pass_after_decline(self):
        v, f = special_sets.eea_verdict(LOG_EEA_PASS)
        self.assertEqual(v, "PASS")
        self.assertEqual((f["ad_requests"], f["npa1"], f["npa0"]), (2, 2, 0))
        self.assertEqual(f["ump_test_hash"], ["33BE2250B43518CCDA7DE426D04EE231"])

    def test_any_personalised_request_fails(self):
        v, f = special_sets.eea_verdict(LOG_EEA_PASS + "I flutter : ASSISTO_AD_REQ npa=0 consent=obtained\n")
        self.assertEqual(v, "FAIL")
        self.assertEqual(f["npa0"], 1)

    def test_inconclusive_states(self):
        no_req = "\n".join(l for l in LOG_EEA_PASS.splitlines() if "AD_REQ" not in l)
        self.assertEqual(special_sets.eea_verdict(no_req)[0], "NO_AD_REQUEST")
        not_eea = "I flutter : ASSISTO_UMP status=notRequired debugEea=false form=true updated=true\n"
        self.assertEqual(special_sets.eea_verdict(not_eea)[0], "NO_CONSENT_FORM")
        self.assertEqual(special_sets.eea_verdict("")[0], "NO_CONSENT_FORM")

    def test_eea_robo_script(self):
        doc = json.load(open(os.path.join(HERE, "robo_eea_consent.json")))
        ids = robo_lint.flutter_ids(os.path.join(ROOT, "app", "lib"))
        self.assertEqual(robo_lint.lint(doc, ids), [])
        acts = doc[0]["actions"]

        def desc(a, key):
            return "".join(d.get(key, "") for d in a.get("elementDescriptors", []))

        submit = next(i for i, a in enumerate(acts) if desc(a, "resourceId") == "tl_login_submit")
        dnc = [i for i, a in enumerate(acts) if a["eventType"] == "VIEW_CLICKED"
               and "Do not consent" in desc(a, "textRegex")]
        self.assertEqual(len(dnc), 1)
        self.assertGreater(dnc[0], submit)
        self.assertFalse(acts[dnc[0]].get("optional", False))   # no form = no check
        self.assertNotIn("Accept all", json.dumps(acts))           # never consents
        self.assertNotIn("tl_chat_voice_call", json.dumps(acts))   # no call in this script

    def test_cli_results_table_and_verdict(self):
        import io
        import tempfile
        from contextlib import redirect_stderr, redirect_stdout
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "houji-35-en-portrait"))
            open(os.path.join(td, "houji-35-en-portrait", "logcat"), "w").write(LOG_EEA_PASS)
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(io.StringIO()):
                rc = special_sets.main(["eea", "--results", td, "--verdict"])
            self.assertEqual(rc, 0)
            self.assertIn("**PASS**", out.getvalue())
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(special_sets.main(["eea", "--results", os.path.join(td, "none"),
                                                    "--verdict"]), 1)


def _nl(o):
    return "12-26 22:00:00.000  1  2 I TL_NOTIF: " + json.dumps(o) + "\n"


class Tl2NotifCheckTest(unittest.TestCase):
    def test_pass_needs_r1_and_r2_never_r3(self):
        log = (_nl({"kind": "home", "ok": True})
               + _nl({"kind": "check", "case": "R1_home", "posted": True, "shade": True, "ok": True})
               + _nl({"kind": "check", "case": "R2_push", "posted": True, "shade": False, "ok": True})
               + _nl({"kind": "check", "case": "R3_force_stop", "posted": False, "shade": False, "ok": False}))
        v, checks = special_sets.notif_verdict(log)
        self.assertEqual(v, "PASS")
        self.assertFalse(checks["R3_force_stop"]["ok"])
        bad = log.replace('"case": "R2_push", "posted": true, "shade": false, "ok": true',
                          '"case": "R2_push", "posted": false, "shade": false, "ok": false')
        self.assertEqual(special_sets.notif_verdict(bad)[0], "FAIL")
        self.assertEqual(special_sets.notif_verdict(_nl({"kind": "home", "ok": False}))[0], "FAIL")
        self.assertEqual(special_sets.notif_verdict("nothing here")[0], "NO_RESULTS")

    def test_probe_source_does_what_the_plan_says(self):
        base = os.path.join(HERE, "notif_closed")
        kt = open(os.path.join(base, "uiprobe", "src", "main", "java", "com", "assisto", "tl",
                               "notifprobe", "NotifClosedTest.kt")).read()
        for needle in ("pressHome()", "am kill $pkg", "am force-stop $pkg", "openNotification()",
                       "By.textContains(title)", "dumpsys notification --noredact",
                       '"/reminders/"', 'http("DELETE", "/reminders/$id/")', "TL_NOTIF",
                       "tl_ring_later", "tl_bbl_later", "tl_fsi_later", "Do not consent"):
            self.assertIn(needle, kt)
        self.assertNotIn("Log.i(\"TL_NOTIF\", password", kt)
        gradle = open(os.path.join(base, "uiprobe", "build.gradle.kts")).read()
        self.assertIn('experimentalProperties["android.experimental.self-instrumenting"] = true', gradle)
        self.assertIn("uiautomator", gradle)


class Tl2WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.raw = open(os.path.join(ROOT, ".github", "workflows", "testlab.yml")).read()

    def step(self, name):
        i = self.raw.index("- name: " + name)
        j = self.raw.find("\n      - name:", i + 1)
        return self.raw[i:j if j > 0 else None]

    def test_probe_runs_only_for_its_set_and_carries_the_marker(self):
        run = self.step("Run the closed-app probe on the phones (instrumentation)")
        self.assertIn("[quota ${{ steps.devs.outputs.np }}P+0V]", run)
        self.assertIn("steps.quota.outputs.go == 'true' && inputs.device_set == 'notif-closed-real'", run)
        self.assertIn("--type instrumentation", run)
        self.assertIn('while read -r d; do', run)          # one matrix per phone
        self.assertIn("add-mask", run)
        robo = self.step("Run Robo on the matrix")
        self.assertIn("inputs.device_set != 'notif-closed-real'", robo)
        # the probe is BUILT in a dry run too (proof it compiles, no quota)
        build = self.step("Build the closed-app probe")
        self.assertIn("steps.pre.outputs.run == 'true'", build)
        self.assertNotIn("quota", build.split("run:")[0])

    def test_eea_set_uses_its_script_and_both_get_a_plan(self):
        fill = self.step("Fill the Robo script")
        self.assertIn("tools/testlab/robo_eea_consent.json", fill)
        self.assertIn('open(os.environ["ROBO_SRC"])', fill)
        self.assertIn("special_sets.py plan --set", self.step("Daily quota guard"))
        self.assertIn("special_sets.py devices --set", self.step("Device catalog -> matrix"))
        verdict = self.step("Verdict (any device not PASS = red)")
        self.assertIn("special_sets.py eea --results res_physical --verdict", verdict)
        self.assertIn("special_sets.py notif --results res_physical --verdict", verdict)
        self.assertIn("robo_lint.py tools/testlab/robo_eea_consent.json", self.raw)

    def test_quota_guard_counts_the_probe_step(self):
        since = quota_guard.parse_time("2026-12-26T00:00:00Z")
        jobs = [{"run_id": 9, "run_attempt": 1, "name": "testlab", "steps": [
            {"name": "Run Robo on the matrix [quota 0P+0V]", "status": "completed",
             "conclusion": "skipped", "started_at": "2026-12-26T10:00:00Z"},
            {"name": "Run the closed-app probe on the phones (instrumentation) [quota 2P+0V]",
             "status": "completed", "conclusion": "success", "started_at": "2026-12-26T10:00:00Z"}]}]
        self.assertEqual(quota_guard.count(jobs, since)[:2], (2, 0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
