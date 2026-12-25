#!/usr/bin/env python3
"""e2eproof: build e2e_proof.json + e2e_proof.md from one e2e.yml run.

usage: proof.py <reality_out_dir> <outbox.jsonl> <device_label>
Reads the flows' results (tools/reality/summarize.load: results.json, the
driver response, or the REALITY_RESULT log lines), the CI fakes' outbox and
writes, per proof flow: status, the quality-board rows it proves, every step
with its start offset + duration, screenshots and the server evidence count.
A flow that never ran is listed as "notrun" (never green by omission).
Exit 1 when any flow is not "pass" (skip = honest, listed, not a failure
only for flows whose module is not on this build yet: see ALLOW_SKIP).
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "reality"))
import summarize  # noqa: E402

# flow id -> quality-board rows (owner_actions/QUALITY_BOARD_BN.md "#")
BOARD = {
    "e2e1_signup_login_otp": [52, 55],
    "e2e2_ai_chat_bn": [1],
    "e2e2c_ai_continue": [1],   # gap-aichat
    "e2e2r_ai_romanized": [1],  # aichat-nine: romanized Bangla + streamed first words
    "e2e2l_ai_lang_free": [1],  # ai-row1: quoted-Bangla English, romanized, failed turn/photo free
    "e2e2m_money_card_langs": [1, 8],  # aichat-nine: chat -> money card -> Yes (bn/en/romanized)
    "e2e3_circle_media": [2, 48],
    "e2e4_safe_journey_chandra": [4, 49],
    "e2e5_sos_guardian": [10, 6],
    "e2e6_reminder_fires": [13, 6],
    "e2e7_khata_expense_confirm": [8, 1],
    "e2e8_care_call": [21],
    "e2e9_offline_first": [2],   # offline1st: My Circle (+ start) with no internet
    # sjproof: Safe Journey V2 proof (e2e.yml group=start+sjproof)
    "sjp01_place_search_budget": [4], "sjp02_normal_trip": [4],
    "sjp03_route_change_extend": [4], "sjp04_tea_stop_near_destination": [4],
    "sjp05_impossible_early_arrival": [4], "sjp06_danger_pin_silent_red": [4],
    "sjp07_two_journeys": [4], "sjp08_child_unknown_place": [4],
    "sjp09_train_three_passengers": [4], "sjp10_offline_destination_alarm": [4],
    # antitheft-e2e: anti-theft proof (e2e.yml group=start+atproof)
    "at01_engine_live_sim_baseline": [11], "at02_rickshaw_walk_no_alert": [11],
    "at03_snatch_are_you_ok_family_alerted": [11],
    "at04_secure_unlock_cancels": [11], "at05_sensitivity_levels": [11],
    "at06_sim_change_alert": [11], "at07_lost_mode_screen": [11],
    # antitheft-nine (e2e.yml group=start+atnine / start+atproof+atnine / start+atbattery)
    "at08_thief_photo_reaches_family": [11], "at09_remote_alarm_lock_screen_off_doze": [11],
    "at10_alert_speed_p95": [11], "at11_battery_hour_screen_off": [11],
    "cc1_once_rings_on_time": [21],   # gap-carecall (e2e.yml group=start+carecall)
    # gap-recovery: lost phone -> email code -> keys + My Circle (group=start+recovery)
    "rec1_lost_phone_email_code": [52, 58, 2],
    # plans-credits: plans & credits proof (e2e.yml group=start+payproof)
    "pay01_buy_plan": [7], "pay02_buy_credits": [7], "pay03_failed_charge": [7],
    "pay04_zero_credits_sheet_buy": [7], "pay05_safety_at_zero": [7, 3],
    # ai-replies: My Circle AI reply proof (e2e.yml group=start+aireply)
    "30_ai_reply": [2],
    # theft-tag: Bluetooth tag proof (e2e.yml group=start+itag)
    "41i_itag_tag": [35],
    # e2e-49-31: safety plans + two guardians (e2e.yml group=start+safeplans)
    "sp1_safety_plan_page": [49], "sp2_requests_out_sos_free": [49, 3],
    "sp3_two_guardians": [49], "sp4_both_guardians_bn200": [49],
    # e2e-49-31: Quran / Noorani / Ramadan (e2e.yml group=start+quranproof)
    "qr1_quran_read_bookmark_offline": [31], "qr2_noorani_lesson_progress": [31],
    "qr3_ramadan_tracker_offline": [31], "qr4_bangla_verbatim_position_200": [31],
    # e2e-16-20: Agent Core + voice & text actions (e2e.yml group=start+agentvoice)
    "ag1_goal_to_tasks": [16], "ag2_approval_never_alone": [16],
    "ag3_offline_queued_once": [16], "va1_call_confirm": [20],
    "va2_whatsapp_prefill": [20], "va3_circle_message": [20, 2],
    "ag4_bangla_200_cut_not_charged": [16], "ag5_approval_cannot_be_bypassed": [16],
    "ag6_card_names_the_order": [16],
    "va4_bangla_200_permission_asks": [20], "va5_undo_offline_retry": [20],
    # e2e-22-37: Photo Studio + food photo -> calories (e2e.yml group=start+photofood)
    "ps1_enhance_save_credits": [22], "ps2_ai_edit_gift_credits_refund": [22],
    "ps3_tools_models_offline": [22], "fc1_food_photo_to_log": [37],
    "fc2_food_photo_fail_refund_offline": [37], "fc3_food_list_goal_delete": [37],
    # e2e-17-43: ride & food (e2e.yml group=start+ridefood)
    "rf1_ride_food_handoff_bn": [43], "rf2_ride_open_fails_retry": [43],
    "rf3_food_diary_money_offline_bn": [43], "rf4_bangla_200_month_money": [43],
    # e2e-42-44: wedding RSVP + farmer mode (e2e.yml group=start+wedfarm)
    "we1_event_guest_rsvp_link": [42], "we2_family_link_stale_edit_revoke": [42],
    "we3_budget_bangla_digits": [42], "we4_offline_and_bangla_200": [42],
    "fm1_ledger_livestock_bn": [44], "fm2_crop_photo_credits_no_dose": [44],
    "fm3_offline_help_retry_bn200": [44],
    # e2e-27-34: Job Hunter + Unseen World (e2e.yml group=start+jobtravel)
    "jh1_add_filter_tracker_bn": [27], "jh2_sources_search_track_deadline": [27],
    "jh3_apply_email_offline_bn200": [27], "jh4_reliefweb_ngo_jobs_deadline": [27],
    "uw1_find_save_share_bn": [34], "uw2_offline_directions_bn200": [34],
    # e2e-28-29: CV builder + mock interview (e2e.yml group=start+cvmock)
    "cv1_build_bangla_digits_reopen": [28], "cv2_polish_guard_pdf_print": [28],
    "cv3_offline_save_bn200": [28],
    "mi1_role_answers_ai_feedback_bn": [29], "mi2_cut_not_charged_history": [29],
    "mi3_offline_retry_bn200": [29],
    # bizasst (P2 #8): business assistant (e2e.yml group=start+bizasst)
    "ba1_invented_offer_held_owner_rejects_bn": [14], "ba2_double_approve_sent_and_billed_once": [14],
    "ba3_cod_photo_draft_takes_stock_once_bn": [25, 15], "ba4_booking_race_one_seat_dhaka_bn": [26],
    # rows-15-17: CRM + CRM automation (row 15) + Personal secretary (row 17)
    # (e2e.yml group=start+crmsec)
    "cr1_crm_four_tabs_more_every_tool_bn": [15],
    "cr2_winback_own_words_honest_reach_stop_bn": [15],
    "cr3_daily_chase_one_tap_tagada_bn": [15],
    "cr4_stop_link_booking_reminder_skipped_owner_told_bn": [15, 26],
    "cr5_prochar_best_time_from_chats_one_reminder_bn": [15, 23],
    "sec1_meetings_clash_next_phone_clock_bn": [17],
    "sec2_followup_circle_overdue_remind_done_bn": [17],
    "sec3_reminder_offline_retry_bn200": [17],
    # e2e-23-24: marketing engine + Assisto Market (e2e.yml group=start+mktmarket)
    "mk1_questionnaire_plan_real_prices_bn": [23], "mk2_polish_guard_refund_once": [23],
    "mk3_share_schedule_stats_bn": [23], "mk4_followup_optout_charged_once": [23],
    "mk5_offline_bn200": [23],
    "mm1_need_bn_digits_seller_blind": [24], "mm2_group_target_bulk_accept_cod": [24],
    "mm3_cod_status_rate_cancel_report": [24], "mm4_seller_bid_bn_digits_delivered": [24],
    "mm5_offline_bn200": [24],
    # mock08-20: offer codes + post attribution (row 23), seller verification
    # + Market safety line (row 24)
    "mk6_offer_code_post_attribution_bn": [23],
    "mm6_seller_verify_camera_private_safety_bn": [24],
    # gcall3: My Circle 3-person group call on two emulators (e2e.yml
    # group=start+gcall3 -> calls2emu.yml) + the 3-way video case
    "gc3_three_way": [3, 2], "18wg_core": [3, 2], "gc3_netdrop": [3, 2],
    # e2e-48-50: channels + view-once (row 48), linked phones + key backup
    # restore (row 50) (e2e.yml group=start+chanlink)
    "cx1_channels": [48], "cx2_view_once": [48], "cx3_linked_devices": [50],
    "cx4_backup_restore": [50],
    "cx5_community_join": [48],   # h1-nightly: community join by invite link + admin approval
    # linkchan: the same rows on TWO emulators, the real app on both
    # (linkchan2emu.yml; e2e.yml group=start+lk2emu)
    "lk2_link": [50], "lk2_unlink": [50], "lk2_channels": [48],
    # e2e-47-32: learning certificate (e2e.yml group=start+learncert)
    "lc1_fail_pass_claim_pdf_verify": [32], "lc2_offline_bn200": [32],
    "lc3_revoke_verify_revoked": [32],
    # e2e-51-38: Owner Admin (row 51) + home Today feed (row 38) (e2e.yml group=start+adminfeed)
    "af1_normal_user_locked_out": [51], "af2_owner_every_page_bn": [51],
    "af3_flag_toggle_persist_audit": [51], "af4_suspend_needs_confirm_audited": [51],
    "af5_owner_app_screens_bn200": [51],
    "af6_today_server_values_bn": [38], "af7_failing_source_keeps_others": [38],
    "af8_offline_last_values_bn200": [38],
    # e2e-60: digital inheritance / nominee access (e2e.yml group=start+row60)
    "nr1_save_request_grace_cancel": [60], "nr2_release_after_grace_revoke": [60],
    "nr3_nominee_sees_nothing_offline_bn200": [60],
    "nr4_legacy_rule_honest_sms_bn": [60],   # merge-03-06: mockup 06 rule page

    # meet05: team meetings (mockup 05) in the same row60 group
    "mt1_lobby_cap_create_start_end": [60],
    "mt2_minutes_price_before_use_no_charge": [60],
    # remote support (mockup 04) in the same row60 group
    "rs1_offer_consent_no_control_decline": [60],
    "rs2_code_yes_live_pointer_end": [60],
    # e2e-19-54: Hey Assisto wake word + ads/consent (e2e.yml group=start+wakeads)
    "wk1_off_default_disclosure_mic_denied": [19], "wk2_on_fgs_saver_pause_off_detect": [19],
    # mock-02: self-test from real detections + wake history (rows 19/20)
    "wk3_selftest_history_false_wake": [19, 20],
    "ad1_eea_form_first_no_means_npa": [54], "ad2_change_consent_from_settings": [54],
    "ad3_bd_no_form_testers_failure_safe": [54], "ad4_never_on_forbidden_screens": [54],
    "ad5_paid_plan_zero_ads": [54],
    # home-slownet: Home on 2G / loss / black hole / no network (e2e.yml group=start+homenet)
    "homenet_slow_dead_offline": [5],
    # train-real: Train Tracker (e2e.yml group=start+trainproof; also train-e2e.yml)
    "tp1_data_771_772": [41], "tp2_live_three_riders": [41], "tp3_freshness_ladder": [41],
    "tp4_paste_16318": [41], "tp5_station_checkin": [41], "tp6_offline_pack": [41],
    "tp7_user_path_alarm": [41],
    # mock-01-21: as-of line + station time, rider points, shared trip plan
    "tp8_asof_station_time": [41], "tp9_rider_points": [41], "tp10_travel_shared": [41],
    # rows-18-59: money from notifications + after-call note (e2e.yml group=start+callmoney)
    # and the child's emergency audio on the child's phone (group=start+kidaudio)
    "cm1_money_notif_review_save": [18], "cm2_callnote_sim_call": [18],
    "kau1_child_emergency_audio": [59],
    # rel-40-46-55: reliability, rows 46 / 40 / 55 (e2e.yml group=start+bloodguide)
    "rl1_blood_offline_kept_double_tap_resend_one_request_bn": [46],
    "rl2_blood_i_can_twice_found_twice_search_repeat_once": [46],
    "rl3_guide_offline_own_language_copy": [40],
    "rl4_student_offline_delete_honest_then_deleted": [40],
    "rl5_start_stores_hung_keystore_crash_log_device": [55],
    # rel-33-36-39: reliability of rows 33 / 36 / 39 (e2e.yml group=start+relrows)
    "r33_1_remit_bn_digits_edit_foreign_dhaka": [33],
    "r33_2_bill_paid_once_past_month_spend": [33],
    "r33_3_offline_honest_no_loss": [33],
    "r36_1_task_edit_done_repeat_spawns_bn": [36],
    "r36_2_offline_edit_not_lost_or_faked": [36],
    "r36_3_estimator_bn_digits_save_once_planner": [36],
    "r39_1_relock_after_background_bn": [39],
    "r39_2_wrong_pin_lockout_survives_reopen_bn": [39],
    "r39_3_offline_add_honest_saved_once_offline_copy_bn200": [39],
    # priv-16-21-26-30: privacy rows 16 / 21 / 26, reliability 26 / 30 (group=start+privrows)
    "pv1_carecall_consent_server_side_stranger_404_block_stops": [21],
    "pv2_agent_approval_only_owner_cross_account_404": [16],
    "pv3_booking_retry_one_seat_cross_account_404": [26],
    "pv4_lp_cut_reply_whole_sentences_not_charged_offline_honest": [30],
}
ALLOW_SKIP = set()   # Care Call is on main since build 314: a skip is NOT green


def expected():
    files = ["app/integration_test/flows/e2e_proof_flows.dart",
             "app/integration_test/flows/offline_first_flow.dart"]   # offline1st
    if os.environ.get("REALITY_ONLY", "e2e") == "offline":
        files = files[1:]   # the offline proof run alone (e2e.yml input group=offline)
    pat = r"realityFlow\(\s*'(e2e\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "sjproof" in os.environ.get("REALITY_ONLY", ""):
        # sjproof: the Safe Journey V2 proof run (e2e.yml input group=start+sjproof)
        files = ["app/integration_test/flows/sj_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(sjp\d\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    only = os.environ.get("REALITY_ONLY", "")
    at_files = [fn for g, fn in (
        ("atproof", "app/integration_test/flows/antitheft_e2e_flow.dart"),     # antitheft-e2e
        ("atnine", "app/integration_test/flows/antitheft_nine_flow.dart"),     # antitheft-nine
        ("atbattery", "app/integration_test/flows/antitheft_battery_flow.dart"),
    ) if g in only]
    if at_files:
        # the anti-theft proof runs (e2e.yml group=start+atproof / +atnine / +atbattery)
        files = at_files
        pat = r"realityFlow\(\s*'(at\d\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "carecall" in os.environ.get("REALITY_ONLY", ""):
        # gap-carecall: the Care Call main path (e2e.yml input group=start+carecall)
        files = ["app/integration_test/flows/carecall_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(cc\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "recovery" in os.environ.get("REALITY_ONLY", ""):
        # gap-recovery: the account-recovery proof run (e2e.yml group=start+recovery)
        files = ["app/integration_test/flows/recovery_flow.dart"]
        pat = r"realityFlow\(\s*'(rec\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "payproof" in os.environ.get("REALITY_ONLY", ""):
        # plans-credits: the plans & credits proof (e2e.yml group=start+payproof)
        files = ["app/integration_test/flows/pay_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(pay\d\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "aireply" in os.environ.get("REALITY_ONLY", ""):
        # ai-replies: My Circle AI reply (e2e.yml group=start+aireply)
        files = ["app/integration_test/flows/ai_reply_flow.dart"]
        pat = r"realityFlow\(\s*'(30_ai_reply)',\s*'[^']*',\s*'([^']*)'"
    if "itag" in os.environ.get("REALITY_ONLY", "").split("+"):
        # theft-tag: the Bluetooth tag proof (e2e.yml group=start+itag)
        files = ["app/integration_test/flows/itag_flow.dart"]
        pat = r"realityFlow\(\s*'(41i_itag_tag)',\s*'[^']*',\s*'([^']*)'"
    if "safeplans" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-49-31: safety plans + two guardians (e2e.yml group=start+safeplans)
        files = ["app/integration_test/flows/safe_plans_flow.dart"]
        pat = r"realityFlow\(\s*'(sp\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "quranproof" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-49-31: Quran / Noorani / Ramadan (e2e.yml group=start+quranproof)
        files = ["app/integration_test/flows/quran_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(qr\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "agentvoice" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-16-20: Agent Core + voice & text actions (e2e.yml group=start+agentvoice)
        files = ["app/integration_test/flows/agent_core_flow.dart",
                 "app/integration_test/flows/voice_actions_flow.dart"]
        pat = r"realityFlow\(\s*'((?:ag|va)\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "photofood" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-22-37: Photo Studio + food calories (e2e.yml group=start+photofood)
        files = ["app/integration_test/flows/photo_studio_proof_flow.dart",
                 "app/integration_test/flows/food_calories_proof_flow.dart"]
        pat = r"realityFlow\(\s*'((?:ps|fc)\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "ridefood" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-17-43: ride & food (e2e.yml group=start+ridefood)
        files = ["app/integration_test/flows/ride_food_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(rf\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "wedfarm" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-42-44: wedding RSVP + farmer mode (e2e.yml group=start+wedfarm)
        files = ["app/integration_test/flows/wedding_rsvp_proof_flow.dart",
                 "app/integration_test/flows/farmer_proof_flow.dart"]
        pat = r"realityFlow\(\s*'((?:we|fm)\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "jobtravel" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-27-34: Job Hunter + Unseen World (e2e.yml group=start+jobtravel)
        files = ["app/integration_test/flows/job_hunter_proof_flow.dart",
                 "app/integration_test/flows/unseen_world_proof_flow.dart"]
        pat = r"realityFlow\(\s*'((?:jh|uw)\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "chanlink" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-48-50: channels/view-once + linked phones/backup (e2e.yml group=start+chanlink)
        files = ["app/integration_test/flows/circle_extras_flow.dart"]
        pat = r"realityFlow\(\s*'(cx\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "lk2emu" in os.environ.get("REALITY_ONLY", "").split("+"):
        # linkchan: linked phone + channels on two emulators (linkchan2emu.yml)
        files = ["app/integration_test/flows/linkchan_two_emu_flow.dart"]
        pat = r"realityFlow\(\s*'(lk2_(?:link|unlink|channels))',\s*'[^']*',\s*'([^']*)'"
    if "cvmock" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-28-29: CV builder + mock interview (e2e.yml group=start+cvmock)
        files = ["app/integration_test/flows/cv_mock_proof_flow.dart"]
        pat = r"realityFlow\(\s*'((?:cv|mi)\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "bizasst" in os.environ.get("REALITY_ONLY", "").split("+"):
        # bizasst (P2 #8): business assistant (e2e.yml group=start+bizasst)
        files = ["app/integration_test/flows/biz_assist_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(ba\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "crmsec" in os.environ.get("REALITY_ONLY", "").split("+"):
        # rows-15-17: CRM automation + Personal secretary (e2e.yml group=start+crmsec)
        files = ["app/integration_test/flows/crm_auto_proof_flow.dart",
                 "app/integration_test/flows/ps_secretary_proof_flow.dart"]
        pat = r"realityFlow\(\s*'((?:cr|sec)\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "mktmarket" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-23-24: marketing engine + Assisto Market (e2e.yml group=start+mktmarket)
        files = ["app/integration_test/flows/mkt_market_proof_flow.dart"]
        pat = r"realityFlow\(\s*'((?:mk|mm)\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "adminfeed" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-51-38: Owner Admin + home Today feed (e2e.yml group=start+adminfeed)
        files = ["app/integration_test/flows/admin_feed_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(af\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "learncert" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-47-32: learning certificate (e2e.yml group=start+learncert)
        files = ["app/integration_test/flows/learn_cert_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(lc\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "row60" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-60: digital inheritance / nominee access (e2e.yml group=start+row60)
        files = ["app/integration_test/flows/nominee_row60_flow.dart",
                 "app/integration_test/flows/meeting_row60_flow.dart",  # meet05
                 "app/integration_test/flows/remote_row60_flow.dart"]  # remote support
        pat = r"realityFlow\(\s*'((?:nr|mt|rs)\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "wakeads" in os.environ.get("REALITY_ONLY", "").split("+"):
        # e2e-19-54: wake word + ads/consent (e2e.yml group=start+wakeads)
        files = ["app/integration_test/flows/wake_ads_proof_flow.dart"]
        pat = r"realityFlow\(\s*'((?:wk|ad)\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "homenet" in os.environ.get("REALITY_ONLY", "").split("+"):
        # home-slownet: Home on a shaped network (e2e.yml group=start+homenet)
        files = ["app/integration_test/flows/home_slownet_flow.dart"]
        pat = r"realityFlow\(\s*'(homenet_[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "trainproof" in os.environ.get("REALITY_ONLY", "").split("+"):
        # train-real: Train Tracker flows (e2e.yml group=start+trainproof)
        files = ["app/integration_test/flows/train_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(tp\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "callmoney" in os.environ.get("REALITY_ONLY", "").split("+"):
        # rows-18-59: row 18 on the real listener (e2e.yml group=start+callmoney)
        files = ["app/integration_test/flows/rows_18_59_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(cm\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "kidaudio" in os.environ.get("REALITY_ONLY", "").split("+"):
        # rows-18-59: row 59 on the child's phone (e2e.yml group=start+kidaudio)
        files = ["app/integration_test/flows/rows_18_59_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(kau\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "bloodguide" in os.environ.get("REALITY_ONLY", "").split("+"):
        # rel-40-46-55: rows 40 / 46 / 55 reliability (e2e.yml group=start+bloodguide)
        files = ["app/integration_test/flows/rel_40_46_55_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(rl\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "relrows" in os.environ.get("REALITY_ONLY", "").split("+"):
        # rel-33-36-39: reliability of rows 33 / 36 / 39 (e2e.yml group=start+relrows)
        files = ["app/integration_test/flows/rel33_proof_flow.dart",
                 "app/integration_test/flows/rel36_proof_flow.dart",
                 "app/integration_test/flows/rel39_vault_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(r(?:33|36|39)_[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "privrows" in os.environ.get("REALITY_ONLY", "").split("+"):
        # priv-16-21-26-30 (e2e.yml group=start+privrows)
        files = ["app/integration_test/flows/priv_rows_proof_flow.dart"]
        pat = r"realityFlow\(\s*'(pv\d[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "gcall3" in os.environ.get("REALITY_ONLY", "").split("+"):
        # gcall3: group calls on two emulators (e2e.yml group=start+gcall3)
        files = ["app/integration_test/flows/calls_two_emu_flow.dart"]
        pat = r"realityFlow\(\s*'((?:gc3_|18wg_)[^']*)',\s*'[^']*',\s*'([^']*)'"
    if "aichat" in os.environ.get("REALITY_ONLY", "") and "e2e" not in os.environ.get(
            "REALITY_ONLY", "").split("+"):
        # aichat-nine: the AI chat proof flows alone (e2e.yml group=start+aichat)
        pat = r"realityFlow\(\s*'((?:e2e2|e2e7)[^']*)',\s*'[^']*',\s*'([^']*)'"
        files = files[:1]
    out = []
    for f in files:
        p = ROOT / f
        if p.exists():
            out += re.findall(pat, p.read_text(), re.S)
    return out


def main():
    out, outbox, label = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    flows, src = summarize.load(out)
    by_id = {f["id"]: f for f in flows}
    ob = []
    if outbox.exists():
        for line in outbox.read_text(encoding="utf-8").splitlines():
            try:
                ob.append(json.loads(line))
            except ValueError:
                pass
    rows, bad = [], []
    for fid, feat in expected():
        f = by_id.get(fid) or {"status": "notrun", "steps": [], "error": "never ran"}
        steps = [{"name": s.get("name"), "ok": s.get("ok"), "at_ms": s.get("at_ms"),
                  "ms": s.get("ms"), "detail": s.get("detail", ""), "shots": s.get("shots", [])}
                 for s in f.get("steps", [])]
        rows.append({"id": fid, "feature": feat, "board_rows": BOARD.get(fid, []),
                     "status": f["status"], "seconds": f.get("seconds"),
                     "note": f.get("note", ""), "error": f.get("error"),
                     "http_errors": f.get("http_errors", []), "steps": steps})
        # offline1st: real phones in Test Lab have no host adb to switch airplane mode
        allow = ALLOW_SKIP | ({"e2e9_offline_first"} if label.startswith("Test Lab") else set())
        if f["status"] != "pass" and not (f["status"] == "skip" and fid in allow):
            bad.append(fid)
    kinds = {}
    for r in ob:
        kinds[r.get("kind", "?")] = kinds.get(r.get("kind", "?"), 0) + 1
    proof = {"device": label, "run": os.environ.get("GITHUB_RUN_ID", ""),
             "run_url": "%s/%s/actions/runs/%s" % (os.environ.get("GITHUB_SERVER_URL", ""),
                                                   os.environ.get("GITHUB_REPOSITORY", ""),
                                                   os.environ.get("GITHUB_RUN_ID", "")),
             "commit": os.environ.get("GITHUB_SHA", ""), "source": src,
             "green": not bad, "not_green": bad, "server_outbox": kinds, "flows": rows}
    (out / "e2e_proof.json").write_text(json.dumps(proof, ensure_ascii=False, indent=1))
    md = ["## E2E proof — %s — %s" % (label, "GREEN" if not bad else "NOT green: " + ", ".join(bad)),
          "", "| flow | board rows | status | time | failed step |", "|---|---|---|---|---|"]
    for r in rows:
        fs = next((s for s in r["steps"] if not s["ok"]), None)
        md.append("| %s | %s | %s | %ss | %s |" % (
            r["id"], ", ".join(map(str, r["board_rows"])), r["status"],
            round(r["seconds"] or 0), (fs["name"] + ": " + (fs["detail"] or ""))[:120] if fs else ""))
    # antitheft-nine: the measured numbers (latency, battery) live in the notes
    md += [""] + ["- %s: %s" % (r["id"], r["note"][:600]) for r in rows
                  if (r["id"].startswith("at") or r["id"].startswith(("cm", "kau"))) and r["note"]]
    md += ["", "server outbox: `%s`" % json.dumps(kinds)]
    (out / "e2e_proof.md").write_text("\n".join(md) + "\n")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as fh:
            fh.write("\n".join(md) + "\n")
    print("\n".join(md))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
