# RESUME NOTE — Assisto paused 26 Dec 2026 ~13:45 Dhaka (owner orders 036–038)

Paused by owner order 036 (weekly Claude limit; usage 64% at pause). Do not start work until a new ~/owner_inbox file says RESUME. While ~/.assisto_usage_stop exists, start nothing.

**Live (main 0534ef45a + MIN_BUILD commit):** German A1-B2, English A1-A2, Quran Shikhi Q1-Q4, Ramadan 2027, vault phases 1+2 (77 on for 10450+), trains 25-37 (CCTV A/B/C/D, Market, career, family ledger, legacy, tracker wizard, train/travel, remote support + meetings [meetings on for 10448+], minute_jobs fold, speed fixes, SOS netswitch, city/blood gaps, 79-84 screens). Switches on for internal+closed from 10456: task_calendar (79), shop_offers_public (80, no Boost), sales_setup_interview (81), vehicle_safe_sale (84). App consts on: 86 city map space check, 87 CCTV setup guides. OFF: 82 ps_notif_suggest (Play declaration), 83 farmer_listing + feed calculator (no DLS table), remote_support, phone intrusion.
**Build:** 10456 (android run 51917573406) — a detached script uploads it to internal+closed when the release gate passes; result in /home/ubuntu/assisto_last_build_upload.log. Last uploaded before that: 10452. Production: owner sent 10439 (in Google review).
**Checks on final main:** dispatched after the 86/87 switch flip (verify; fix any test that assumed those screens hidden).
**On branches, not merged:** ci/lang-ielts-prep 69ccacd4e (85 YES with 6 conditions all coded; checks red: flutter-static, pdf golden for "Estimated band", lp2_test scoring, launch_bn_sweep 2x font lp2_companion) — fix these, then merge; ci/router-sonnet-5-6 (waits for owner's AI price answer); ci/archive-design-bb, ci/archive-train-real (old work, archived).
**Next steps:** (1) check upload log + main checks; (2) fix IELTS reds and merge (85 approved); (3) 87 text follow-ups: guide title cut off; step 3 Delete Device warning (camera leaves the brand app incl. its alerts and cloud recordings); (4) Test Lab: 2-phone smoke runs by itself 27 Dec 04:12 Dhaka (22:12 UTC 26 Dec); after green, restore TESTLAB_NIGHTLY=on, then EEA (1P) and notif-closed-real (2P) in separate windows; (5) owner answers pending: AI price steps 1-3 + $1 sample run, OWNER_LIST_26DEC_BN.md items.
**Guards running (no model):** usage guard cron every 2 min (~/bin/assisto_usage_guard.sh, status line ~/bin/assisto_statusline.py); load/ops cron jobs, backups, alerts.

---

# Queue — see owner_actions/RESUME_PLAN.md (the one current list, updated 9 Nov 21:40 BD).
Nothing is paused. Old queue history: owner_actions/archive/QUEUE_until_9nov.md.
