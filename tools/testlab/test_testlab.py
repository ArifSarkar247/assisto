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
        self.assertEqual(inputs["device_set"]["options"], ["smoke", "full"])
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
