# CCTV finish — part A (cctv-a), 24 Dec 2026

Owner order `~/owner_inbox/004_core_features_best.md` section A. This file covers part **CCTV-A**:
Imou, EZVIZ, DoLynk, the one CCTV tile, past clips, data caps, the plan buy button and 7-day trial,
and Guard Box. Part **CCTV-B** (another helper) covers AI alert accuracy, night quality, 4/9 grid
speed and the Verkada / Hik-Connect / Imou Life benchmark. Hikvision/Dahua **direct** (LAN, mockup 03)
is on `ci/merge-03-06` and is not repeated here.

Sources read: `CCTV_AUDIT_3NOV_BN.md`, `CCTV_GAP_TO_100_BN.md`, `IMOU_REAL_TEST_BN.md`,
`PLAY_DECL_GUARDBOX_BN.md`, `CCTV_DEVICES_COST_BN.md`, `OWNER_NEEDS_TO_9_BN.md` row 9,
`PLAN_FULL_ORDER_24DEC.md` P1-1..3, `VISION_GAP_24DEC_BN.md` row 13, `QUALITY_BOARD_BN.md` row 9
(CCTV = **5**: phone 5, speed 7, design 8, Bangla 7, reliability 7, privacy 7), and the code
(`backend/core/logic/cctv_connect/*`, `logic/imou.py`, `logic/ezviz.py`, `cctv_connect_views.py`,
`cctv_traffic*.py`, `cctv_cap.py`, `logic/cctv_plan.py`, `cctv_plan_service.py`, `watchman_views.py`,
`app/lib/screens/watchman/*`, `app/lib/billing/cctv_plan_screen.dart`, `app/lib/plans_v2/*`).

Status words: **done** = code + tests on main; **built now** = on this part's branches, CI-tested
with fakes and recorded fixtures; **owner** = needs the owner's real camera, account, money or a
decision; **mockup** = visible change waiting for the owner's yes.

## 1. Every open item

| # | Item | Status before | What was still open | Plan / result | Branch |
|---|---|---|---|---|---|
| A1 | Imou live | done (HLS `bindDeviceLive`, OAuth user HLS→RTSP fallback, metered, 2 GB quota count) | real camera never run | owner 10-min test T1 | — |
| A2 | Imou recordings (past clips) | done (imou-rt: day list + HLS SD/cloud playback, metered) | real camera | owner test T1 step 5 | — |
| A3 | Imou alerts | done (signed callback, OAuth poll fallback, real-test log) | real camera; Imou OAuth ticket 483 | owner test T1 step 6; ticket = owner | — |
| B1 | EZVIZ live | done (`/api/lapp/v2/live/address/get` HLS, metered) | real camera | owner test T2 | — |
| B2 | EZVIZ recordings (past clips) | **missing** — `recordings()` only on Imou; the day list answered "unsupported" | adapter + endpoint | **built now:** `/api/lapp/video/by/time` (recType 2 = SD/disk, one device day, midnight clamp, offline/empty honest) + sim + recorded fixture | a1 |
| B3 | EZVIZ alerts | done (poll every minute; push needs EZVIZ "message subscription" approval) | not in the owner's real-test log | **built now:** poll writes the "alert" line (latency, person, photo) | a1 |
| C1 | DoLynk live / playback / evidence clip / cloud plan | done (dolynkreal, 9 Nov) | real device; DoLynk company verification | owner test T3 | — |
| C2 | DoLynk recordings (past clips) | **missing** (same as B2) | adapter | **built now:** Open IoT + Open ARC "Searching for Local Device Videos" day list (no recording = empty day) + ARC sim + fixture | a1 |
| C3 | DoLynk alerts | done (signed push, poll fallback) | not in the owner's real-test log | **built now:** cloud-event ingest writes the "alert" line (DoLynk, Hik-Connect, Imou OAuth poll) | a1 |
| C4 | DoLynk playback metering | **missing** — Dahua playback was not metered (Imou/EZVIZ only) | money leak | **built now:** metered like Imou/EZVIZ; the cap's 402 applies | a1 |
| C5 | Brand free-quota counter | only Imou traffic counted; cloud live (vendor_live) never counted | Owner Admin card under-reports EZVIZ / DoLynk | **built now:** QUOTA_PROVIDER map; a playback / live counted once, at its end, from the watched seconds | a1 |
| D1 | One CCTV tile | sidebar: one tile (gap-cctv D3) | **home shortcut picker still offers BOTH "CCTV" and "Shop Box"** (`home_quick_buttons.dart` catalog `shop_box` + home v2 `watchman`) — two tiles for one job | **built now:** Shop Box never offered on its own; a saved Shop Box shortcut becomes the CCTV tile in the same place. Home layout unchanged | a2 (**mockup 47**) |
| E1 | Past clips for every brand | Imou only; screen words say "Imou" | EZVIZ / Dahua owners see no entry | server: new field `recordings_brand` (old `cloud_playback` stays Imou-only so old apps never show Imou words for EZVIZ); app: brand-neutral words with the brand name | server a1, app a2 (**mockup 46**) |
| F1 | Data caps per plan + honest meter | done: relay 0.3 GB + 50 AI checks per camera (trial 0.1 GB + 10), pooled per account, extra packs, meter shows vendor-cloud estimate ("estimate") | (a) enforcement switch `limits_owner_confirmed` is still OFF (meter counts, nothing stops); (b) DoLynk not in the meter's playback path (fixed C4) | (a) **owner decision** (owner said YES on 3 Nov 10:40; one switch in Owner Admin → Pricing → cctv_plan). The profit table now says `worst_case_guaranteed: false` until it is on | a1 (flag) |
| G1 | Plan buy button + 7-day trial | done: CctvLockedSheet / CctvPlanScreen, Play verify + RTDN, trial once per shop, EZVIZ out of trial (owner 17 Nov) | (a) `on_sale` OFF until the Play products exist (Play frozen while the FSI declaration is in review); (b) **DoLynk costs were not in the 40 % check** | (a) owner; (b) **built now:** "dahua" row in the profit table and trial rows (assumed worst case 3 USD/device/year + 0.4 USD/GB until the owner reads the real DoLynk price); worst row stays 40.9 % (EZVIZ); Profit Guard warning `cctv_trial_below_40` | a1 |
| H1 | Old phone = camera + Guard Box (old phone reads a shop IP camera) | built; phone-camera path live in test builds (emulator 10/10, `phonecam_fgs_flow`); Guard Box IP mode behind `guard_box_mode` (OFF) | Play camera foreground-service declaration + 30 s video; overnight two-phone test; Guard Box switch | owner (`PLAY_DECL_GUARDBOX_BN.md`); owner test T4 | — |

Nothing in part A needs a migration (all state lives in existing JSON fields).

| E2 | Past clips kept as evidence (owner decision 016 with the yes on 46) | a watch by the owner deleted the server copy | evidence could be lost after one view | **built now:** a watch is only noted; the clip stays until its keep time (24 h / 30 days with Premium AI / the add-on's days) or the OWNER deletes it (`DELETE shop/events/<id>/clip`, asked inline first); "Save to phone" (animated GIF of the decrypted frames to the gallery, on the tap only); the line on Past clips and in the player says so; migration 0210 (status "deleted", choices only) | a2 |

## 2. Branches

- **`ci/cctv-a1`** — server only, nothing visible: B2, B3, C2–C5, E1 server field, F1 flag, G1(b),
  fixtures, sims, `backend/core/tests_cctv_a.py`. Merge-ready after green.
- **`ci/cctv-a2`** — app: one tile (D1) + brand-neutral past clips (E1 app) + evidence kept until
  expiry / owner delete + save to phone (E2). Owner said YES to mockups **46** and **47** (inbox 016).
  Tested head: `ci/cctv-a2-arb` (= a2 + its ARB proposal applied; CI-only, never merged).

## 3. What only the owner can do

1. Real-camera tests — `CCTV_OWNER_10MIN_TESTS_BN.md` (T1 Imou, T2 EZVIZ, T3 Dahua DoLynk,
   T4 Guard Box, T5 data cap + plan).
2. Owner Admin → Pricing → cctv_plan: switch **limits_owner_confirmed** ON (caps really stop relay
   at 100 %; SOS, alerts and evidence never stop). Recommended — it is what makes the 40 % worst case
   true.
3. DoLynk console → Service Packages: read the real device fee and traffic price, type them in
   `dolynk_device_usd_year` / `dolynk_traffic_usd_gb`, tick `dolynk_cost_verified`. If a red
   "cctv_below_40" / "cctv_trial_below_40" warning appears, tell the agent (price or trial change).
4. Play Console (after the FSI review): create `cctv_plan` (base plans c01–c10, offer `trial-7d`),
   then switch `on_sale` ON. Guard Box: camera-FGS declaration + video, then `guard_box_mode` ON (after T4 passes).
5. Mockups 46 and 47: yes / no.
6. Imou ticket 483 (OAuth), EZVIZ message-subscription application, DoLynk company verification.
