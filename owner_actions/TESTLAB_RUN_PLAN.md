# Test Lab run plan — ready to fire once `GCP_TESTLAB_SA` exists

Brief H9 (`OWNER_NEEDS_TO_9_BN.md`). Gaps are in §7. **Update 24 Dec (branch `ci/testlab-gaps`):** G1, G2, G3, G5 and G8 are fixed, plus the exit-10 bug that day 0 found (G11). G4 is fixed in the summary. G6, G7, G9 and G10 are still open. The secret `GCP_TESTLAB_SA` exists since 24 Dec 15:26 UTC (Editor role for now; the least-privilege list is in §8). Day-0 smoke and its root cause: §9.

Sources: `.github/workflows/testlab.yml`, `.github/workflows/e2e.yml` (job `testlab`), `tools/testlab/pick_devices.py`, `tools/testlab/robo_mycircle.json`, `tools/e2e/proof.py` (flow → board-row map), `owner_actions/TESTLAB_SETUP.md`, `owner_actions/E2E_PROOF_BN.md`, `owner_actions/QUALITY_BOARD_BN.md`. `perf2gb.yml` and `startspeed.yml` mention Test Lab but do not use it.

---

## 0. TL;DR — the one command

Once the owner has finished `TESTLAB_SETUP.md` steps 1, 3 and 4, the lead runs this one command:

```bash
gh workflow run testlab.yml -R ArifSarkar247/assisto \
  -f apk_source=latest-published -f device_set=smoke -f robo_timeout=300s \
  -f plan=spark -f results_bucket=gs://assisto-247-testlab
```

- If the owner chose setup path (ক) (Editor role, no own bucket), use `-f results_bucket=` (empty).
- **Plan only first (no quota):** add `-f dry_run=true` to the same command. It picks the devices from the live catalog and prints the quota decision, but starts no matrix. To read a past run's per-device logs without spending anything: `-f dry_run=true -f inspect_gs=gs://<test-lab bucket>/<results dir>`.
- Pre-check, which shows secret names only and never values: `gh secret list -R ArifSarkar247/assisto | grep -E 'GCP_TESTLAB_SA|CALL_PROOF_A_(PHONE|PASSWORD)'`. All three must be listed.
- The run takes about 15–20 min. Read the job summary table, which has one PASS/FAIL row per device. Nothing else needs to be fired by hand on day 0, because the nightly `e2e.yml` schedule runs the instrumentation leg on its own (§3).

---

## 1. What exists today (two Test Lab entry points)

| | `testlab.yml` — "Test Lab (Robo + devices)" | `e2e.yml` job `testlab` |
|---|---|---|
| Trigger | manual `workflow_dispatch` only | **nightly schedule** (`0 21 * * *` UTC = 03:00 Dhaka) **and** manual with input `testlab=true` |
| Test type | Robo + Robo script `robo_mycircle.json` | instrumentation (`integration_test/reality_all_test.dart`, `REALITY_ONLY=e2e`) |
| APK | `latest-published` (live APK from `api.lifeassisto.com/api/v1/app/latest`) or an `android.yml` run id | debug APK built in the job, pointed at a throw-away CI backend through a Cloudflare quick tunnel |
| Backend | **live** production, test account A (`CALL_PROOF_A_*`) | throw-away Django + CI fakes (AI, SMS code, Places, push), demo data only |
| What it does | language → login (A) → skip onboarding → close background guide → My Circle → chat "Call Proof Test B" → type + send → voice call → hang up | the 8+ E2E proof flows (e2e1–e2e9 incl. e2e2c/r/l/m) |
| Devices | live catalog → `pick_devices.py`; smoke = 2 physical + 1 virtual; full = capped by `plan` (spark 4P + 8V, blaze 12P + 11V) | live catalog → `pick_devices.py --set smoke --max-physical 3` → **3 physical**, no virtual |
| Output | job summary table + artifact `testlab-summary` (2 days) | `tools/e2e/proof.py` per phone (flows → board rows) + artifact `e2e-proof-testlab` (2 days) |
| Red when | any device not PASS | any phone missing `results.json` or any flow failing |
| Needs | `GCP_TESTLAB_SA`, `CALL_PROOF_A_PHONE`, `CALL_PROOF_A_PASSWORD` | `GCP_TESTLAB_SA` only (otherwise it prints "NOT RUN" and the leg is skipped, not red) |

**Inputs of `testlab.yml`:** `apk_source` (default `latest-published`), `device_set` (`smoke`|`full`), `robo_timeout` (default `300s`, max 45m physical), `plan` (`spark`|`blaze`), `results_bucket` (optional `gs://…`).

**Inputs of `e2e.yml` that matter here:** `testlab` (boolean), `group` (now honoured, G1), `testlab_groups` (several groups, Test Lab leg only), `testlab_bucket` (G3), `testlab_dry_run` (plan only). Repo variables: `TESTLAB_NIGHTLY` (`off`), `TESTLAB_BUNDLE`, `TESTLAB_BUCKET`, `TESTLAB_PLAN`, `TESTLAB_PHYSICAL_PER_DAY`, `TESTLAB_VIRTUAL_PER_DAY` (§7). testlab.yml also has `dry_run` and `inspect_gs`.

---

## 2. Quota (Spark, free) — the hard constraint

From `TESTLAB_SETUP.md`. **Verify the current numbers on https://firebase.google.com/docs/test-lab/usage-quotas-pricing before day 0**, because Google changes them:

| Plan | Physical | Virtual |
|---|---|---|
| Spark (free) | **5 tests / day** | **10 tests / day** |
| Blaze | first 30 device-min/day free, then about $5 per device-hour | first 60 device-min/day free, then about $1 per device-hour |

One "test" = one device in one matrix, whatever its length. The **daily window is Google's, not Dhaka midnight**. Read the reset time off the usage page once and write it here. Until it is known, treat the 03:00 Dhaka nightly run as part of the same quota day as manual runs fired the afternoon before.

**Spend per run:**

| Run | Physical | Virtual | Fits Spark day? |
|---|---|---|---|
| `testlab.yml` smoke | 2 | 1 | yes |
| `testlab.yml` full, plan=spark | up to 4 | up to 8 | yes **alone**; **no** together with the nightly e2e leg (4 + 3 = 7 > 5) |
| `e2e.yml` testlab (nightly or manual) | 3 | 0 | yes |
| smoke + nightly e2e | 5 | 1 | **exactly at the cap** — nothing else that day |

GitHub Actions minutes cost nothing (public repo).

---

## 3. Order: smoke → full → steady state

| Day | What | Command / trigger | Quota used | Purpose |
|---|---|---|---|---|
| **0** (secret added) | Robo **smoke** on the live APK | §0 command | 2P + 1V | proves secret, APIs, bucket, catalog, Robo ids on 2 BD brands (Samsung + first Chinese OEM in the catalog) + 1 low-API virtual |
| 0, 03:00 Dhaka | **nightly** instrumentation leg (automatic) | `e2e.yml` schedule | 3P | the E2E proof flows on 3 real phones → rows in §5 "now" |
| **1** | Robo **full** (spark caps) | `gh workflow run testlab.yml -R ArifSarkar247/assisto -f apk_source=latest-published -f device_set=full -f robo_timeout=300s -f plan=spark -f results_bucket=gs://assisto-247-testlab` | 4P + 8V | brand spread + every Android level 8–16 (API 26–36) that the catalog offers |
| 1, 03:00 | nightly leg would need 3P more → **over quota** | — | (3P) | **Fix G2 first** (pause the nightly leg for that one night). Without G2, the nightly leg fails with a quota error that night: expected, not a product failure, and it should be noted in STATUS |
| **2+** | steady state: nightly leg every night (3P) + **one** manual smoke on each new release candidate (2P + 1V) | schedule + `testlab.yml` smoke with `apk_source=<android.yml run id>` | ≤ 5P + 1V | release gate on real phones |
| after G1 | nightly **bundle rotation** (§6): e2e, B1, B2, B3, B4 on successive nights, 3P each | schedule (after the fix) | 3P / night | Test Lab proof for the 35 "after G1" rows in §5 |

Manual re-run of only the instrumentation leg, if the nightly one breaks on infrastructure: `gh workflow run e2e.yml -R ArifSarkar247/assisto -f testlab=true -f group=e2e`. This also runs the emulator leg. Do not fire it on a day the nightly leg already ran plus a smoke: that is 8P.

---

## 4. Device matrix — Bangladesh-common brands, Android 8–16, inside Spark

`pick_devices.py` picks from the **live** catalog. Every run prints "Test Lab catalog (live)" with each brand and "NOT in Test Lab" where missing. Rules:

- Brand priority (owner rule, BD market): Samsung → Xiaomi/Redmi/POCO → OPPO → vivo/iQOO → realme → OnePlus → Infinix/Tecno/itel → motorola → Google.
- Physical devices with arm64-v8a, not deprecated. Round-robin over brands, one model per brand per round. Each pick runs at the lowest API level it adds that is still uncovered.
- Then one virtual device per API level in 26–36 that is still uncovered (ARM images for the arm64 APK).

**Target matrix per run type:**

| Run | Physical (expected, catalog permitting) | Virtual | Android levels |
|---|---|---|---|
| smoke | 1 Samsung + 1 of Xiaomi/OPPO/vivo/realme (whichever the catalog has first) | 1, lowest uncovered level (normally API 26 = Android 8) | 3 levels |
| full / spark | 4: Samsung, Xiaomi, OPPO, vivo (or the next brands present) | up to 8, one per remaining level of 26–36 | aims at all 11 levels (Android 8–16); the run prints "API levels not covered" for any gap |
| e2e nightly | 3: same picker, `--set smoke --max-physical 3` → Samsung + first Chinese OEM (+ third pick if present) | — | 2–3 levels |

**What the catalog will not give** (from `TESTLAB_SETUP.md`): Walton, Symphony, Infinix, Tecno, itel are normally absent, and so is the owner's Realme 9i (ColorOS). Those stay on the owner's two-phone day (`OWNER_PHONE_DAY_BN.md`, phones ক = Realme, খ = Xiaomi/Samsung). Physical API 26–28 devices are scarce or deprecated in the catalog, so Android 8–9 coverage will come from virtual devices.

**Static fallback** (only if the catalog query fails): `a10` (Samsung Galaxy A10, API 29) and `oriole` (Pixel 6, API 33) + MediumPhone.arm 26/30/34 virtual.

---

## 5. Results → board rows (phone column)

Board ladder for column (১) "works end to end on a real phone": code/CI ≤ 4 · emulator scripted E2E green with run link ≤ 7 · **Test Lab real phone green ≤ 8** · 9–10 = plus the owner's two-phone test.

**Recommended evidence standard for "Test Lab green"** (lead's rule, not yet written into the board): the row's flows PASS on **every physical device of the run** (at least 2 brands), the run URL is written in the row the same day (artifacts expire in 2 days), and nothing in the summary says "skip".

**Mapping.** `proof.py` already maps instrumentation flows to rows. Robo has no row map (G4), so use this table:

| Route | Rows | Evidence |
|---|---|---|
| **Now: Robo** (`testlab.yml`) | 55 (start + login on each brand), 2 (send), 3 (call set-up only; the callee does not answer, so this is partial), 5 (home opens; partial) | Robo PASS per device; crash + top frame from logcat |
| **Now: nightly instrumentation** (`e2e.yml` testlab, group e2e) | 1 (e2e2, e2e2c/r/l/m, e2e7), 2 (e2e3, e2e9), 4 (e2e4), 6 (e2e5, e2e6), 8 (e2e7: personal expense only), 10 (e2e5), 13 (e2e6), 21 (e2e8), 48 (e2e3 view-once), 49 (e2e4), 52 (e2e1), 55 (e2e1) — **12 rows** | `e2e-proof-testlab` per phone (`proof.py`) |
| **After G1: single-device groups**, candidates; each group must first pass one Test Lab smoke | 7 payproof · 14/15/25/26 bizasst · 15/17 crmsec · 16/20 agentvoice · 16/21/26/30 privrows · 19/54 wakeads · 22/37 photofood · 23/24 mktmarket · 27/34 jobtravel · 28/29 cvmock · 31 quranproof · 32 learncert · 33/36/39 relrows · 35 itag (fake tag) · 38/51 adminfeed · 40/46 bloodguide · 42/44 wedfarm · 43 ridefood · 45 ldg4 · 59 kidaudio · 60 row60 — **35 rows** | same, per group |
| **No Test Lab route** (emulator console, adb root, modem SMS, fake GPS, two devices, or real hardware) | 3 (two-phone calls: calls2emu/gcall3), 5 (network shaping: homenet), 9 (camera, two devices), 11 (adb root, SIM swap), 12 (ST-906), 18 (modem SMS, notification listener), 41 (screen-off alarm on fake clock + geo), 47 (`cx-bubble.yml` has no Test Lab leg), 50 (two emulators + QR camera), 53 and 61 (fake GPS) — **11 rows** | owner phone day only. Test Lab can lift these to 8 only partly, or not at all |

12 + 35 + 11 = **58 rows** (56, 57 and 58 are not app rows).

So `OWNER_NEEDS_TO_9_BN.md` line "[TL] → phone up to 8 in every app row" does **not** hold yet. With G1 + G2 merged, the secret unlocks Test Lab evidence for **21 rows**, and for up to 46 after G10 (§7 coverage table). Without G1 + G2 merged it is 12 rows.

---

## 6. Expected minutes per run

| Run | Wall clock (GitHub job) | Device-minutes in Test Lab | Spark tests |
|---|---|---|---|
| `testlab.yml` smoke | ~15–20 min (setup ~3, APK ~1, catalog ~1, matrix queue 1–10 + Robo 5 per device in parallel, logcat + summary ~2) | ~3 × 6 = ~18 | 2P + 1V |
| `testlab.yml` full, spark | ~20–30 min (12 devices in parallel, queueing dominates) | ~12 × 6 = ~72 | 4P + 8V |
| `e2e.yml` testlab, group e2e | ~50–70 min (debug APK + androidTest build ~25–35, tunnel + backend ~3, instrumentation up to `--timeout 25m`) | ~3 × 15–25 = ~45–75 | 3P |
| After G1: one bundle | ≤ 80 min (build ~30 + test ≤ 45 min; 45 min is the per-test maximum on physical devices, verify) | ~3 × 45 = ~135 | 3P |

*Superseded 24 Dec:* the shipped rotation has 2 bundles (§7), because nights 2–5 below need G10 first. The original proposal (one bundle per night, 3P each, leaving 2P for a release smoke):

| Night | Bundle (comma list of `REALITY_ONLY` groups) | Rows |
|---|---|---|
| 1 | `e2e` (today's default) | 1, 2, 4, 6, 8, 10, 13, 21, 48, 49, 52, 55 |
| 2 | B1: `start,payproof,bizasst,crmsec,privrows` | 7, 14, 15, 16, 17, 21, 25, 26, 30 |
| 3 | B2: `start,agentvoice,wakeads,photofood,mktmarket` | 16, 19, 20, 22, 23, 24, 37, 54 |
| 4 | B3: `start,jobtravel,cvmock,quranproof,learncert,ridefood` | 27, 28, 29, 31, 32, 34, 43 |
| 5 | B4: `start,relrows,adminfeed,bloodguide,wedfarm,itag,row60,kidaudio` (+ ldg4) | 33, 35, 36, 38, 39, 40, 42, 44, 45, 46, 51, 59, 60 |

Split any bundle that runs past 40 min on the emulator into two. Group names are the `e2e.yml` `group` options with `+` written as `,` (`reality_all_test.dart` splits `REALITY_ONLY` on commas; `start` = onboarding/sign-in, once per bundle). Confirm each name there before the first bundle run.

---

## 7. Gaps — status after `ci/testlab-gaps` (24 Dec)

| # | Gap | Status | What changed |
|---|---|---|---|
| **G1** | e2e.yml Test Lab leg hard-coded `REALITY_ONLY=e2e`, ignored `group`; `--timeout 25m` | **FIXED** | `tools/testlab/tl_group.py` resolves the flows. By hand: the `group` input, or the new input `testlab_groups` (several groups, Test Lab leg only). Nightly: repo variable `TESTLAB_BUNDLE` (empty = `e2e` as before; `rotate` = the 2-bundle rotation below; or a literal list). Seeds come from the emulator job's own `E2E_EXTRA_SEED` expression, so the two jobs cannot drift. `backend_up.sh` runs several comma-separated seeds. The photofood, adminfeed and recovery env flags are mirrored. Emulator-only groups (gcall3, lk2emu, callmoney, homenet, trainproof, atproof/atnine/atbattery, sjproof) give **NOT RUN with the reason, never red**. `proof.py` runs once per group, and the summary shows each group's rows. `--timeout 45m`; job timeout 130 min |
| **G2** | No nightly off-switch, no quota guard | **FIXED** | Repo variable `TESTLAB_NIGHTLY=off` stops the **nightly** leg only (by hand still runs). `tools/testlab/quota_guard.py` runs in **both** Test Lab workflows before anything is spent. It sums the `[quota nP+mV]` marker in the spending step's name over every run of testlab.yml + e2e.yml whose step *started* in the last 24 h (rolling, so it also holds for any calendar day whatever Google's reset hour is). It stops when used + wanted > cap. Caps: `TESTLAB_PHYSICAL_PER_DAY` / `TESTLAB_VIRTUAL_PER_DAY` (default 5 / 10); `TESTLAB_PLAN=blaze` makes it report-only. An API error means NOT RUN (fail closed). Both spending jobs share the concurrency group `testlab-quota`, so no two spend at once (a third queued run replaces the pending one: it shows as cancelled, not red). Plan-only inputs: testlab.yml `dry_run`, e2e.yml `testlab_dry_run` |
| **G3** | e2e.yml leg had no `--results-bucket` | **FIXED** | e2e.yml input `testlab_bucket`; both workflows otherwise use the repo variable `TESTLAB_BUCKET`, else Test Lab's default bucket (`default` forces the default). Needed for the least-privilege SA (§8) |
| **G4** | Robo summary had no row map | **FIXED** (summary text) | testlab.yml summary header: rows 55 + 2 when every physical device passes; 3 and 5 partial only |
| G5 | x86 APK filtered the physical picks too | **FIXED** | Physical picks always use arm64. The virtual call gets `--cover-apis` (the levels the real picks cover). Unit test proves no repeated level (before: 4 repeated levels on the fixture catalog) |
| G6 | Cloudflare quick tunnel (no SLA) | open (doc) | Retry once by hand; long term a fixed tunnel or a staging URL |
| G7 | `--directories-to-pull …/files` untested on Android 11+ | open (doc) | Verify on the first green instrumentation run. If empty, write `results.json` to `/sdcard/Download/` or Test Lab's test-output directory. The proof summary now says "no results.json (see G7)" per phone |
| G8 | Evidence artifacts kept 2 days | **FIXED** | Job summary has the run link, devices and per-row proof. Small summary artifacts are kept **14 days**: `testlab-summary` (Robo) and `e2e-testlab-summary` (`tl-summary.md` + `e2e_proof*.json`). The bulk evidence stays at 2 days |
| G9 | Robo logs in to live with password + `tl_*` ids | open | Real passwords only from secrets (placeholders in the repo, masked, filled at run time). Day-0 finding: §9 |
| **G10** (new) | Most proof groups print `REALITY_NET` / `REALITY_NETSPEED` / `REALITY_SHADE` for the emulator host (airplane mode, slow network, shade). No Test Lab phone answers, so their offline steps fail | open | By hand they still run (offline steps fail honestly). Only host-free groups are in the nightly rotation (unit-tested). Fix: a Test Lab mode in those flows (skip the host-dependent steps with an honest "skip on Test Lab", like `e2e9_offline_first`), and allow those skips in `proof.py` for "Test Lab" labels |
| **G11** (new, day 0) | GitHub runs steps with `bash -e`: gcloud's exit 10 ("some failed") ended the step, so the virtual matrix never started, the gcloud log was not printed, and in e2e.yml results.json would not be copied | **FIXED** | `\|\| rc=$?` in both workflows; results are always copied and the proof step reports per phone |

### Row coverage once the key exists (phone column ≤ 8 by Test Lab)

| Stage | Rows with a Test Lab route | Which |
|---|---|---|
| Before these fixes | 12 (+ partial Robo 3, 5) | 1, 2, 4, 6, 8, 10, 13, 21, 48, 49, 52, 55 |
| **Now (G1 + G2 merged, `TESTLAB_BUNDLE=rotate`)** | **21** | the 12 above + 7, 14, 15, 19, 25, 26, 35, 54, 59 (host-free groups payproof, bizasst, wakeads, itag, kidaudio) |
| After G10 | up to 46 | + 16, 17, 20, 22, 23, 24, 27, 28, 29, 30, 31, 32, 33, 34, 36, 37, 38, 39, 40, 42, 43, 44, 46, 51, 60 (row 45 "ldg4" has no e2e.yml group) |
| Never on Test Lab | 11 | §5 "No Test Lab route" (owner phone day) |

Every new group must first be green once by hand (`gh workflow run e2e.yml -f testlab=true -f group=<g>`, 3P) before `TESTLAB_BUNDLE=rotate`. The rotation is `e2e` / `start+payproof start+bizasst start+wakeads start+itag start+kidaudio` (UTC day-of-year mod 2). Try the bundle once by hand with `-f testlab_groups="start+payproof start+bizasst start+wakeads start+itag start+kidaudio"`, because whether its seeds work together is unproven.

## 8. Least-privilege service account (replace Editor)

Checked 24 Dec against Google's docs: Firebase "Test Lab IAM permissions reference" (`firebase.google.com/docs/test-lab/android/iam-permissions-reference`) and Cloud IAM "cloudtestservice roles".

| Role ID | Why |
|---|---|
| `roles/cloudtestservice.testAdmin` (Firebase Test Lab Admin) | run tests + device catalog (`cloudtestservice.matrices.create/get/update`, `environmentcatalog.get`). It **already contains `cloudtoolresults.*`** (histories/executions/steps), so no separate Tool Results role is needed, plus `storage.buckets.create/get/update` and `storage.objects.create/get/list/delete` |
| `roles/firebase.analyticsViewer` (Firebase Analytics Viewer) | Google: "assign together with" each Test Lab role |
| *(bucket only, optional)* `roles/storage.objectAdmin` **on `gs://assisto-247-testlab` only** | explicit access to our own results bucket; testAdmin's storage permissions already cover project buckets |

Rules:
- With these roles **a results bucket of our own is required**. Google: tests on the *default* Firebase-created bucket need `roles/editor`. So create `gs://assisto-247-testlab` (asia-south1), then set the repo variable `TESTLAB_BUCKET=gs://assisto-247-testlab`. Both workflows pick it up (G3).
- Then remove `roles/editor` from `github-testlab@assisto-247.iam.gserviceaccount.com` and run one `dry_run=true` (no quota) to check auth + catalog.
- Google's caution: the Test Lab roles reach **all** Cloud Storage buckets of the Firebase project. This is still far less than Editor (no FCM, Firestore or IAM changes).
- Previous doc wording "Cloud Tool Results Editor" (`TESTLAB_SETUP.md` path খ) is not needed: testAdmin includes `cloudtoolresults.*`.

## 9. Day 0 (24 Dec): first real smoke, root cause, fixes

Run **51615027869** (testlab.yml smoke, live APK, default bucket) was red, 0/2. It spent **2 physical + 0 virtual** (the virtual matrix never started, G11). Console: https://console.firebase.google.com/project/assisto-247/testlab/histories/bh.8021012634d2499d/matrices/8988064220961125862. The logs were read without spending quota by the plan-only inspect runs 51618715043 / 51624718365 / 51629488595 (`dry_run=true`, `inspect_gs=…/tl-51615027869-1-physical`; the filled Robo script is never downloaded, test account A is redacted, and Robo's action log has every text field dropped).

| Device | Test Lab said | Real cause (log lines) | Fix |
|---|---|---|---|
| Samsung Galaxy A16 5G `a16x`, API 34 | Failed — Test failed to run | **The device image was still in Samsung's setup wizard.** `ActivityTaskManager: Skipping, user setup not complete: Task{… com.dti.amx.AfterWizardActivity}`, then `Robo: LaunchFailedException: App com.assisto.assisto failed to appear after 45124 milliseconds`. Assisto never reached the screen: not an app bug | `pick_devices.py` `EXCLUDE_MODELS = {a16x}` (reported in the catalog printout); the next Samsung model is picked |
| Xiaomi 14 `houji`, API 35 | Failed — Test failed to run | App started (`Displayed com.assisto.assisto/.MainActivity +275ms`). Robo script steps ran: language → **login OK** (`tl_login_submit` "লগইন" → onboarding `tl_onb_skip` "এড়িয়ে যান"). On the next screen (first-run **background guide**, a lazy `ListView`) the script ended with `roboscriptFinished: ELEMENT_NOT_FOUND`. Two script bugs: (1) `tl_oem_later` is **below the fold** on Xiaomi (a long autostart step list), so the optional wait missed it; (2) the menu step targeted Flutter's `"Open navigation menu"`, but the home_v2 menu's label is `hv2MenuA11y` = "Open menu" / "মেনু খুলুন". Also, the English tap did not register (`tl_lang_en` tap: screen 1 → 1; Continue was still "চালিয়ে যান"), so the app ran in Bangla. No crash, no ANR | `robo_mycircle.json`: on the guide, swipe up ×4 → tap `tl_oem_later` → swipe down ×4 (harmless on home); menu by `contentDescriptionRegex ^(Open menu\|মেনু খুলুন\|Open navigation menu)$` with a non-optional wait; English tap retried after a 2 s wait. The rest of the script uses ids or the contact name, so it no longer depends on the language |
| MediumPhone.arm, API 26 (virtual) | — (never started) | `bash -e` + gcloud exit 10 ended the step (G11) | `\|\| rc=$?` |

**Planned re-run (needs the lead's OK first):** not before **25 Dec ~15:35 UTC** (24 h after the day-0 smoke started). The rolling window then still holds the 24 Dec nightly (3P), so 3 + 2 = 5, which is allowed. On Google's Pacific day, the 25 Dec smoke (07:35 PT) and the 25 Dec nightly (~13:00 PT) also make 2 + 3 = 5. **ONE** smoke on branch `ci/testlab-gaps`: `gh workflow run testlab.yml -R ArifSarkar247/assisto --ref ci/testlab-gaps -f apk_source=latest-published -f device_set=smoke -f robo_timeout=300s -f plan=spark` (2P + 1V). Do a `-f dry_run=true` first: it shows the picked devices and the guard's decision. The quota guard refuses it automatically if the window would pass 5.

### Re-run 1 (24 Dec 21:14 UTC, lead approved): run 51666090491, still red 0/3, 2P + 1V

Devices: Galaxy A35 `a35x` (API 34) FAIL, Xiaomi 14 `houji` (API 35) FAIL, MediumPhone.arm (API 26, virtual) FAIL. All say "Test failed to run" with no crash. Console: https://console.firebase.google.com/project/assisto-247/testlab/histories/bh.8021012634d2499d/matrices/4661282954347609414
- What the fixes changed (from the Robo action log, inspect 51670522459): the exit-10 fix works (the virtual matrix ran). The English retry works ("Continue", "Log in", "Skip" are English now). Login and onboarding are OK on both phones. The a16x setup-wizard problem is gone (`a35x` launched).
- Still failing: on the background guide the 4 swipes ran, but `WAIT_FOR_ELEMENT tl_oem_later` did not find it. The crawler later tapped the same button, which Robo saw as `Button`, `contentDescription "Later"`, **no resourceName**. So `tl_oem_later` is not exposed as a resource id on that screen (unlike `tl_onb_skip` and `tl_login_*`). The script then stayed on the guide and ended `ELEMENT_NOT_FOUND` at the menu wait.
- Fix (`robo_mycircle.json`): after the id attempt, wait for and tap `contentDescriptionRegex ^(Later|পরে করব)$`. App-side follow-up (not done here): find out why `RoboId` on the guide buttons loses its identifier.
- Next: ONE smoke at or after **25 Dec 21:00 UTC**, with the lead's OK. The guard window then holds the 24 Dec nightly (3P), so 3 + 2 = 5.
