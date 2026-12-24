# Test Lab run plan — ready to fire once `GCP_TESTLAB_SA` exists

Brief H9 (`OWNER_NEEDS_TO_9_BN.md`). Docs only: nothing here changes code or workflows. Gaps that block or limit a run are listed in §7 with exact fixes. None are implemented here.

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

**Inputs of `e2e.yml` that matter here:** `testlab` (boolean). `group` is ignored by the Test Lab job, which always builds `REALITY_ONLY=e2e` (see gap G1).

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

So `OWNER_NEEDS_TO_9_BN.md` line "[TL] → phone up to 8 in every app row" holds **only after G1 + G2**. With today's workflows the secret unlocks Test Lab evidence for **12 rows** (+ partial Robo evidence for 2, 3, 5, 55).

---

## 6. Expected minutes per run

| Run | Wall clock (GitHub job) | Device-minutes in Test Lab | Spark tests |
|---|---|---|---|
| `testlab.yml` smoke | ~15–20 min (setup ~3, APK ~1, catalog ~1, matrix queue 1–10 + Robo 5 per device in parallel, logcat + summary ~2) | ~3 × 6 = ~18 | 2P + 1V |
| `testlab.yml` full, spark | ~20–30 min (12 devices in parallel, queueing dominates) | ~12 × 6 = ~72 | 4P + 8V |
| `e2e.yml` testlab, group e2e | ~50–70 min (debug APK + androidTest build ~25–35, tunnel + backend ~3, instrumentation up to `--timeout 25m`) | ~3 × 15–25 = ~45–75 | 3P |
| After G1: one bundle | ≤ 80 min (build ~30 + test ≤ 45 min; 45 min is the per-test maximum on physical devices, verify) | ~3 × 45 = ~135 | 3P |

Bundle rotation after G1 (one bundle per night, 3P each, leaving 2P for a release smoke):

| Night | Bundle (comma list of `REALITY_ONLY` groups) | Rows |
|---|---|---|
| 1 | `e2e` (today's default) | 1, 2, 4, 6, 8, 10, 13, 21, 48, 49, 52, 55 |
| 2 | B1: `start,payproof,bizasst,crmsec,privrows` | 7, 14, 15, 16, 17, 21, 25, 26, 30 |
| 3 | B2: `start,agentvoice,wakeads,photofood,mktmarket` | 16, 19, 20, 22, 23, 24, 37, 54 |
| 4 | B3: `start,jobtravel,cvmock,quranproof,learncert,ridefood` | 27, 28, 29, 31, 32, 34, 43 |
| 5 | B4: `start,relrows,adminfeed,bloodguide,wedfarm,itag,row60,kidaudio` (+ ldg4) | 33, 35, 36, 38, 39, 40, 42, 44, 45, 46, 51, 59, 60 |

Split any bundle that runs past 40 min on the emulator into two. Group names are the `e2e.yml` `group` options with `+` written as `,` (`reality_all_test.dart` splits `REALITY_ONLY` on commas; `start` = onboarding/sign-in, once per bundle). Confirm each name there before the first bundle run.

---

## 7. Gaps found (not implemented — exact fixes)

| # | Gap | Effect | Exact fix |
|---|---|---|---|
| **G1** | `e2e.yml` job `testlab` hard-codes `--dart-define=REALITY_ONLY=e2e` and ignores the `group` input | Only 12 rows can get Test Lab proof; the 35 "after G1" rows cannot | Pass the group (`${{ inputs.group }}` with `+` → `,`; a bundle variable for the schedule) into the Test Lab build's `REALITY_ONLY` instead of the fixed `e2e`; raise `--timeout 25m` to ≤ `45m`; make `proof.py`'s rows the summary |
| **G2** | The nightly schedule always runs the Test Lab leg (3 physical) and there is no off-switch or quota guard | A manual `full` run plus the nightly leg = 7P > 5 → one of them fails on quota. No way to rotate bundles | Gate the leg with a repo variable, e.g. `if: … && vars.TESTLAB_NIGHTLY != 'off'`, and pick the night's bundle from `vars.TESTLAB_BUNDLE` (or day-of-year mod 5) |
| **G3** | `e2e.yml` Test Lab leg has **no `--results-bucket`**; only `testlab.yml` takes `results_bucket` | With the recommended least-privilege SA (`TESTLAB_SETUP.md` path (খ): Test Lab Admin + Tool Results Editor + own bucket), writing to or reading from the **default** Test Lab bucket is likely denied → no `results.json` → leg red | Add `--results-bucket "${{ vars.TESTLAB_BUCKET }}"` when set (and read logcat or results from it); same variable for `testlab.yml` as default |
| **G4** | Robo summary has no board-row map, and the Robo callee ("Call Proof Test B") never answers | Robo can only evidence rows 55 and 2, and part of 3 and 5; the lead maps rows by hand (§5) | Add a `ROWS = [55, 2, 3]` line to `summarize.py` output; for row 3 keep the owner two-phone test as the only full proof |
| G5 | Virtual pick is run with `--abi x86_64` when the x86 APK exists, and the same call filters **physical** devices by x86 too | Covered-API set is computed without the real physical picks → virtual picks may repeat a physical API level (wasted quota) — only with an `android.yml` run id that has the emu APK | Compute the physical picks once (arm64) and pass the covered API levels to the virtual call |
| G6 | The instrumentation leg depends on a Cloudflare **quick tunnel** (trycloudflare, no SLA) | "no tunnel URL" → leg red for an infrastructure reason | Retry once by hand; long-term a fixed tunnel or a staging URL |
| G7 | `--directories-to-pull /sdcard/Android/data/com.assisto.assisto/files` is untested on Android 11+ devices (scoped storage) | If nothing comes back: "no results.json from …" → red with no product failure | Verify on day 0's nightly run; if empty, write `results.json` to `/sdcard/Download/` or use Test Lab's test-output directory |
| G8 | Artifacts kept 2 days; GitHub artifact storage hit its quota earlier (board, 16 Nov) | Evidence can vanish before qboard records it | Write the run URL and summary table into the board row the same day (the job summary survives) |
| G9 | Robo logs in to **live** with password + `tl_*` Semantics ids | Fails if the published APK predates the `tl_*` ids (now in `app/lib`), or if live login by password is blocked or rate-limited for Google's device IPs | If the smoke fails at login, re-run with `apk_source=<android.yml run id>` of current main; keep account A password login enabled |

**Nothing blocks day 0's smoke.** `testlab.yml` has everything it needs once the three secrets exist and the bucket (path খ) is created. G2 matters from day 1, G3 possibly from the first nightly run, and G1 decides whether the secret unlocks 12 rows or 47.
