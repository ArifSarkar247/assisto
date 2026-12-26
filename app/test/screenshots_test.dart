import 'dart:async';
import 'package:assisto/crypto/identity_vault.dart'; // integration b296
import 'dart:io';
import 'dart:ui' as ui;
import 'app_fonts.dart';
import 'package:flutter/material.dart';
import 'package:assisto/widgets/official_prices.dart'; // moneybar
import 'package:assisto/reminders/exact_alarm_ui.dart' show ReminderDeliverySheet, ExactAlarmHooks; // remmeter
import 'package:assisto/services/oem_guide.dart' show OemGuideNative, OemInfo, OemOpen; // remmeter
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:assisto/screens/messenger/linked_devices_screen.dart'; // circle-extras
import 'package:assisto/screens/link_phone_screen.dart'; // circle-extras
import 'package:assisto/screens/messenger/link_phone_sheet.dart'; // circle-extras
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/state.dart';
import 'package:assisto/models.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/bn_day_periods.dart';
import 'package:assisto/updater.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/login_screen.dart';
import 'package:assisto/screens/app_loading_screen.dart'; // design-1-6-55
import 'package:assisto/screens/otp/otp_verify_screen.dart';
import 'package:assisto/screens/otp/email_verify_screen.dart'; // emailrel
import 'package:assisto/screens/otp/otp_login_screen.dart';
import 'fake_c1_contacts.dart';
import 'fake_career.dart' show fakeApplyCvPage; // mock07
import 'fake_m3_circle.dart';
import 'package:assisto/screens/messenger/m3_add_to_circle_screen.dart';
import 'package:assisto/screens/messenger/m3_requests_screen.dart';
import 'package:assisto/widgets/m3_circle_widgets.dart';
import 'fake_otp.dart';
import 'fake_lp2.dart'; // lpapp
import 'package:assisto/screens/lp2/lp_companion.dart'; // lpapp
import 'package:assisto/screens/lp2/lp_life.dart'; // lpapp
import 'package:assisto/screens/lp2/lp_mock.dart'; // lpapp
import 'package:assisto/screens/lp2/lp_vocab.dart'; // lpapp
import 'fake_account_security.dart'; // recovery
import 'package:assisto/screens/account_security_screen.dart'; // recovery
import 'package:assisto/screens/account_recovery_screens.dart'; // recovery
import 'package:assisto/screens/lost_phone_check_screen.dart'; // gap-recovery
import 'fake_train.dart' show trainLive701, trainLine701, trainOfflinePackJson, trainLiveAsOfCase; // sjalarm, train-app, mock-21
import 'p2_shots.dart'; // p2-money
import 'p5_shots.dart'; // p5-growth
import 'invite_shots.dart'; // invite-join
import 'wa_polish_shots.dart'; // wa-polish
import 'wa_polish2_shots.dart'; // wa-polish2
import 'circlea_shots.dart'; // circlea
import 'guardian2_shots.dart'; // guardian2
import 'bubbles_shots.dart'; // bubbles
import 'bubbles2_shots.dart'; // bubbles2
import 'at100_shots.dart'; // at100
import 'city_shots.dart'; // cityapp
import 'city_map_shots.dart'; // mapapp
import 'gap_nearby_shots.dart'; // gap-nearby
import 'lpteach_shots.dart'; // lpteach
import 'quranshikhi_shots.dart'; // quranshikhi
import 'aivoice_shots.dart'; // aivoice
import 'mock02_shots.dart'; // mock-02
import 'aibar_shots.dart'; // aibar
import 'gap_aichat_shots.dart'; // gap-aichat
import 'callsbar_shots.dart'; // callsbar
import 'group_call_shots.dart'; // group-calls
import 'm0306_shots.dart'; // merge-03-06: CCTV direct + digital legacy (mockups 03, 06)

import 'meeting_shots.dart'; // meet05
import 'remote_support_shots.dart'; // remote support (mockup 04)
import 'package:assisto/screens/language_picker_screen.dart';
import 'package:assisto/screens/home_screen.dart';
import 'package:assisto/screens/agent_thread_screen.dart';
import 'package:assisto/widgets/home_quick_buttons.dart';
import 'package:assisto/screens/app_drawer.dart';
import 'package:assisto/widgets/circle_badges.dart';
import 'package:assisto/screens/ai_chat_screen.dart';
import 'package:assisto/screens/nearby_screen.dart';
import 'package:assisto/widgets/onb_first_win.dart';
import 'package:assisto/widgets/onb_role.dart';
import 'package:assisto/widgets/account_mode_ui.dart'; // acctmode
import 'package:assisto/account_mode.dart' show AccountMode; // acctmode
import 'package:assisto/screens/used_phone_check_screen.dart';
import 'package:assisto/screens/always_on_protection_screen.dart';
import 'package:assisto/screens/my_vehicles_screen.dart';
import 'package:assisto/screens/kids_watch/kids_watch_screen.dart'; // kidswatch
import 'package:assisto/screens/kids_watch/kw_settings_sheet.dart'; // gap-kidswatch
import 'package:assisto/screens/safe_journey/sj_hub_screen.dart'; // sjlive
import 'package:assisto/screens/safe_journey/sj_share_screen.dart'; // sjlive
import 'package:assisto/screens/safe_journey/sj_child_school_screen.dart'; // sjlive
import 'package:assisto/screens/safe_journey/kids_corner.dart'; // sjkids
import 'fake_sjkids.dart'; // sjkids
import 'package:assisto/screens/guardian_request_screen.dart'; // sjlive
import 'package:assisto/feature_flags.dart' show FeatureFlags; // sjlive
import 'package:assisto/screens/train/dest_alarm_screen.dart'; // train
import 'package:assisto/screens/train/train_chat_screen.dart'; // train
import 'package:assisto/screens/train/train_tracker_screen.dart'; // train
import 'package:assisto/screens/train/train_line_view.dart'; // train-app
import 'package:assisto/screens/train/train_paste_screen.dart'; // train-app
import 'package:assisto/screens/train/train_points_screen.dart'; // mock-01
import 'package:assisto/screens/life/travel_shared_screen.dart'; // mock-01
import 'package:assisto/screens/train/train_v2_widgets.dart'; // train-app
import 'package:assisto/train/train_offline.dart'; // train-app
import 'package:assisto/train/train_fgs.dart'; // train-app
import 'package:assisto/train/train_share_service.dart'; // train-app
import 'package:assisto/train/train_sms_parse.dart'; // train-app
import 'package:assisto/train/train_v2_native.dart'; // train-app
import 'package:assisto/screens/train/trip_recorder_screen.dart'; // sjalarm
import 'package:assisto/screens/kids_watch/school_mode_child_screen.dart'; // kidswatch
import 'package:assisto/screens/kids_watch/chip_widgets.dart'; // chipbuy
import 'package:assisto/screens/missing/missing_hub_screen.dart'; // missing
import 'package:assisto/screens/kid_audio/kid_audio_screen.dart'; // kidaudio
import 'package:assisto/screens/learn_cert_screen.dart'; // learncert
import 'fake_learncert.dart'; // learncert
import 'package:assisto/screens/missing/missing_detail_screen.dart'; // missing
import 'package:assisto/screens/missing/missing_post_screen.dart'; // missing
import 'package:assisto/screens/missing/missing_optin_screen.dart'; // missing
import 'package:assisto/screens/missing/missing_thread_screen.dart'; // missing
import 'package:assisto/widgets/success_share.dart'; // missing
import 'package:assisto/screens/blood/blood_hub_screen.dart'; // blood
import 'package:assisto/screens/blood/blood_saved_screen.dart'; // ownerfix
import 'package:assisto/screens/blood/blood_request_detail_screen.dart'; // blood
import 'package:assisto/screens/blood/blood_request_form_screen.dart'; // blood
import 'package:assisto/screens/blood/blood_donor_setup_screen.dart'; // blood
import 'package:assisto/screens/blood/blood_thread_screen.dart'; // blood
import 'package:assisto/screens/blood/blood_banks_screen.dart'; // blood
import 'package:assisto/screens/blood/blood_verify_screen.dart'; // blood
import 'fake_blood.dart'; // blood
import 'package:assisto/screens/business/books_screen.dart'; // ledger
import 'package:assisto/widgets/famacct_history.dart'; // mock19
import 'package:assisto/screens/business/acct/acct_home_screen.dart'; // acctui
import 'package:assisto/screens/business/acct/acct_entry_screen.dart'; // acctui
import 'package:assisto/screens/business/acct/acct_opening_screen.dart'; // acctui
import 'package:assisto/screens/business/acct/acct_reports_screen.dart'; // acctui
import 'package:assisto/screens/business/acct/acct_close_screen.dart'; // acctui
import 'package:assisto/screens/business/acct/acct_audit_screen.dart'; // acctui
import 'package:assisto/screens/business/acct/acct_ledger2.dart'; // ledger2
import 'package:assisto/screens/smartwatch_screen.dart';
import 'package:assisto/screens/assisto_chats_screen.dart';
import 'package:assisto/widgets/settings_voice.dart';
import 'package:assisto/screens/messenger/channel_list_screen.dart' show ChannelListScreen; // channels
import 'package:assisto/screens/messenger/channel_detail_screen.dart' show ChannelDetailScreen; // channels
import 'package:assisto/screens/messenger/discover_screen.dart' show DiscoverScreen; // channels
import 'package:assisto/screens/messenger/community_detail_screen.dart' show CommunityDetailScreen; // channels
import 'package:assisto/halaladz/managed_switch.dart' show ManagedActive; // hzteam
import 'package:assisto/halaladz/managed_ui.dart' show ManagedBannerHost, ManagedSwitchTile; // hzteam
import 'package:assisto/widgets/circle_group_member_tile.dart' show CircleGroupMemberTile; // hzteam
import 'package:assisto/screens/messenger/communities_home_screen.dart'; // channels
import 'package:assisto/invite/space_link.dart'; // channels
import 'package:assisto/widgets/space_invite_sheet.dart'; // channels
import 'package:assisto/screens/messenger/messenger_home_screen.dart';
import 'package:assisto/screens/messenger/messenger_settings_screen.dart';
import 'package:assisto/screens/messenger/contact_info_screen.dart';
import 'package:assisto/screens/notification_centre_screen.dart';
import 'package:assisto/screens/messenger/messenger_profile_screen.dart';
import 'package:assisto/screens/messenger/contacts_screen.dart';
import 'package:assisto/screens/camera/camera_permission_gate.dart';
import 'package:assisto/screens/encrypted_backup_screen.dart';
import 'package:assisto/screens/voice_mood_screen.dart';
import 'package:assisto/screens/proactive_ai_screen.dart';
import 'package:assisto/screens/area_community_screen.dart';
import 'package:assisto/screens/doctor_serial_screen.dart';
import 'package:assisto/screens/business/supplier_market_screen.dart';
import 'package:assisto/screens/business/demand_map_screen.dart';
import 'package:assisto/screens/pa/star_deals_screen.dart';
import 'package:assisto/screens/pa/vip_stakeholder_screen.dart';
import 'package:assisto/screens/pa/letters_screen.dart';
import 'package:assisto/screens/pa/expense_voucher_screen.dart';
import 'package:assisto/screens/quick_tools_screen.dart';
import 'package:assisto/screens/daily_tools_screen.dart'; // p2tools
import 'package:assisto/screens/daily_tools_pages.dart'; // p2tools
import 'package:assisto/screens/daily_brief_screen.dart';
import 'package:assisto/screens/blog_writer_screen.dart';
import 'package:assisto/screens/cv_builder_screen.dart';
import 'package:assisto/screens/career/cv_export_screen.dart'; // p2career
import 'package:assisto/screens/career/job_find_screen.dart'; // p2career
import 'package:assisto/screens/career/job_alerts_screen.dart'; // mock07
import 'package:assisto/screens/career/interview_role_screen.dart'; // p2career
import 'package:assisto/screens/doc_scanner_screen.dart';
import 'package:assisto/screens/transcription_screen.dart';
import 'package:assisto/screens/travel_planner_screen.dart';
import 'package:assisto/screens/life/life_travel.dart'; // p3life
import 'package:assisto/screens/life/life_wedding.dart'; // p3life
import 'package:assisto/screens/life/life_ride.dart'; // p3life
import 'package:assisto/screens/contract_analyzer_screen.dart';
import 'package:assisto/screens/cost_estimator_screen.dart';
import 'package:assisto/screens/mock_interview_screen.dart';
import 'package:assisto/screens/language_partner_screen.dart';
import 'package:assisto/screens/ielts_screen.dart'; // p2lang
import 'package:assisto/screens/language_pack_screen.dart'; // p2lang
import 'fake_ielts.dart'; // p2lang
import 'fake_langmulti.dart'; // langmulti
import 'fake_learnwire.dart'; // learnwire
import 'package:assisto/screens/lang_work_path.dart'; // langkoja
import 'fake_langkoja.dart'; // langkoja
import 'package:assisto/screens/spending_advice_screen.dart';
import 'package:assisto/screens/price_radar_screen.dart';
import 'package:assisto/screens/health_timeline_screen.dart';
import 'package:assisto/screens/wellness_tracker_screen.dart';
import 'package:assisto/screens/daily_challenges_screen.dart';
import 'package:assisto/screens/saved_items_screen.dart';
import 'package:assisto/screens/kid_school_screen.dart';
import 'package:assisto/screens/fitness_partner_screen.dart';
import 'package:assisto/screens/food_calories_screen.dart'; // p2food
import 'package:assisto/screens/domestic_staff_screen.dart';
import 'package:assisto/screens/savings_challenge_screen.dart';
import 'package:assisto/screens/security_checkup_screen.dart';
import 'package:assisto/screens/farmer_mode_screen.dart';
import 'package:assisto/screens/trust_page_screen.dart';
import 'package:assisto/screens/prepaid_meter_screen.dart';
import 'package:assisto/screens/qurbani_screen.dart';
import 'package:assisto/screens/probashi_screen.dart';
import 'package:assisto/screens/market/market_screen.dart'; // amarket
import 'package:assisto/screens/market/market_need_screen.dart'; // amarket
import 'market_fake.dart'; // amarket
import 'package:assisto/screens/market/seller_verify_screen.dart'; // mock08-20
import 'package:assisto/screens/mktengine/offer_codes_screen.dart'; // mock08-20
import 'mock0820_fakes.dart'; // mock08-20
import 'package:assisto/screens/student_corner_screen.dart';
import 'package:assisto/screens/wedding_events_screen.dart';
import 'package:assisto/screens/task_manager_screen.dart';
import 'package:assisto/screens/day_planner_screen.dart'; // p2plan
import 'package:assisto/screens/mess_accounting_screen.dart';
import 'package:assisto/screens/mess/mess_detail_screen.dart'; // messv2
import 'package:assisto/screens/expense_split_screen.dart';
import 'package:assisto/screens/samity_screen.dart';
import 'package:assisto/screens/landlord_tenant_screen.dart';
import 'package:assisto/screens/pa/pa_hub_screen.dart';
import 'package:assisto/screens/pa/pa_schedule_screen.dart';
import 'package:assisto/screens/pa/visitor_filter_screen.dart';
import 'package:assisto/screens/pa/liaison_screen.dart';
import 'package:assisto/screens/pa/personal_tasks_screen.dart';
import 'package:assisto/screens/pa/delegate_access_screen.dart';
import 'package:assisto/screens/messenger/msgr_set_privacy_screen.dart';
import 'package:assisto/screens/ai_knowledge_screen.dart';
import 'package:assisto/screens/admin/cost_flags_screen.dart';
import 'package:assisto/screens/admin/discover_manager_screen.dart';
import 'fake_discover.dart';
import 'package:assisto/discover_api.dart' show DiscoverItem; // discms
import 'package:assisto/widgets/home_suggestions.dart' show DiscoverCardV2; // discms
import 'package:assisto/widgets/chatnav.dart' show ChatNav; // discms
import 'package:assisto/screens/admin/server_address_screen.dart';
import 'package:assisto/screens/app_update_screen.dart';
import 'package:assisto/screens/about_screen.dart';
import 'package:assisto/screens/support_center_screen.dart';
import 'package:assisto/screens/social_compose_screen.dart';
import 'package:assisto/screens/messenger/admin_users_screen.dart';
import 'package:assisto/screens/messenger/admin_moderation_screen.dart';
import 'package:assisto/screens/money_voice_screen.dart';
import 'package:assisto/screens/voice_assistant_screen.dart';
import 'package:assisto/screens/voice_assistant_settings_screen.dart';
import 'package:assisto/screens/wake_disclosure_screen.dart';
import 'package:assisto/screens/wake_oem_guide_screen.dart';
import 'package:assisto/voice/va_wake_logic.dart';
import 'package:assisto/voice/va_actions.dart';
import 'package:assisto/voice/va_confirm_sheet.dart';
import 'package:assisto/voice/va_onboarding_step.dart';
import 'package:assisto/screens/money_wrapped_screen.dart';
import 'package:assisto/screens/money_tax_screen.dart';
import 'package:assisto/screens/money_budget_screen.dart';
import 'package:assisto/screens/offline_status_screen.dart';
import 'package:assisto/screens/disaster_alerts_screen.dart';
import 'package:assisto/screens/action_center_screen.dart';
import 'package:assisto/screens/owner_analytics_screen.dart';
import 'package:assisto/screens/name_about_screen.dart';
import 'package:assisto/screens/password_reset_screen.dart';
import 'package:assisto/screens/safe_arrival_screen.dart';
import 'package:assisto/screens/elderly_home_screen.dart';
import 'package:assisto/screens/payment_ladder_screen.dart';
import 'package:assisto/screens/settings_screen.dart';
import 'package:assisto/screens/delete_account_screen.dart';
import 'package:assisto/screens/deletion_grace_screen.dart';
import 'package:assisto/screens/in_progress_screen.dart';
import 'package:assisto/screens/money_screen.dart';
import 'package:assisto/screens/vault_screen.dart';
import 'package:assisto/vault/vault_e2e.dart' show VaultE2E; // p3docs
import 'package:assisto/vault/vault_e2e_screen.dart'; // p3docs
import 'package:assisto/vault/vault_lock.dart' show MemoryKv, VaultLock; // p3docs
import 'package:assisto/vault/vault_share_sheet.dart' show VaultShareSheet; // p3docs
import 'p3docs_fakes.dart'; // p3docs
import 'package:assisto/screens/family_screen.dart';
import 'package:assisto/family_v3/family_v3_screen.dart'; // fcscreen
import 'package:assisto/family_v3/fc_member_page.dart'; // fcscreen
import 'package:assisto/family_v3/fc_fix_guide.dart'; // fcscreen
import 'package:assisto/family_v3/fc_add_member.dart'; // fcscreen
import 'fake_fcscreen.dart'; // fcscreen
import 'package:assisto/family_v3/fc_section_page.dart'; // gap-familycare
import 'package:assisto/screens/medicine_history_screen.dart';
import 'package:assisto/screens/emergency_screen.dart';
import 'package:assisto/screens/emergency_hub_screen.dart';
import 'package:assisto/screens/merged/phone_tiles.dart'; // svcclean
import 'package:assisto/screens/home_v2/all_services_screen.dart' show AllServicesScreen; // svcclean
import 'package:assisto/screens/reminders_screen.dart';
import 'package:assisto/screens/notes_todos_screen.dart';
import 'package:assisto/screens/memory_screen.dart';
import 'package:assisto/screens/subscriptions_screen.dart';
import 'package:assisto/screens/plans_screen.dart';
import 'package:assisto/screens/credits_screen.dart'; // pay1 gallery
import 'package:assisto/billing/refund_screen.dart'; // billapp gallery
import 'package:assisto/screens/finance_screen.dart';
import 'package:assisto/screens/watch_feed_screen.dart';
import 'package:assisto/screens/account_standing_screen.dart'; // adminsafe
import 'fake_standing.dart'; // adminsafe
import 'package:assisto/screens/jobs_screen.dart';
import 'package:assisto/screens/nominee_screen.dart';
import 'package:assisto/screens/crm_contacts_screen.dart';
import 'package:assisto/screens/business/invoice/invoice_doc.dart' show InvoicePaper;
import 'package:assisto/screens/business/invoice/invoice_screen.dart';
import 'package:assisto/screens/business/invoice/invoice_settings_screen.dart';
import 'package:assisto/screens/business/invoice/invoices_screen.dart';
import 'package:assisto/screens/business/invoice/new_invoice_screen.dart';
import 'fake_invoices.dart';
import 'package:assisto/screens/crm/crm_today_screen.dart';
import 'package:assisto/screens/crm/crm_leads_screen.dart';
import 'package:assisto/screens/crm/crm_pipeline_screen.dart';
import 'package:assisto/screens/crm/crm_dashboard_screen.dart';
import 'package:assisto/screens/crm/crm_team_screen.dart';
import 'package:assisto/screens/crm/crm_companies_screen.dart';
import 'package:assisto/screens/crm/crm_reports_screen.dart';
import 'package:assisto/screens/crm/crm_lead_detail_screen.dart';
import 'package:assisto/screens/crm/crm100_api.dart' show CustomerTarget; // crm100
import 'package:assisto/screens/crm/customer_history_screen.dart'; // crm100
import 'package:assisto/screens/crm/customer_list_screen.dart'; // crm100
import 'package:assisto/screens/crm/shop_quote_screens.dart'; // crm100
import 'package:assisto/screens/crm/crm_send_sheet.dart'; // crm100
import 'package:assisto/screens/crm/crm_home_screen.dart';
import 'package:assisto/screens/money_import_screen.dart';
import 'package:assisto/screens/crm/crm_proposal_screen.dart';
import 'package:assisto/screens/business/selling_common.dart' show SellRole;
import 'package:assisto/screens/business/sale_void_dialog.dart';
import 'package:assisto/screens/business_screen.dart';
import 'package:assisto/screens/inbox_screen.dart';
import 'package:assisto/screens/guide_screen.dart';
import 'package:assisto/screens/agent_studio_screen.dart';
import 'package:assisto/screens/battery_guidance_screen.dart';
import 'package:assisto/screens/onboarding_screen.dart';
import 'package:assisto/screens/scam_screen.dart';
import 'package:assisto/screens/safety_screen.dart';
import 'package:assisto/screens/health_tips_screen.dart';
import 'package:assisto/screens/medicine_db_screen.dart';
import 'package:assisto/screens/birthdays_screen.dart';
import 'package:assisto/screens/meetings_screen.dart';
import 'package:assisto/screens/dictionary_screen.dart';
import 'package:assisto/screens/ride_food_screen.dart';
import 'package:assisto/screens/ramadan_screen.dart';
import 'package:assisto/screens/quran_screen.dart'; // p3faith
import 'quran_fixture.dart'; // p3faith
import 'package:assisto/quran_learn/quran_learn_screen.dart'; // quranread
import 'package:assisto/quran_learn/recite_sheet.dart'; // quranread
import 'package:assisto/l10n/quran_learn_content.dart'; // quranread
import 'quran_learn_fixture.dart'; // quranread
import 'package:assisto/quran/ayah_view_screen.dart'; // quranview
import 'package:assisto/quran/quran_bilingual_api.dart'; // quranview
import 'package:assisto/quran/quran_tafsir_sheet.dart'; // quranview
import 'quranview_fixture.dart'; // quranview
import 'package:assisto/screens/exam_result_screen.dart';
import 'package:assisto/screens/circle_screen.dart';
import 'package:assisto/screens/circle_chat_screen.dart';
import 'package:assisto/messaging/msg_widgets.dart';
import 'package:assisto/messaging/ai_reply/ai_reply.dart'; // ai-reply-core
import 'package:assisto/messaging/ai_reply/ai_reply_widgets.dart'; // ai-reply-core
import 'package:assisto/messaging/media/video_limits_flow.dart' show VideoTrimScreen; // viewonce
import 'package:assisto/messaging/view_once.dart' show ViewOnceViewer; // viewonce
import 'package:assisto/photo_studio/ps_engines.dart' show ChannelSecureScreen; // viewonce
import 'dart:convert' show base64Decode; // viewonce
import 'package:assisto/widgets/msgr_hub_chat_list.dart';
import 'package:assisto/screens/messenger/msgr_set_notifications_screen.dart';
import 'fake_c3_msg.dart';
import 'package:assisto/screens/circle_call_history_screen.dart';
import 'package:assisto/screens/circle_privacy_screen.dart';
import 'package:assisto/screens/circle_search_screen.dart';
import 'package:assisto/screens/referral_screen.dart';
import 'package:assisto/screens/journey_start_screen.dart';
import 'package:assisto/services/journey_habits.dart' show JourneySuggestion; // sjstart2
import 'package:assisto/widgets/journey_plate_photo.dart' show JourneyPlatePhotoTile, sj2PickPlatePhoto; // sjstart2
import 'package:assisto/widgets/journey_watcher_chips.dart' show JourneyWatcherChips; // sjstart2
import 'package:assisto/screens/journey_live_screen.dart';
import 'package:assisto/screens/journey_sos_screen.dart';
import 'package:assisto/screens/journey_settings_screen.dart';
import 'package:assisto/screens/journey_fake_call_screen.dart';
import 'package:assisto/screens/crm/crm_firstrun_screen.dart';
import 'package:assisto/crypto/e2e.dart';
import 'package:assisto/screens/legal_screen.dart';
import 'ps1_shots.dart'; // ps1-photo
import 'd1_photo_shots.dart'; // d1-photo
import 'w1_webphoto_shots.dart'; // w1-webphoto
import 'photobar_shots.dart'; // photobar
import 'h1_home_shots.dart'; // h1-home
import 'home_v2_shots.dart'; // home_v2
import 'f1_shots.dart'; // f1-founders
import 't1_ticks_shots.dart'; // t1-ticks
import 'mr1_shots.dart'; // mr1
import 'a1_shots.dart'; // a1-circle
import 'p3_shots.dart'; // p3-circle
import 'share_shots.dart'; // assisto-share
import 'md1_shots.dart'; // md1
import 'pay1_shots.dart'; // pay1
import 'admobump_shots.dart'; // admobump
import 'p1_bizagent_shots.dart'; // p1-bizagent
import 'tl1_shots.dart'; // tl1 OEM background guide
import 'cctv1_shots.dart'; // cctv1 Home & shop watchman
import 'design2_shots.dart'; // design2-1215 alert thumbnails + lost-phone map
import 'cctvdet_shots.dart'; // cctvdet CCTV zone detections
import 'cctvalerts_shots.dart'; // cctvalerts W3 alert types
import 'cctvaicheck_shots.dart'; // cctvaicheck W4 AI check of the alert photo
import 'cctvguard_shots.dart'; // cctvguard: CCTV cost guards
import 'cctvcap_shots.dart'; // cctvcap: CCTV caps + extra pack
import 'cctvactivity_shots.dart'; // cctvactivity W10 activity brain
import 'cashguard_shots.dart'; // cashguard Smart Cash Guard + Guard Box
import 'phonecam_shots.dart'; // cctvphone old phone as a camera
import 'gap_cctv_shots.dart'; // gap-cctv
import 'ipcam_shots.dart'; // cctvbox IP camera + old phone (no PC)
import 'cctvx_shots.dart'; // cctvx CCTV extras
import 'cctvevidence_shots.dart'; // cctvevidence CCTV recording + evidence
import 'cctvescalate_shots.dart'; // cctvescalate C3-C6
import 'cctvact_shots.dart'; // cctvact CCTV V3 D/E/F/G
import 'cctvprice_shots.dart'; // cctvprice CCTV plan
import 'buyinside_shots.dart'; // buyinside
import 'safeplans_shots.dart'; // safeplans Safety plans
import 'carecall_shots.dart'; // carecall Care Call SCREEN 1/2/3
import 'fcbrain_shots.dart'; // fcbrain
import 'fcsos_shots.dart'; // fcsos Family Care v3 SOS sender / receiver
import 'fcelder_shots.dart'; // fcelder Elder easy home / setup / Silent Watch
import 'cctvarm_shots.dart'; // cctvarm Auto guard
import 'cctvteam_shots.dart'; // cctvteam W11 grid / roles / share / watch
import 'cctvconnect_shots.dart'; // cctvconnect brand clouds + DVR health
import 'cctvroles_shots.dart'; // cctvroles V3 I+J audit / staff / installer partners
import 'booking1_shots.dart'; // booking1 booking bot
import 'budrem_shots.dart'; // budrem Budget and Remittance
import 'remhbar_shots.dart'; // remhbar Reminders & Notes launch bar
import 'remhbud_shots.dart'; // remhbud Budget module + empty remittance month
import 'retention1_shots.dart'; // retention1 Retention automation
import 'mktengine_shots.dart'; // mktengine Marketing Engine
import 'bizai_shots.dart'; // bizai
import 'bizai2_shots.dart'; // bizai2
import 'p4_world_shots.dart'; // p4-world
import 'homefeed_shots.dart'; // homefeed
import 'p3farm_shots.dart'; // p3farm
import 'c2_calls_shots.dart'; // c2-calls
import 'b1_calls_shots.dart'; // b1-calls
import 'calls_a_shots.dart'; // calls-a
import 'callpip_shots.dart'; // callpip
import 'f3_shots.dart'; // f3-design
import 'cde_shots.dart'; // cde-chat
import 'e_gaps_shots.dart'; // e-gaps
import 'circlemedia_shots.dart'; // circlemedia
import 'package:assisto/screens/unseen_world_screen.dart';
import 'package:assisto/screens/shop_box_screen.dart';
import 'package:assisto/screens/business/business_hub_screen.dart';
import 'package:assisto/screens/business/products_screen.dart';
import 'package:assisto/screens/business/khata_screen.dart';
import 'package:assisto/screens/business/tagada_send_screen.dart'; // ledger100
import 'package:assisto/screens/business/tagada_schedule_sheet.dart'; // ledger100
import 'package:assisto/widgets/khata_free_promise.dart'; // ledger100
import 'dart:convert' show jsonEncode; // ledger100
import 'fake_khata.dart' show fakeKhataParties; // ledger100
import 'package:assisto/screens/business/cashbox_screen.dart';
import 'package:assisto/screens/business/low_stock_card.dart'; // bizbar
import 'package:assisto/screens/business/staff_screen.dart'; // bizbar
import 'package:assisto/screens/business/customers_screen.dart';
import 'package:assisto/screens/business/quick_sell_screen.dart';
import 'package:assisto/screens/business/reports_screen.dart';
import 'package:assisto/screens/business/orders_screen.dart';
import 'package:assisto/screens/business/payments_screen.dart';
import 'package:assisto/screens/money_report_screen.dart';
import 'package:assisto/screens/money_networth_screen.dart';
import 'package:assisto/screens/money_trends_screen.dart';
import 'package:assisto/screens/money_loan_detail_screen.dart';
import 'package:assisto/screens/shop_eod_screen.dart';
import 'package:assisto/screens/shop_live_screen.dart';
import 'package:assisto/screens/shop_box_mode_screen.dart';
import 'package:assisto/screens/shop_camera_settings.dart';
import 'package:assisto/screens/vehicle_tracking_screen.dart';
import 'package:assisto/screens/vehicle_tracker_screen.dart';
import 'package:assisto/screens/vehicle_tracker_settings_screen.dart';
import 'package:assisto/screens/vehicle_obd_screen.dart';
import 'package:assisto/screens/vehicle_drivers_screen.dart'; // cctvveh
import 'package:assisto/screens/car_mode_screen.dart';
import 'package:assisto/screens/fleet_dashboard_screen.dart';
import 'package:assisto/vehicle/elm327.dart';

import 'package:assisto/push/incoming_call_screen.dart';
import 'package:assisto/push/push_payload.dart';
import 'package:assisto/push/push_settings_screen.dart';
import 'agent_core_shots.dart'; // agent-core WP-APP
import 'bizops_shots.dart'; // bizops
import 'fake_api.dart';
import 'package:assisto/notiflisten/callmoney_screens.dart'; // callmoney
import 'package:assisto/notiflisten/notif_listen_channel.dart'; // callmoney
import 'callmoney_fake.dart'; // callmoney
import 'package:assisto/notiflisten/ai_reply_notif.dart'; // ai-reply-notif
import 'package:assisto/notiflisten/ai_reply_notif_screens.dart'; // ai-reply-notif
import 'ai_reply_notif_fake.dart'; // ai-reply-notif
import 'fake_kidswatch.dart'; // chipbuy2
import 'package:assisto/itag/itag_controller.dart'; // itag-proof
import 'package:assisto/itag/itag_platform.dart'; // itag-proof
import 'package:assisto/itag/itag_store.dart'; // itag-proof
import 'package:assisto/screens/itag/itag_alert.dart'; // itag-proof
import 'package:assisto/screens/itag/itag_permission.dart'; // itag-proof
import 'package:assisto/screens/itag/itag_screen.dart'; // itag-proof
import 'package:assisto/train/dest_alarm_sound.dart' as itag_shot; // itag-proof
import 'p3guides_fake.dart' show p3gFakeEmutation; // p3guides
import 'package:assisto/widgets/guide_data.dart' show GuideService; // p3guides
import 'package:assisto/widgets/guide_service_card.dart'; // p3guides
import 'package:assisto/widgets/guide_need_sheet.dart' show showGuideNeedSheet; // p3guides
import 'package:assisto/screens/probashi/probashi_help_tab.dart'; // p3guides
import 'package:assisto/screens/student/study_timer_tab.dart'; // p3guides
import 'package:assisto/screens/student/student_official_tab.dart'; // p3guides
import 'fake_psec.dart' show kPsecShotMessage; // pssec
import 'package:assisto/screens/pa/ps_today_screen.dart'; // pssec
import 'package:assisto/screens/pa/ps_pickup_sheet.dart'; // pssec

class _NoNet extends HttpOverrides {
  @override
  HttpClient createHttpClient(SecurityContext? c) => _DeadClient();
}

class _DeadClient implements HttpClient {
  @override
  dynamic noSuchMethod(Invocation i) =>
      throw const SocketException('network disabled in screenshot tests');
}

final _outDir = Platform.environment['ASSISTO_SHOT_DIR'] ?? '/home/ubuntu/assisto/screenshots';
// Large-font QA pass: ASSISTO_SHOT_SCALE=1.5 renders with that text scale and
// suffixes files with `_xl` (Premium QA: no clipping at large font).
final _textScale = double.tryParse(Platform.environment['ASSISTO_SHOT_SCALE'] ?? '') ?? 1.0;
final _scaleSuffix = _textScale == 1.0 ? '' : '_xl';

// f2-design: ASSISTO_SHOT_A11Y=1 also runs the Android tap-target (48 dp) and
// labelled-tap-target guidelines on every shot and appends each failure to
// `$ASSISTO_SHOT_DIR/a11y.txt` (an audit — the shot itself never fails).
final _a11y = Platform.environment['ASSISTO_SHOT_A11Y'] == '1';

Future<void> _a11yAudit(WidgetTester tester, String name, String lang,
    Brightness brightness) async {
  final handle = tester.ensureSemantics();
  await tester.pump();
  final out = <String>[];
  for (final (label, g) in [
    ('tap-target', androidTapTargetGuideline),
    ('label', labeledTapTargetGuideline),
  ]) {
    final r = await g.evaluate(tester);
    if (!r.passed) {
      out.add('== $name $lang ${brightness.name} $label\n${r.reason}');
    }
  }
  handle.dispose();
  if (out.isNotEmpty) {
    File('$_outDir/a11y.txt')
        .writeAsStringSync('${out.join('\n')}\n', mode: FileMode.append);
  }
}

Future<void> _loadFont(String family, String path) async {
  final loader = FontLoader(family);
  loader.addFont(File(path).readAsBytes().then((b) => ByteData.view(b.buffer)));
  await loader.load();
}

AppState _stub({required String lang, FakeMode mode = FakeMode.data}) {
  final s = AppState();
  s.api = FakeApi(mode: mode, lang: lang);
  s.user = AppUser(
      id: 1,
      name: lang == 'bn' ? 'রহিম' : 'Rahim',
      phone: '01712345678',
      email: '',
      autonomyLevel: 2,
      language: lang);
  s.locale = Locale(lang);
  s.loading = false;
  final bn = lang == 'bn';
  if (mode == FakeMode.data) {
    s.reminders.items = [
      {'localId': 'r1', 'serverId': 1, 'pendingOp': 'none', 'data': {'title': bn ? 'বিদ্যুৎ বিল দিন' : 'Pay electricity bill', 'due_at': '2026-10-14T10:00:00', 'done': false, 'recurrence': 'none'}},
      {'localId': 'r2', 'serverId': 2, 'pendingOp': 'none', 'data': {'title': bn ? 'ডাক্তার অ্যাপয়েন্টমেন্ট' : 'Doctor appointment', 'due_at': '2026-10-16T17:30:00', 'done': false, 'recurrence': 'none'}},
      // remnotes: a weekly Friday reminder (weekday name in the app language)
      {'localId': 'r3', 'serverId': 6, 'pendingOp': 'none', 'data': {'title': bn ? 'বাজার' : 'Groceries', 'due_at': '2030-01-04T02:00:00Z', 'done': false, 'recurrence': 'weekly', 'recurrence_rule': {'freq': 'weekly', 'interval': 1, 'weekday': 4, 'time': '08:00'}, 'priority': 'high', 'category': bn ? 'সংসার' : 'Home'}},
    ];
    s.notes.items = [
      {'localId': 'n1', 'serverId': 3, 'pendingOp': 'none', 'data': {'title': bn ? 'বাজারের লিস্ট' : 'Market list', 'body': bn ? 'শুক্রবার সকালে' : 'Friday morning', 'pinned': true, 'color': 'green', 'tags': [bn ? 'বাজার' : 'groceries'], 'checklist': [{'text': bn ? 'চাল' : 'Rice', 'done': true}, {'text': bn ? 'ডাল' : 'Lentils', 'done': false}, {'text': bn ? 'তেল' : 'Oil', 'done': false}, {'text': bn ? 'ডিম' : 'Eggs', 'done': false}]}},
      // remnotes: a note a Circle member sent, with a vault paper attached
      {'localId': 'n2', 'serverId': 7, 'pendingOp': 'none', 'data': {'title': bn ? 'ভাড়ার চুক্তি' : 'Rent agreement', 'body': bn ? 'নভেম্বরে নবায়ন' : 'Renew in November', 'color': 'blue', 'tags': [bn ? 'বাসা' : 'house'], 'attachments': [{'doc_id': 1, 'title': 'NID'}], 'shared_from': {'user': 2, 'name': bn ? 'মা' : 'Mom'}}},
    ];
    s.todos.items = [
      {'localId': 't1', 'serverId': 4, 'pendingOp': 'none', 'data': {'title': bn ? 'পাসপোর্ট রিনিউ' : 'Renew passport', 'done': false, 'due_at': null}},
      {'localId': 't2', 'serverId': 5, 'pendingOp': 'none', 'data': {'title': bn ? 'গাড়ির কাগজ' : 'Car papers', 'done': true, 'due_at': null}},
      // remnotes: a repeating monthly task
      {'localId': 't3', 'serverId': 8, 'pendingOp': 'none', 'data': {'title': bn ? 'বাড়িভাড়া দেওয়া' : 'Pay rent', 'done': false, 'due_at': '2030-01-05T04:00:00Z', 'priority': 'high', 'recurrence_rule': {'freq': 'monthly', 'interval': 1, 'day_of_month': 5, 'time': '10:00'}}},
    ];
    s.memory = [
      MemoryItem(localId: 'm1', title: bn ? 'বাসার ওয়াইফাই পাসওয়ার্ড: ***' : 'Home wifi password: ***', category: bn ? 'ব্যক্তিগত' : 'Personal', detail: '', source: 'manual', needsReview: false, updatedAt: DateTime(2026, 10, 10), pendingOp: 'none'),
      MemoryItem(localId: 'm2', title: bn ? 'গাড়ির ইন্স্যুরেন্স নভেম্বরে শেষ' : 'Car insurance ends in November', category: bn ? 'গুরুত্বপূর্ণ' : 'Important', detail: '', source: 'ai', needsReview: true, updatedAt: DateTime(2026, 10, 12), pendingOp: 'none'),
    ];
  }
  return s;
}

/// order5 (Play Store): the assistant doing two everyday tasks — an expense
/// and a reminder (no money transfer on any store screenshot).
List<Map<String, dynamic>> _chatStore(String lang) => _chat(lang).sublist(0, 4);

List<Map<String, dynamic>> _chat(String lang) {
  final bn = lang == 'bn';
  return [
    {'user': true, 'text': bn ? '৫০০ টাকা খরচ খাবার' : '500 taka food expense'},
    {'user': false, 'text': bn ? 'খরচ লিখে রেখেছি।' : 'Logged your expense.', 'cards': [
      {'type': 'expense', 'title': '৳500 ${bn ? 'খাবার' : 'Food'}', 'subtitle': bn ? 'ক্যাশ' : 'Cash', 'model': 'txn', 'id': 1, 'undo': true}
    ]},
    {'user': true, 'text': bn ? 'কাল সকাল ৮টায় মাকে ফোন করতে মনে করিয়ে দিও' : 'Remind me to call mom tomorrow 8am'},
    {'user': false, 'text': bn ? 'রিমাইন্ডার সেট করেছি।' : 'Reminder set.', 'cards': [
      {'type': 'reminder', 'title': bn ? 'মাকে ফোন' : 'Call mom', 'subtitle': bn ? 'কাল ৮:০০' : 'Tomorrow 8:00', 'model': 'reminder', 'id': 2, 'undo': true}
    ]},
    {'user': true, 'text': bn ? 'রহিম ভাইকে ২০০০ টাকা bKash পাঠাও' : 'Send 2000 taka to Rahim via bKash'},
    {'user': false, 'text': bn ? 'এটা বাইরের কাজ — আপনার অনুমোদন লাগবে:' : 'This is an external action — needs your approval:', 'cards': [
      {'type': 'approval', 'title': bn ? 'bKash: রহিম — ৳2,000' : 'bKash: Rahim — ৳2,000', 'subtitle': bn ? 'অটোনমি: অনুমোদন নিয়ে। পাঠানোর আগে নিশ্চিত করুন।' : 'Autonomy: ask first. Confirm before sending.'}
    ]},
  ];
}

// Minimal E2E identity + circle member literals for build-61 chat/call/search.
final IdentityKeyPair _identity = SoftwareE2E().generateIdentity();

Map<String, dynamic> _circleMember(String lang) => {
      'id': 1,
      'name': lang == 'bn' ? 'Ammu' : 'Mom',
      'phone': '01710000000',
      'status': 'accepted',
      'relation': 'mother',
      'public_key': _identity.publicKeyB64,
    };

// db1: the gallery spec table is top-level so the dead-button sweep
// (dead_button_sweep_test.dart) can pump exactly the same screens.
typedef GallerySpec = ({Widget Function(String) build, FakeMode mode, bool full});

/// db1: public seam over the gallery's AppState stub.
AppState galleryStub({required String lang, FakeMode mode = FakeMode.data}) =>
    _stub(lang: lang, mode: mode);

/// db1: the per-shot fake switches (shared with the dead-button sweep).
void galleryPrime(String name) {
    FakeApi.planSlug = (name.startsWith('shop_') || name == 'veh_fleet') ? 'business' : 'premium';
    FakeApi.payLive = name.contains('_paylive'); // pay1 gallery stubs
    fakeM3On = name.startsWith('m3_'); // m3-circle gallery stubs
    fakeC3On = name.startsWith('c3_') || name == 'ps_circle_media'; // c3-msg gallery stubs
    if (name == 'ps_circle_media' || name == 'c3_circle_hero') C3Fake.seedMediaCache(); // order5 + sitefix
    fakeMr1On = name.startsWith('mr1_'); // mr1 gallery stubs
    fakeMd1On = false;
    if (name.startsWith('md1_')) md1Prime(); // md1 E2E media gallery stubs
    if (fakeC3On) C3Fake.seedRealtime();
    admobumpPrime(name); // admobump: UMP state per shot
    design2Prime(name); // design2-1215: fake alert photo + map tiles
    FcFake.scene = name.endsWith('_ok') ? 'ok' : name.endsWith('_sos') ? 'sos'
        : name.endsWith('_abroad') ? 'abroad' : 'mixed'; // fcscreen
}

Map<String, GallerySpec> gallerySpecs() {
  // name -> (builder, mode, fullMatrix)
  return <String, GallerySpec>{
    'login': (build: (_) => const LoginScreen(), mode: FakeMode.data, full: true),
    // design-1-6-55 (row 55): the start-up screen while the saved sign-in is
    // read, and the same after a start that never reached home (safe mode).
    'app_loading': (build: (_) => const AppLoadingScreen(safeMode: false, barAfter: Duration.zero), mode: FakeMode.data, full: true),
    'app_loading_safe': (build: (_) => const AppLoadingScreen(safeMode: true, barAfter: Duration.zero), mode: FakeMode.data, full: true),
    'language_picker': (build: (_) => const LanguagePickerScreen(), mode: FakeMode.data, full: true),
    'home_welcome': (build: (_) => const HomeScreen(), mode: FakeMode.data, full: true),
    'notification_centre': (build: (_) => const NotificationCentreScreen(), mode: FakeMode.data, full: true),
    'msgr_profile': (build: (_) => const MessengerProfileScreen(), mode: FakeMode.data, full: true),
    'contacts': (build: (_) => const ContactsScreen(), mode: FakeMode.data, full: true),
    // c1-contacts: disclosure before the OS prompt, then the synced
    // WhatsApp-style list (On Assisto first, Invite for the rest).
    'c1_contacts_disclosure': (build: (_) { SharedPreferences.setMockInitialValues({}); return const ContactsScreen(source: C1GallerySource()); }, mode: FakeMode.data, full: true),
    'c1_contacts_synced': (build: (_) { SharedPreferences.setMockInitialValues({'c1_contacts_consent_v1': true}); return const ContactsScreen(source: C1GallerySource()); }, mode: FakeMode.data, full: true),
    // channels (2 Nov): My Circle channels + communities others can find.
    'chx_channels': (build: (_) => const ChannelListScreen(), mode: FakeMode.data, full: true),
    // circle-extras: linked phones, the main-phone link sheet, the new phone's screen
    'cx_linked_devices': (build: (_) => const LinkedDevicesScreen(), mode: FakeMode.data, full: true),
    'cx_linked_devices_empty': (build: (_) => const LinkedDevicesScreen(), mode: FakeMode.empty, full: true),
    'cx_link_sheet': (build: (_) => Scaffold(body: Builder(builder: (ctx) => LinkPhoneSheet(api: ctx.read<AppState>().api))), mode: FakeMode.data, full: true),
    'cx_link_phone': (build: (_) => const LinkPhoneScreen(startWithCamera: false), mode: FakeMode.data, full: true),
    'chx_channels_empty': (build: (_) => const ChannelListScreen(), mode: FakeMode.empty, full: true),
    'chx_directory': (build: (_) => const DiscoverScreen(), mode: FakeMode.data, full: true),
    'chx_channel': (build: (_) => const ChannelDetailScreen(channelId: 11), mode: FakeMode.data, full: true),
    'chx_share': (build: (l) => Scaffold(body: Builder(builder: (ctx) => SpaceInviteSheet(url: 'https://lifeassisto.com/ch/dhaka_bazar', title: AppLocalizations.of(ctx).chxShareChannelTitle, note: AppLocalizations.of(ctx).chxSharePublicNote))), mode: FakeMode.data, full: true),
    'chx_communities': (build: (_) => CommunitiesHomeScreen(identity: _identity), mode: FakeMode.data, full: true),
    'chx_communities_empty': (build: (_) => CommunitiesHomeScreen(identity: _identity), mode: FakeMode.empty, full: true),
    'chx_community': (build: (l) => CommunityDetailScreen(community: <String, dynamic>{'id': 31, 'name': l == 'bn' ? 'মিরপুর ১০ প্রতিবেশী' : 'Mirpur 10 neighbours', 'viewer_role': 'admin', 'description': l == 'bn' ? 'ব্লক সি — বাজার, নিরাপত্তা, পানি-বিদ্যুৎ' : 'Block C — market, security, utilities'}, identity: _identity), mode: FakeMode.data, full: true),
    'chx_join_link': (build: (_) => SpaceLinkScreen(link: SpaceLink.parse('https://lifeassisto.com/cm/k7m2p9q4rt')!), mode: FakeMode.data, full: true),
    // cm-invite-count: the 6-group HalalAdz community — rules under
    // Announcements / Help, "1 member" / "2 members" / bn digits.
    'cmx_halaladz': (build: (l) => CommunityDetailScreen(community: <String, dynamic>{'id': 35, 'name': 'HalalAdz', 'viewer_role': 'member', 'description': l == 'bn' ? 'HalalAdz-এর অফিসিয়াল কমিউনিটি' : 'The official HalalAdz community'}, identity: _identity), mode: FakeMode.data, full: true),
    'cmx_halaladz_bottom': (build: (l) => CommunityDetailScreen(community: <String, dynamic>{'id': 35, 'name': 'HalalAdz', 'viewer_role': 'member', 'description': l == 'bn' ? 'HalalAdz-এর অফিসিয়াল কমিউনিটি' : 'The official HalalAdz community'}, identity: _identity), mode: FakeMode.data, full: true),
    // hzteam: official community (7 groups) — publisher joins at once vs
    // everyone else asks; owner acting as HalalAdz Team; the bot member.
    'hzteam_publisher': (build: (_) => CommunityDetailScreen(community: const <String, dynamic>{'id': 36, 'name': 'HalalAdz Publisher Community', 'viewer_role': 'member'}, identity: _identity), mode: FakeMode.data, full: true),
    'hzteam_request': (build: (_) => CommunityDetailScreen(community: const <String, dynamic>{'id': 37, 'name': 'HalalAdz Publisher Community', 'viewer_role': 'member'}, identity: _identity), mode: FakeMode.data, full: true),
    'hzteam_switched': (build: (_) => ManagedBannerHost(debugActive: const ManagedActive(profileId: 61, name: 'HalalAdz Team'), child: CommunityDetailScreen(community: const <String, dynamic>{'id': 38, 'name': 'HalalAdz Publisher Community', 'viewer_role': 'admin'}, identity: _identity)), mode: FakeMode.data, full: true),
    'hzteam_bot_members': (build: (_) => Scaffold(appBar: AppBar(title: const Text('Help and questions')), body: ListView(children: [
          for (final m in const [
            {'name': 'HalalAdz Team', 'role': 'admin', 'is_self': false},
            {'name': 'HalalAdz Help', 'role': 'member', 'is_bot': true, 'is_self': false},
            {'name': 'Rubina Yasmin', 'role': 'member', 'is_self': false},
            {'name': 'Tanvir Hasan', 'role': 'member', 'is_self': true},
          ])
            CircleGroupMemberTile(member: m, viewerIsAdmin: false, adminCount: 1, onPromote: () {}, onDemote: () {}, onRemove: () {}),
        ])), mode: FakeMode.data, full: true),
    'hzteam_drawer_switch': (build: (_) => Scaffold(appBar: AppBar(title: const Text('Assisto')), body: ListView(children: const [
          ManagedSwitchTile(debugProfiles: [{'id': 61, 'name': 'HalalAdz Team'}]),
        ])), mode: FakeMode.data, full: true),
    // m3-circle: My Circle like WhatsApp — Add flow states, New chat, Requests.
    'm3_add_circle': (build: (_) => const M3AddToCircleScreen(), mode: FakeMode.data, full: true),
    'm3_add_found': (build: (_) => const M3AddToCircleScreen(initialNumber: '+880 1711-000777'), mode: FakeMode.data, full: true),
    'm3_add_notfound': (build: (_) => const M3AddToCircleScreen(initialNumber: '01999 888 777'), mode: FakeMode.data, full: true),
    'm3_new_chat': (build: (_) { SharedPreferences.setMockInitialValues({'c1_contacts_consent_v1': true}); return Builder(builder: (ctx) => ContactsScreen(source: const C1GallerySource(), title: AppLocalizations.of(ctx).msgrNewChat, header: M3NewChatActions(onAdd: () {}, onNewGroup: () {}, onNewCommunity: () {}, onInvite: () {}))); }, mode: FakeMode.data, full: true),
    'm3_requests': (build: (_) => const M3RequestsScreen(), mode: FakeMode.data, full: true),
    'cam_perm_ask': (build: (_) => CameraPermissionScreen(denied: false, onPrimary: () {}), mode: FakeMode.data, full: true),
    'cam_perm_denied': (build: (_) => CameraPermissionScreen(denied: true, onPrimary: () {}), mode: FakeMode.data, full: true),
    'home_top': (build: (_) => const HomeScreen(), mode: FakeMode.data, full: true),
    'enc_backup': (build: (_) => const EncryptedBackupScreen(), mode: FakeMode.data, full: true),
    'mood': (build: (_) => const VoiceMoodScreen(), mode: FakeMode.data, full: true),
    'proactive': (build: (_) => const ProactiveAiScreen(), mode: FakeMode.data, full: true),
    'area': (build: (_) => const AreaCommunityScreen(), mode: FakeMode.data, full: true),
    'doctor': (build: (_) => const DoctorSerialScreen(), mode: FakeMode.data, full: true),
    'supplier': (build: (_) => const SupplierMarketScreen(), mode: FakeMode.data, full: true),
    'demand': (build: (_) => const DemandMapScreen(), mode: FakeMode.data, full: true),
    'pa_star_deals': (build: (_) => const StarDealsScreen(), mode: FakeMode.data, full: true),
    'pa_vip': (build: (_) => const VipStakeholderScreen(), mode: FakeMode.data, full: true),
    'pa_letters': (build: (_) => const LettersScreen(), mode: FakeMode.data, full: true),
    'pa_voucher': (build: (_) => const ExpenseVoucherScreen(), mode: FakeMode.data, full: true),
    'quick_tools': (build: (_) => const QuickToolsScreen(), mode: FakeMode.data, full: true),
    // p2tools: Daily tools (flag daily_tools) — hub + every tool page.
    'dtools_hub': (build: (_) => const DailyToolsScreen(debugFavs: ['land', 'emi']), mode: FakeMode.data, full: true),
    'dtools_hub_empty': (build: (_) => const DailyToolsScreen(debugFavs: []), mode: FakeMode.data, full: true),
    for (final id in kDailyTools)
      'dtools_$id': (build: (_) => DailyToolPage(tool: id, debugNow: DateTime(2026, 11, 3)), mode: FakeMode.data, full: true),
    'daily_brief': (build: (_) => const DailyBriefScreen(), mode: FakeMode.data, full: true),
    'blog': (build: (_) => const BlogWriterScreen(), mode: FakeMode.data, full: true),
    'cv_builder': (build: (_) => const CvBuilderScreen(), mode: FakeMode.data, full: true),
    'doc_scan': (build: (_) => const DocScannerScreen(), mode: FakeMode.data, full: true),
    'transcribe': (build: (_) => const TranscriptionScreen(), mode: FakeMode.data, full: true),
    'travel': (build: (_) => const TravelPlannerScreen(), mode: FakeMode.data, full: true),
    // p3life (owner PART 3, 3 Nov): travel / wedding / food additions
    'p3l_trip': (build: (l) => TravelTripDetailScreen(trip: {'id': 1, 'destination': l == 'bn' ? 'শ্রীমঙ্গল' : 'Sreemangal', 'start': '2026-12-20', 'end': '2026-12-25'}), mode: FakeMode.data, full: true),
    'p3l_legs': (build: (_) => Builder(builder: (c) => Scaffold(appBar: AppBar(title: Text(AppLocalizations.of(c).p3lTabTransport)), body: const TravelLegsTab(tripId: 1))), mode: FakeMode.data, full: true),
    'p3l_legs_empty': (build: (_) => Builder(builder: (c) => Scaffold(appBar: AppBar(title: Text(AppLocalizations.of(c).p3lTabTransport)), body: const TravelLegsTab(tripId: 1))), mode: FakeMode.empty, full: true),
    'p3l_docs': (build: (_) => Builder(builder: (c) => Scaffold(appBar: AppBar(title: Text(AppLocalizations.of(c).p3lTabDocs)), body: TravelDocsTab(tripId: 1, tripEnd: _p3lIso(120)))), mode: FakeMode.data, full: true),
    'p3l_wed_sched': (build: (_) => Builder(builder: (c) => Scaffold(appBar: AppBar(title: Text(AppLocalizations.of(c).p3lTabSchedule)), body: const WeddingScheduleTab())), mode: FakeMode.data, full: true),
    'p3l_wed_vendors': (build: (_) => Builder(builder: (c) => Scaffold(appBar: AppBar(title: Text(AppLocalizations.of(c).p3lTabVendors)), body: const WeddingVendorsTab())), mode: FakeMode.data, full: true),
    'p3l_wed_gifts': (build: (_) => Builder(builder: (c) => Scaffold(appBar: AppBar(title: Text(AppLocalizations.of(c).p3lTabGifts)), body: const WeddingGiftsTab())), mode: FakeMode.data, full: true),
    'p3l_card': (build: (l) => InvitationCardScreen(event: {'title': l == 'bn' ? 'রিনা ও করিম' : 'Rina & Karim', 'event_date': '2026-12-12', 'venue': l == 'bn' ? 'সেনাকুঞ্জ, ঢাকা' : 'Senakunja, Dhaka'}), mode: FakeMode.data, full: true),
    'p3l_food': (build: (_) => const FoodLogScreen(), mode: FakeMode.data, full: true),
    'p3l_food_empty': (build: (_) => const FoodLogScreen(), mode: FakeMode.empty, full: true),
    'contract': (build: (_) => const ContractAnalyzerScreen(), mode: FakeMode.data, full: true),
    'cost_est': (build: (_) => const CostEstimatorScreen(), mode: FakeMode.data, full: true),
    'mock_iv': (build: (_) => const MockInterviewScreen(), mode: FakeMode.data, full: true),
    'lang_partner': (build: (_) => const LanguagePartnerScreen(), mode: FakeMode.data, full: true),
    // lpapp: Language Partner V2 — the 4 owner-approved screens + hub, life list, vocab
    'lp2_start': (build: (_) => const LanguagePartnerScreen(), mode: FakeMode.data, full: true),
    // mockup 78 (waiting for the owner's yes): the English course button on the Life English card
    'lp2_start_encourse': (build: (_) => const LanguagePartnerScreen(showEnglishCourse: true), mode: FakeMode.data, full: true),
    // mockup 85 (YES, inbox 035): the IELTS-style prep course entry on the IELTS card (before = switch off)
    'lp2_start_ieltsprep': (build: (_) => const LanguagePartnerScreen(showIeltsPrep: true), mode: FakeMode.data, full: true),
    'lp2_start_noielts': (build: (_) => const LanguagePartnerScreen(showIeltsPrep: false), mode: FakeMode.data, full: true),
    'lp2_result': (build: (l) => LpMockResultScreen(
        title: l == 'bn' ? 'অ্যাকাডেমিক মক ১' : 'Academic mock 1',
        sections: const ['listening', 'reading', 'writing', 'speaking'],
        bands: const {'listening': 7.0, 'reading': 6.5, 'writing': 6.0, 'speaking': 6.0},
        overall: 6.5,
        finish: fakeLp2Finish(),
        details: {'listening': fakeLp2Mark('listening'), 'reading': fakeLp2Mark('reading')},
        weakTags: const ['tfng', 'spelling']), mode: FakeMode.data, full: true),
    'lp2_roleplay': (build: (_) => LpRolePlayScreen(scenario: lp2Scenario('embassy'), debugGuidedDone: true), mode: FakeMode.data, full: true),
    'lp2_companion': (build: (_) => const LpCompanionScreen(
        debugAnswers: {1: 'library', 2: 'Tuesdays', 3: 'B', 4: 'parking', 5: 'TRUE', 6: 'C', 7: 'the old bridge', 8: 'NOT GIVEN'},
        debugKey: {1: 'library', 2: 'Tuesday', 3: 'B', 4: 'parking', 5: 'NOT GIVEN', 6: 'C', 7: 'bridge', 8: 'NOT GIVEN'}),
        mode: FakeMode.data, full: true),
    'lp2_hub': (build: (_) => const LpIeltsHub(), mode: FakeMode.data, full: true),
    'lp2_life': (build: (_) => const LpLifeListScreen(), mode: FakeMode.data, full: false),
    'lp2_vocab': (build: (_) => const LpVocabScreen(), mode: FakeMode.data, full: false),
    // p2lang: IELTS practice (hub + streak, pronunciation result, writing
    // checklist + AI estimate, reading passage, load failure)
    'ielts_hub': (build: (_) => const IeltsScreen(), mode: FakeMode.data, full: true),
    'ielts_hub_fail': (build: (_) => const IeltsScreen(), mode: FakeMode.fail, full: true),
    'ielts_pron_result': (build: (_) => IeltsPronPractice(ctx: Object(), row: (fakeIeltsContent()['pron'] as List).first as Map<String, dynamic>, debugHeard: 'students start is school spring'), mode: FakeMode.data, full: true),
    'ielts_writing_result': (build: (_) => IeltsWritingPractice(ctx: Object(), task: 't2', row: ((fakeIeltsContent()['writing'] as Map)['t2'] as List).first as Map<String, dynamic>, debugText: 'Some people believe online study works. However, I think classrooms help.', debugResult: fakeIeltsWritingResult()), mode: FakeMode.data, full: true),
    // p2lang framework: 8 language cards (owner mockup), English pack, mock result, role-play
    'ielts_learn_home': (build: (_) => Builder(builder: (c) => Scaffold(appBar: AppBar(title: Text(AppLocalizations.of(c).lpTitle)), body: ListView(padding: const EdgeInsets.all(16), children: const [LanguageCatalogSection()]))), mode: FakeMode.data, full: true),
    'ielts_learn_pack': (build: (_) => const LanguagePackScreen(lang: 'en', title: 'IELTS · PTE'), mode: FakeMode.data, full: true),
    'ielts_learn_mock_result': (build: (_) => MockTestPage(pack: Object(), mock: (fakeLearnPack()['mock'] as List).first as Map<String, dynamic>, debugResult: fakeLearnMockResult()), mode: FakeMode.data, full: true),
    'ielts_learn_roleplay': (build: (_) => ScenarioChatPage(pack: Object(), scenario: (fakeLearnPack()['scenarios'] as List).first as Map<String, dynamic>), mode: FakeMode.data, full: true),
    // langmulti: real Arabic / Chinese / German pack lessons (script first)
    'ielts_learn_ar_letters': (build: (_) => LessonPage(pack: Object(), lesson: langmultiLesson('ar-s1')), mode: FakeMode.data, full: true),
    'ielts_learn_ar_rights': (build: (_) => LessonPage(pack: Object(), lesson: langmultiLesson('ar-x1')), mode: FakeMode.data, full: true),
    'ielts_learn_zh_tones': (build: (_) => LessonPage(pack: Object(), lesson: langmultiLesson('zh-p1')), mode: FakeMode.data, full: true),
    'ielts_learn_de_lesson': (build: (_) => LessonPage(pack: Object(), lesson: langmultiLesson('de-a1-1')), mode: FakeMode.data, full: true),
    // learnwire: per-language text, writing checklist + speaking prompts, Arabic/CJK/pinyin fonts, certificate offers, Gulf tile
    'lw_ar_mock_graded': (build: (_) => _LwFlags(child: MockTestPage(pack: Object(), mock: langmultiMock('ar'), lang: 'ar', debugResult: lwArResult())), mode: FakeMode.data, full: true),
    'lw_zh_writing': (build: (_) => MockTestPage(pack: Object(), mock: lwZhMock(), lang: 'zh', debugResult: const {'level': 'HSK1', 'score_pct': 0, 'correct': 0, 'total': 0, 'open': [{'id': 'zh-lw-w1', 'checks': [{'ok': true}, {'ok': false}]}]}), mode: FakeMode.data, full: true),
    'lw_speak_zh': (build: (_) => SpeakPromptPage(prompt: (((lwZhMock()['sections'] as List)[1] as Map)['speak_prompts'] as List).first as Map<String, dynamic>, debugHeard: '你好，我叫阿里。'), mode: FakeMode.data, full: true),
    'lw_probashi_gulf': (build: (_) => _LwFlags(child: Scaffold(appBar: AppBar(), body: ListView(padding: const EdgeInsets.all(16), children: const [LearnForWorkTile(abroadOffsetMin: 240), SizedBox(height: 16), LearnForWorkTile(abroadOffsetMin: 540)]))), mode: FakeMode.data, full: true),
    'lw_jft_section': (build: (_) => MockTestPage(pack: Object(), mock: lwJftMock(), lang: 'ja'), mode: FakeMode.data, full: true),
    'lw_ko_lesson_listen': (build: (_) => LessonPage(pack: Object(), ttsLocale: 'ko-KR', lesson: const {'id': 'ko-lw', 'title_en': 'Greetings', 'title_bn': 'সম্ভাষণ', 'items': [{'kind': 'vocab', 'target': '안녕하세요', 'roman': 'annyeonghaseyo', 'bn': 'হ্যালো / আসসালামু আলাইকুম', 'en': 'Hello'}, {'kind': 'vocab', 'target': 'おはようございます', 'roman': 'ohayou gozaimasu', 'bn': 'সুপ্রভাত', 'en': 'Good morning'}]}), mode: FakeMode.data, full: true),
    'lw_quran_cert': (build: (_) => _LwFlags(child: QuranLearnScreen(progress: lwQaidaDone())), mode: FakeMode.data, full: true),
    'ielts_reading': (build: (_) => IeltsReadingPractice(ctx: Object(), row: (fakeIeltsContent()['reading'] as List).first as Map<String, dynamic>), mode: FakeMode.data, full: true),
    // langkoja: Korea → EPS-TOPIK / Japan → JFT-Basic work paths (Probashi), phone-voice listening
    'lk_probashi_tiles': (build: (_) => Scaffold(body: ListView(padding: const EdgeInsets.all(16), children: const [WorkLanguagePathTiles(debugForceOn: true)])), mode: FakeMode.data, full: true),
    'lk_path_korea': (build: (_) => const WorkPathScreen(lang: 'ko', title: 'EPS-TOPIK'), mode: FakeMode.data, full: true),
    'lk_path_japan': (build: (_) => const WorkPathScreen(lang: 'ja', title: 'JFT-Basic'), mode: FakeMode.data, full: true),
    'lk_path_fail': (build: (_) => const WorkPathScreen(lang: 'ko', title: 'EPS-TOPIK'), mode: FakeMode.fail, full: true),
    'lk_listen': (build: (_) => const ListeningPracticePage(lang: 'ko', title: 'EPS-TOPIK'), mode: FakeMode.data, full: true),
    'lk_listen_result': (build: (_) => ListeningPracticePage(lang: 'ko', title: 'EPS-TOPIK', debugData: fakeListening('ko'), debugResult: fakeListeningResult()), mode: FakeMode.data, full: true),
    'spending': (build: (_) => const SpendingAdviceScreen(), mode: FakeMode.data, full: true),
    'price_radar': (build: (_) => const PriceRadarScreen(), mode: FakeMode.data, full: true),
    // moneybar: official TCB not fetched + no own logs; the official list page
    'mb_price_radar_empty': (build: (_) => const PriceRadarScreen(), mode: FakeMode.empty, full: true),
    'mb_official_list': (build: (_) => OfficialPricesScreen(data: OfficialPrices.fromJson(const {
          'connected': true, 'date': '2026-11-01', 'markets': 'Mirpur-6, Malibagh',
          'items': [
            {'name': 'Rice (coarse)', 'unit': 'per kg', 'group': '', 'min': 50, 'max': 55, 'week_min': 50, 'week_max': 55},
            {'name': 'Onion (local)', 'unit': 'per kg', 'group': 'Spices', 'min': 50, 'max': 60, 'week_min': 45, 'week_max': 50},
          ]})), mode: FakeMode.data, full: true),
    'health_tl': (build: (_) => const HealthTimelineScreen(), mode: FakeMode.data, full: true),
    'wellness': (build: (_) => const WellnessTrackerScreen(), mode: FakeMode.data, full: true),
    'challenges': (build: (_) => const DailyChallengesScreen(), mode: FakeMode.data, full: true),
    'saved': (build: (_) => const SavedItemsScreen(), mode: FakeMode.data, full: true),
    'kid': (build: (_) => const KidSchoolScreen(), mode: FakeMode.data, full: true),
    'fitness': (build: (_) => const FitnessPartnerScreen(), mode: FakeMode.data, full: true),
    // p2food: food photo -> calories (data / first-run empty / offline)
    'food_cal': (build: (_) => const FoodCaloriesScreen(), mode: FakeMode.data, full: true),
    'food_cal_empty': (build: (_) => const FoodCaloriesScreen(), mode: FakeMode.empty, full: true),
    'food_cal_fail': (build: (_) => const FoodCaloriesScreen(), mode: FakeMode.fail, full: true),
    'staff': (build: (_) => const DomesticStaffScreen(), mode: FakeMode.data, full: true),
    'savings': (build: (_) => const SavingsChallengeScreen(), mode: FakeMode.data, full: true),
    'security': (build: (_) => const SecurityCheckupScreen(), mode: FakeMode.data, full: true),
    'farmer': (build: (_) => const FarmerModeScreen(), mode: FakeMode.data, full: true),
    'trust': (build: (_) => const TrustPageScreen(), mode: FakeMode.data, full: true),
    'meter': (build: (_) => const PrepaidMeterScreen(), mode: FakeMode.data, full: true),
    'qurbani': (build: (_) => const QurbaniScreen(), mode: FakeMode.data, full: true),
    'probashi': (build: (_) => const ProbashiScreen(), mode: FakeMode.data, full: true),
    // amarket (flag assisto_market): Assisto Market v1 with a fake server.
    'amk_needs': (build: (_) => MarketScreen(source: FakeMarketSource()), mode: FakeMode.data, full: true),
    'amk_needs_empty': (build: (_) => MarketScreen(source: FakeMarketSource(empty: true)), mode: FakeMode.data, full: true),
    'amk_group': (build: (_) => MarketScreen(source: FakeMarketSource(), initialTab: 1), mode: FakeMode.data, full: true),
    'amk_sell_apply': (build: (_) => MarketScreen(source: FakeMarketSource(sellerStatus: null), initialTab: 2), mode: FakeMode.data, full: true),
    'amk_sell_feed': (build: (_) => MarketScreen(source: FakeMarketSource(), initialTab: 2), mode: FakeMode.data, full: true),
    'amk_deals': (build: (_) => MarketScreen(source: FakeMarketSource(), initialTab: 3), mode: FakeMode.data, full: true),
    'amk_offers': (build: (_) => MarketNeedScreen(source: FakeMarketSource(), needId: 7), mode: FakeMode.data, full: true),
    'amk_bid': (build: (_) => MarketNeedScreen(source: FakeMarketSource(), needId: 9), mode: FakeMode.data, full: true),
    // mock08-20: owner mockups 08 (seller verification, offer codes) and 20
    // (Market safety line) — after-vs-mockup comparison shots
    'amk_verify': (build: (l) => SellerVerifyScreen(source: FakeSellerVerifySource(lang: l), picker: FakePicker().call), mode: FakeMode.data, full: true),
    'amk_verify_wallet_wait': (build: (l) => SellerVerifyScreen(source: FakeSellerVerifySource(lang: l, states: {'nid': 'approved', 'trade': 'approved', 'shop_photo': 'submitted', 'wallet': 'pending_sms'}), picker: FakePicker().call), mode: FakeMode.data, full: true),
    'amk_guide_safety': (build: (_) => Builder(builder: (c) => Scaffold(appBar: AppBar(title: Text(AppLocalizations.of(c).amkTitle)), body: const MarketGuideSheet())), mode: FakeMode.data, full: true),
    'prochar_offer_codes': (build: (l) => OfferCodesScreen(source: FakeOfferCodeSource(lang: l)), mode: FakeMode.data, full: true),
    'prochar_offer_codes_empty': (build: (l) => OfferCodesScreen(source: FakeOfferCodeSource(empty: true, lang: l)), mode: FakeMode.data, full: true),
    'student': (build: (_) => const StudentCornerScreen(), mode: FakeMode.data, full: true),
    'wedding': (build: (_) => const WeddingEventsScreen(), mode: FakeMode.data, full: true),
    'task_mgr': (build: (_) => const TaskManagerScreen(), mode: FakeMode.data, full: true),
    // p2plan: AI daily planner (plan + honest empty day)
    'dp_plan': (build: (_) => const DayPlannerScreen(), mode: FakeMode.data, full: true),
    'dp_empty': (build: (_) => const DayPlannerScreen(), mode: FakeMode.empty, full: true),
    'mess_acct': (build: (_) => const MessAccountingScreen(), mode: FakeMode.data, full: true),
    // messv2: list empty state, the shared mess (meals tab), month-end tab
    'mess_v2_empty': (build: (_) => const MessAccountingScreen(), mode: FakeMode.empty, full: true),
    'mess_v2_meals': (build: (_) => const MessDetailScreen(messId: 1), mode: FakeMode.data, full: true),
    'mess_v2_month': (build: (_) => const MessDetailScreen(messId: 1, initialTab: 3), mode: FakeMode.data, full: true),
    // gap-money: edit history says WHAT changed (made-up sample rows)
    'mess_v2_history': (build: (_) => Scaffold(body: SafeArea(child: SingleChildScrollView(padding: const EdgeInsets.all(16), child: MessHistoryList(rows: const [
      {'actor': 'Babu', 'action': 'bazar.edit', 'at': '2026-11-05T14:20:00+06:00', 'before': {'amount': 50000, 'date': '2026-11-05'}, 'after': {'amount': 500000, 'date': '2026-11-05'}},
      {'actor': 'Amin', 'action': 'charge.add', 'at': '2026-11-03T09:05:00+06:00', 'before': {}, 'after': {'amount': 70000, 'date': '2026-11-03', 'kind': 'wifi'}},
      {'actor': 'Chaya', 'action': 'meal.set', 'at': '2026-11-02T23:40:00+06:00', 'before': {'date': '2026-11-03'}, 'after': {'date': '2026-11-03', 'b': 0, 'l': 1, 'd': 1, 'offline_saved_at': '2026-11-02T21:30:00+06:00'}},
      {'actor': 'Amin', 'action': 'deposit.delete', 'at': '2026-11-02T10:00:00+06:00', 'before': {'amount': 12345678, 'date': '2026-11-02'}, 'after': {}},
    ])))), mode: FakeMode.data, full: true),
    'expense_split': (build: (_) => const ExpenseSplitScreen(), mode: FakeMode.data, full: true),
    'samity': (build: (_) => const SamityScreen(), mode: FakeMode.data, full: true),
    'landlord': (build: (_) => const LandlordTenantScreen(), mode: FakeMode.data, full: true),
    'pa_hub': (build: (_) => const PaHubScreen(), mode: FakeMode.data, full: true),
    'pa_schedule': (build: (_) => const PaScheduleScreen(), mode: FakeMode.data, full: true),
    'pa_visitor': (build: (_) => const VisitorFilterScreen(), mode: FakeMode.data, full: true),
    'pa_liaison': (build: (_) => const LiaisonScreen(), mode: FakeMode.data, full: true),
    // pssec: Personal Secretary Today brief + pick-up from a pasted message
    // p2career (flag career_plus): CV style/ATS/PDF, Find jobs, role interview
    'crr_cv_export': (build: (_) => const CvExportScreen(recordId: 1), mode: FakeMode.data, full: true),
    'crr_jobs_find': (build: (_) => const JobFindScreen(), mode: FakeMode.data, full: true),
    'crr_jobs_find_empty': (build: (_) => const JobFindScreen(), mode: FakeMode.empty, full: true),
    // mock07 / mock20 (owner mockups 07_job_alerts, 07_job_apply_cv,
    // 20_job_reliefweb_card): after-vs-mockup shots (test/mockups/mockup_compare_test.dart)
    'crr_job_alerts': (build: (_) => const JobAlertsScreen(), mode: FakeMode.data, full: true),
    'crr_job_alerts_empty': (build: (_) => const JobAlertsScreen(), mode: FakeMode.empty, full: true),
    'crr_job_apply_cv': (build: (l) => fakeApplyCvPage(bn: l == 'bn'), mode: FakeMode.data, full: true),
    'crr_jobs_reliefweb': (build: (_) => const JobFindScreen(initialQuery: 'officer'), mode: FakeMode.data, full: true),
    'crr_interview_roles': (build: (_) => const InterviewRoleScreen(), mode: FakeMode.data, full: true),
    'psec_today': (build: (_) => const PsTodayScreen(), mode: FakeMode.data, full: true),
    'psec_today_empty': (build: (_) => const PsTodayScreen(), mode: FakeMode.empty, full: true),
    'psec_pickup': (build: (_) => Scaffold(body: SafeArea(child: PsPickupSheet(initialText: kPsecShotMessage, now: DateTime(2026, 11, 2, 10)))), mode: FakeMode.data, full: true),
    'pa_tasks': (build: (_) => const PersonalTasksScreen(), mode: FakeMode.data, full: true),
    'pa_delegate': (build: (_) => const DelegateAccessScreen(), mode: FakeMode.data, full: true),
    'msg_privacy': (build: (_) => const MsgrSetMessagePrivacyScreen(), mode: FakeMode.data, full: true),
    'ai_knowledge': (build: (_) => const AiKnowledgeScreen(), mode: FakeMode.data, full: true),
    'cost_flags': (build: (_) => const CostFlagsScreen(), mode: FakeMode.data, full: true),
    // d1-discover: owner Discover manager — list, editor (sponsored card with
    // live preview), sponsor report.
    'discover_mgr': (build: (_) => const DiscoverManagerScreen(), mode: FakeMode.data, full: true),
    'discover_edit': (build: (_) => DiscoverCardEditScreen(card: fakeDiscoverAdminCards().first, meta: const {
      'routes': ['photo_enhance', 'plans', 'notes'], 'icons': ['shopping_bag', 'star', 'campaign']}), mode: FakeMode.data, full: true),
    'discover_report': (build: (_) => const DiscoverReportScreen(cardId: 20, title: 'Fresh Market'), mode: FakeMode.data, full: true),
    // discms: the owner's new Discover card types on Home (same card box).
    'discms_cards': (build: (_) => Scaffold(body: SafeArea(child: ListView(padding: const EdgeInsets.all(16), children: [
      for (final c in const [
        DiscoverItem(id: 1, key: 'wn', type: DiscoverItem.whatsNew, titleBn: 'নোটে এখন ভয়েস', titleEn: 'Voice in Notes', descBn: 'বলুন, অ্যাসিস্টো লিখে রাখবে।', descEn: 'Speak and Assisto writes it down.', icon: 'lightbulb', route: 'notes'),
        DiscoverItem(id: 2, key: 'of', type: DiscoverItem.offer, titleBn: 'প্রিমিয়ামে ৩০% ছাড়', titleEn: '30% off Premium', descBn: 'এই সপ্তাহে প্রথম মাস।', descEn: 'First month, this week only.', icon: 'local_offer', route: 'plans'),
        DiscoverItem(id: 3, key: 'sp', type: DiscoverItem.sponsored, titleBn: 'ফ্রেশ মার্কেট', titleEn: 'Fresh Market', descBn: 'তাজা সবজি ঘরে পৌঁছে দেওয়া হয়।', descEn: 'Fresh vegetables delivered to your door.', icon: 'shopping_bag', route: 'offers'),
      ])
        Padding(padding: const EdgeInsets.only(bottom: 12), child: Builder(builder: (ctx) => DiscoverCardV2(item: c, onTap: () => ChatNav.push(ctx, c.route)))),
    ]))), mode: FakeMode.data, full: true),
    'server_addr': (build: (_) => const ServerAddressScreen(), mode: FakeMode.data, full: true),
    'app_update': (build: (_) => const AppUpdateScreen(), mode: FakeMode.data, full: true),
    'about': (build: (_) => const AboutScreen(), mode: FakeMode.data, full: true),
    'support_center': (build: (_) => const SupportCenterScreen(), mode: FakeMode.data, full: true),
    'social': (build: (_) => const SocialComposeScreen(), mode: FakeMode.data, full: true),
    'admin_users': (build: (_) => const AdminUsersScreen(), mode: FakeMode.data, full: true),
    'admin_mod': (build: (_) => const AdminModerationScreen(), mode: FakeMode.data, full: true),
    'money_budget': (build: (_) => const MoneyBudgetScreen(), mode: FakeMode.data, full: true),
    'money_tax': (build: (_) => const MoneyTaxScreen(), mode: FakeMode.data, full: true),
    'money_wrapped': (build: (_) => const MoneyWrappedScreen(), mode: FakeMode.data, full: true),
    'money_voice': (build: (_) => const MoneyVoiceScreen(), mode: FakeMode.data, full: true),
    // Part 3 (a3-voice): Assisto Voice — welcome, live listening, result
    // cards, the outgoing-action confirm sheet, and the settings card.
    'voice_assistant': (build: (_) => const VoiceAssistantScreen(autoListen: false), mode: FakeMode.data, full: true),
    'voice_listening': (build: (l) => VoiceAssistantScreen(autoListen: false, debugListening: true, debugPartial: l == 'bn' ? 'আম্মুকে ফোন দাও' : 'Call Ammu'), mode: FakeMode.data, full: true),
    'voice_results': (build: (l) => Builder(builder: (ctx) {
      final t = AppLocalizations.of(ctx);
      // qa2: the values va_actions really produces (_clock/_time + the
      // parsed title, NumberFormat amount) — not literal '5:00' / '৳500'.
      final when = t.vaTodayAt(l == 'bn' ? '${t.vaPartAfternoon} ৫:০০' : '5:00 PM');
      final who = l == 'bn' ? 'আম্মুকে ফোন' : 'Call Mum';
      final amt = l == 'bn' ? '৳৫০০' : '৳500';
      return VoiceAssistantScreen(autoListen: false, debugTurns: [
        VaTurn(t.vaExReminder, VaOutcome(t.vaReminderSet(who, when), icon: Icons.notifications_active_rounded, title: who, subtitle: when, buttons: [VaButton(t.vaUndo, Icons.undo_rounded, () async {})])),
        VaTurn(t.vaExExpense, VaOutcome(t.vaExpenseLogged(amt, t.vaCatGroceries), icon: Icons.receipt_long_rounded, title: amt, subtitle: t.vaCatGroceries, buttons: [VaButton(t.vaUndo, Icons.undo_rounded, () async {})])),
        VaTurn(t.vaExTorch, VaOutcome(t.vaTorchOn, icon: Icons.flashlight_on_rounded, buttons: [VaButton(t.vaTurnOff, Icons.flashlight_off_rounded, () async {})])),
      ]);
    }), mode: FakeMode.data, full: true),
    'voice_confirm': (build: (l) => Builder(builder: (ctx) {
      final t = AppLocalizations.of(ctx);
      return Scaffold(body: Align(alignment: Alignment.bottomCenter, child: Material(
        elevation: 6, borderRadius: const BorderRadius.vertical(top: Radius.circular(28)),
        color: Theme.of(ctx).colorScheme.surfaceContainerLow,
        child: Padding(padding: const EdgeInsets.only(top: 24), child: VaConfirmSheet(
          icon: Icons.call_rounded, title: t.vaConfirmCallTitle(l == 'bn' ? 'আম্মু' : 'Ammu'),
          choices: const [{'name': 'Ammu', 'phone': '01711-000000'}, {'name': 'Ammu (office)', 'phone': '01811-000000'}],
          confirmLabel: t.vaCallNow, debugListening: true)))));
    }), mode: FakeMode.data, full: true),
    'voice_sos_confirm': (build: (_) => Builder(builder: (ctx) {
      final t = AppLocalizations.of(ctx);
      return Scaffold(body: Align(alignment: Alignment.bottomCenter, child: Material(
        elevation: 6, borderRadius: const BorderRadius.vertical(top: Radius.circular(28)),
        color: Theme.of(ctx).colorScheme.surfaceContainerLow,
        child: Padding(padding: const EdgeInsets.only(top: 24), child: VaConfirmSheet(
          icon: Icons.sos_rounded, title: t.vaConfirmSosTitle, detail: t.vaConfirmSosBody,
          confirmLabel: t.vaSendSos, danger: true)))));
    }), mode: FakeMode.data, full: true),
    'voice_settings': (build: (_) => const VoiceAssistantSettingsScreen(debugStatic: true), mode: FakeMode.data, full: true),
    'voice_onboarding': (build: (_) => const Scaffold(body: SafeArea(child: VaOnboardingStep())), mode: FakeMode.data, full: true),
    'voice_settings_bottom': (build: (_) => const VoiceAssistantSettingsScreen(debugStatic: true), mode: FakeMode.data, full: true),
    // k1-wake: "Hey Assisto" (openWakeWord) — listening card, paused card,
    // prominent disclosure, OEM keep-alive guide.
    'voice_wake_on_bottom': (build: (_) => const VoiceAssistantSettingsScreen(debugStatic: true, debugWake: WakeStatus(WakeRun.listening, wanted: true)), mode: FakeMode.data, full: true),
    'voice_wake_paused_bottom': (build: (_) => const VoiceAssistantSettingsScreen(debugStatic: true, debugWake: WakeStatus(WakeRun.paused, reason: 'battery', wanted: true)), mode: FakeMode.data, full: true),
    'voice_wake_disclosure': (build: (_) => const WakeDisclosureScreen(), mode: FakeMode.data, full: true),
    'voice_wake_oem': (build: (_) => const WakeOemGuideScreen(debugMaker: 'realme'), mode: FakeMode.data, full: true),
    'action_center': (build: (_) => const ActionCenterScreen(), mode: FakeMode.data, full: true),
    'disaster_alerts': (build: (_) => const DisasterAlertsScreen(), mode: FakeMode.data, full: true),
    'offline_status': (build: (_) => const OfflineStatusScreen(), mode: FakeMode.data, full: true),
    'safe_arrival': (build: (_) => const SafeArrivalScreen(), mode: FakeMode.data, full: true),
    'password_reset': (build: (_) => const PasswordResetScreen(), mode: FakeMode.data, full: true),
    // ---- o1-otp ----
    'otp_verify': (build: (_) => OtpVerifyScreen(backend: FakeOtpBackend(), purpose: 'login', phone: '01712345678', title: 'Assisto'), mode: FakeMode.data, full: true),
    'otp_sms_off': (build: (_) => OtpVerifyScreen(backend: FakeOtpBackend(smsEnabled: false), purpose: 'login', phone: '01712345678', title: 'Assisto'), mode: FakeMode.data, full: true),
    // signup-otp: emailed code — Spam hint, countdown, "Create an account"
    'otp_email_new_user': (build: (_) => OtpVerifyScreen(backend: FakeOtpBackend(smsEnabled: false, emailEnabled: true), purpose: 'login', email: 'new@example.com', emailFirst: true, title: 'Assisto', onLeave: (_) {}), mode: FakeMode.data, full: true),
    'otp_login': (build: (_) => OtpLoginScreen(backend: FakeOtpBackend()), mode: FakeMode.data, full: true),
    'otp_reset': (build: (_) => OtpResetScreen(backend: FakeOtpBackend()), mode: FakeMode.data, full: true),
    'password_reset_sms': (build: (_) => PasswordResetScreen(otpBackend: FakeOtpBackend()), mode: FakeMode.data, full: true),
    // ---- /o1-otp ----
    // recovery (owner Part 8): Account & security, forgot password, support recovery
    'recov_account': (build: (_) => AccountSecurityScreen(backend: FakeAccountSecurity(), otpBackend: FakeOtpBackend()), mode: FakeMode.data, full: true),
    'recov_account_alerts': (build: (_) => AccountSecurityScreen(backend: FakeAccountSecurity(state: FakeAccountSecurity.sample(alerts: true, email: true)), otpBackend: FakeOtpBackend()), mode: FakeMode.data, full: true),
    'recov_password': (build: (_) => ChangePasswordScreen(backend: FakeAccountSecurity()), mode: FakeMode.data, full: true),
    'recov_forgot': (build: (_) => ForgotPasswordScreen(backend: FakeAccountSecurity(), otpBackend: FakeOtpBackend()), mode: FakeMode.data, full: true),
    'recov_support_form': (build: (_) => SupportRecoveryScreen(backend: FakeAccountSecurity(), otpBackend: FakeOtpBackend(), store: MemoryRefStore()), mode: FakeMode.data, full: true),
    'recov_support_status': (build: (_) => SupportRecoveryScreen(backend: FakeAccountSecurity(), otpBackend: FakeOtpBackend(), store: MemoryRefStore({'ref': 'AB12CD34', 'secret': 's', 'contact': '01611000004'})), mode: FakeMode.data, full: true),
    // ---- /recovery ----
    // gap-recovery: "Is your old phone lost?" right after a code sign-in
    'recov_lost_check': (build: (_) => LostPhoneCheckScreen(backend: FakeAccountSecurity(), others: FakeAccountSecurity.sample().devices.where((d) => !d.current).toList()), mode: FakeMode.data, full: true),
    // emailrel: saved sign-in email bounces -> "please check your email address"
    'emailrel_bouncing': (build: (_) => EmailVerifyScreen(backend: FakeOtpBackend(emailEnabled: true, verifiedEmail: 'rahim@example.com', emailBouncing: true)), mode: FakeMode.data, full: true),
    // framebar: SMS off at launch -> honest email-code sign-in
    'fb_login_email_code': (build: (_) => LoginScreen(otpBackend: FakeOtpBackend(smsEnabled: false, emailEnabled: true)), mode: FakeMode.data, full: true),
    'fb_otp_email_login': (build: (_) => OtpLoginScreen(backend: FakeOtpBackend(smsEnabled: false, emailEnabled: true), emailMode: true), mode: FakeMode.data, full: true),
    'fb_otp_email_sent': (build: (_) => OtpVerifyScreen(backend: FakeOtpBackend(smsEnabled: false, emailEnabled: true), purpose: 'login', email: 'rahim@example.com', emailFirst: true, title: 'Assisto'), mode: FakeMode.data, full: true),
    'name_about': (build: (_) => const NameAboutScreen(), mode: FakeMode.data, full: true),
    'owner_analytics': (build: (_) => const OwnerAnalyticsScreen(), mode: FakeMode.data, full: true),
    'payment_ladder': (build: (_) => const PaymentLadderScreen(), mode: FakeMode.data, full: true),
    'elderly_home': (build: (_) => const ElderlyHomeScreen(), mode: FakeMode.data, full: true),
    'chat': (build: (l) => Scaffold(appBar: AppBar(title: const Text('Assisto')), body: AgentThreadScreen(debugSeed: _chat(l))), mode: FakeMode.data, full: true),
    'ps_assistant': (build: (l) => Scaffold(appBar: AppBar(title: const Text('Assisto')), body: AgentThreadScreen(debugSeed: _chatStore(l))), mode: FakeMode.data, full: true), // order5
    'chat_voice': (build: (l) => Scaffold(appBar: AppBar(title: const Text('Assisto')), body: AgentThreadScreen(debugSeed: const [], debugListening: true)), mode: FakeMode.data, full: true),
    'drawer': (build: (_) => Scaffold(body: Row(children: [AppDrawer(onNewChat: () {}, debugCircle: const CircleBadgeState(unread: 3, missed: true))])), mode: FakeMode.data, full: true),
    // Owner order after build 146: sidebar "Assisto AI" -> one chats page.
    'assisto_chats': (build: (_) => const AssistoChatsScreen(), mode: FakeMode.data, full: true),
    'assisto_chats_empty': (build: (_) => const AssistoChatsScreen(), mode: FakeMode.empty, full: false),
    'settings_voice': (build: (_) => const Scaffold(body: SafeArea(child: SingleChildScrollView(child: SettingsVoiceSection()))), mode: FakeMode.data, full: true),
    'home_chat_restored': (build: (_) => Scaffold(appBar: AppBar(title: const Text('Assisto')), body: Column(children: [const HomeQuickBar(compact: true, debugRoutes: HomeQuickButtons.defaults), Expanded(child: AgentThreadScreen(sessionId: '11'))])), mode: FakeMode.data, full: true),
    'quick_grid': (build: (_) => const Scaffold(body: Padding(padding: EdgeInsets.all(16), child: HomeQuickBar(debugRoutes: HomeQuickButtons.defaults, debugCircle: CircleBadgeState()))), mode: FakeMode.data, full: true),
    // home-circle: pinned My Circle tile with the unread pill + missed dot
    'quick_grid_circle': (build: (_) => const Scaffold(body: Padding(padding: EdgeInsets.all(16), child: HomeQuickBar(debugRoutes: HomeQuickButtons.defaults, debugCircle: CircleBadgeState(unread: 12, missed: true)))), mode: FakeMode.data, full: true),
    // owner default (from /admin/pricing) applied for a not-yet-customized user
    'quick_grid_owner': (build: (_) => const Scaffold(body: Padding(padding: EdgeInsets.all(16), child: HomeQuickBar(debugRoutes: ['emergency', 'money', 'reminders', 'scam', 'nearby', 'notes']))), mode: FakeMode.data, full: true),
    'quick_picker': (build: (_) => const Scaffold(body: QuickButtonsPicker(current: HomeQuickButtons.defaults)), mode: FakeMode.data, full: true),
    'drawer_bottom': (build: (_) => Scaffold(body: Row(children: [AppDrawer(onNewChat: () {}, debugCircle: const CircleBadgeState(unread: 3, missed: true))])), mode: FakeMode.data, full: true),
    'messenger': (build: (_) => const MessengerHomeScreen(), mode: FakeMode.data, full: true),
    'messenger_settings': (build: (_) => const MessengerSettingsScreen(), mode: FakeMode.data, full: true),
    'contact_info': (build: (l) => ContactInfoScreen(member: _circleMember(l)), mode: FakeMode.data, full: true),
    'messenger_menu': (build: (_) => const MessengerHomeScreen(), mode: FakeMode.data, full: true),
    'circle_chat_menu': (build: (l) => CircleChatScreen(member: _circleMember(l), identity: _identity), mode: FakeMode.data, full: true),
    'money': (build: (_) => const MoneyScreen(), mode: FakeMode.data, full: true),
    'vault': (build: (_) => const VaultScreen(previewUnlocked: true), mode: FakeMode.data, full: true),
    'family': (build: (_) => const FamilyScreen(), mode: FakeMode.data, full: true),
    // famcare (owner review 28 Oct): every Family Care tab, filled + empty
    'famcare_family': (build: (_) => const FamilyScreen(initialTab: 'family'), mode: FakeMode.data, full: true),
    'famcare_family_empty': (build: (_) => const FamilyScreen(initialTab: 'family'), mode: FakeMode.empty, full: true),
    'famcare_accounting': (build: (_) => const FamilyScreen(initialTab: 'accounting'), mode: FakeMode.data, full: false),
    'famcare_school': (build: (_) => const FamilyScreen(initialTab: 'school'), mode: FakeMode.data, full: true),
    'famcare_school_empty': (build: (_) => const FamilyScreen(initialTab: 'school'), mode: FakeMode.empty, full: false),
    'famcare_sharing': (build: (_) => const FamilyScreen(initialTab: 'sharing'), mode: FakeMode.data, full: true),
    'famcare_sharing_empty': (build: (_) => const FamilyScreen(initialTab: 'sharing'), mode: FakeMode.empty, full: false),
    'famcare_card': (build: (_) => const FamilyScreen(initialTab: 'card'), mode: FakeMode.data, full: true),
    'famcare_card_empty': (build: (_) => const FamilyScreen(initialTab: 'card'), mode: FakeMode.empty, full: false),
    'famcare_error': (build: (_) => const FamilyScreen(), mode: FakeMode.fail, full: false),
    // fcscreen (Family Care v3, 9 Nov): every state, bn/en, light/dark
    'fc3_board': (build: (_) => const FamilyV3Screen(), mode: FakeMode.data, full: true),
    'fc3_board_lower': (build: (_) => const FamilyV3Screen(debugScrollOffset: 1400), mode: FakeMode.data, full: true),
    'fc3_board_more': (build: (_) => const FamilyV3Screen(debugScrollOffset: 2600), mode: FakeMode.data, full: true),
    'fc3_board_ok': (build: (_) => const FamilyV3Screen(), mode: FakeMode.data, full: true),
    'fc3_board_sos': (build: (_) => const FamilyV3Screen(), mode: FakeMode.data, full: true),
    'fc3_board_abroad': (build: (_) => const FamilyV3Screen(debugScrollOffset: 2600), mode: FakeMode.data, full: false),
    'fc3_board_empty': (build: (_) => const FamilyV3Screen(), mode: FakeMode.empty, full: true),
    'fc3_board_error': (build: (_) => const FamilyV3Screen(), mode: FakeMode.fail, full: true),
    'fc3_member': (build: (l) => FcMemberPage(familyId: 10, userId: 2, seed: fcFakeMembers(bn: l == 'bn')[2]), mode: FakeMode.data, full: true),
    'fc3_member_stale': (build: (l) => FcMemberPage(familyId: 10, userId: 4, seed: fcFakeMembers(bn: l == 'bn')[0]), mode: FakeMode.data, full: true),
    'fc3_fix': (build: (l) => Scaffold(body: SafeArea(child: FcFixGuide(name: l == 'bn' ? '\u0986\u09ac\u09cd\u09ac\u09c1' : 'Abbu', reason: 'battery_off', brain: const {'battery': 4, 'brand': 'Realme'}))), mode: FakeMode.data, full: true),
    'fc3_fix_bg': (build: (l) => Scaffold(body: SafeArea(child: FcFixGuide(name: l == 'bn' ? '\u09b8\u09be\u0995\u09bf\u09ac' : 'Sakib', reason: 'background_killed', brain: const {'brand': 'Xiaomi'}))), mode: FakeMode.data, full: true),
    'fc3_add': (build: (_) => const Scaffold(body: SafeArea(child: FcAddMemberSheet(familyId: 10, inFamily: {}))), mode: FakeMode.data, full: true),
    // fcrest: Probashi both clocks (top of the board), member page settings
    // (Where I live / name / remove), area + 15 % battery last place
    'fcr_board_top_abroad': (build: (_) => const FamilyV3Screen(), mode: FakeMode.data, full: true), // fcrest
    // gap-familycare: paused line, "could not refresh" banner, undo/delete tasks
    'fcg_board_paused': (build: (_) => const FcScene(scene: 'paused', child: FamilyV3Screen()), mode: FakeMode.data, full: true), // gap-familycare
    'fcg_board_stale': (build: (_) => FamilyV3Screen(debugStaleAt: DateTime(2026, 11, 17, 9, 40)), mode: FakeMode.data, full: true), // gap-familycare
    'fcg_ledger_goals': (build: (l) => FcSectionPage(section: FcSection.ledger, title: l == 'bn' ? '\u09aa\u09b0\u09bf\u09ac\u09be\u09b0\u09c7\u09b0 \u09b9\u09bf\u09b8\u09be\u09ac' : 'Family ledger', familyId: 10, familyMembers: const [{'id': 'u5', 'name': 'Sakib'}], debugLedgerTab: 1), mode: FakeMode.data, full: true), // gap-familycare
    'fcg_ledger_shared': (build: (l) => FcSectionPage(section: FcSection.ledger, title: l == 'bn' ? '\u09aa\u09b0\u09bf\u09ac\u09be\u09b0\u09c7\u09b0 \u09b9\u09bf\u09b8\u09be\u09ac' : 'Family ledger', familyId: 10, familyMembers: const [{'id': 'u5', 'name': 'Sakib'}]), mode: FakeMode.data, full: true), // gap-familycare
    // mock19: the shared ledger's history (19_family_ledger_history) + its empty state;
    // fcg_ledger_shared above shows the "Added by" card line (19_family_ledger_card_added_by)
    'fcg_ledger_history': (build: (l) => const FamLedgerHistoryPage(familyId: 10), mode: FakeMode.data, full: true), // mock19
    'fcg_ledger_history_empty': (build: (l) => const FamLedgerHistoryPage(familyId: 10), mode: FakeMode.empty, full: false), // mock19
    'fcg_board_tasks': (build: (_) => const FcScene(scene: 'tasks', child: FamilyV3Screen(debugScrollOffset: 1400)), mode: FakeMode.data, full: true), // gap-familycare
    'fcr_member_me': (build: (l) => FcMemberPage(familyId: 10, userId: 1, seed: fcFakeMembers(bn: l == 'bn').last, myRole: 'admin'), mode: FakeMode.data, full: true), // fcrest
    'fcr_member_admin': (build: (l) => FcMemberPage(familyId: 10, userId: 5, seed: fcFakeMembers(bn: l == 'bn')[1], myRole: 'admin'), mode: FakeMode.data, full: true), // fcrest
    // kidswatch (owner idea 2): parent hub, empty, error; the child's screen
    // train: tracker list / empty / error, live, estimate, chat, join, alarm setup
    'train_list': (build: (_) => const TrainTrackerScreen(), mode: FakeMode.data, full: true),
    'train_list_empty': (build: (_) => const TrainTrackerScreen(), mode: FakeMode.empty, full: false),
    'train_list_error': (build: (_) => const TrainTrackerScreen(), mode: FakeMode.fail, full: false),
    'train_live': (build: (_) => const TrainLiveScreen(no: '701', date: '2026-11-03'), mode: FakeMode.data, full: true),
    'train_estimate': (build: (_) => const TrainLiveScreen(no: '701', date: '2026-11-03'), mode: FakeMode.empty, full: true),
    'train_chat': (build: (_) => const TrainChatScreen(no: '701', date: '2026-11-03', title: 'সুবর্ণ এক্সপ্রেস'), mode: FakeMode.data, full: true),
    'train_chat_join': (build: (_) => const TrainChatScreen(no: '701', date: '2026-11-03', title: 'সুবর্ণ এক্সপ্রেস'), mode: FakeMode.empty, full: false),
    'dest_alarm': (build: (_) => const DestAlarmScreen(), mode: FakeMode.data, full: true),
    // sjtrain (Safe Journey V2): train screen with a saved seat (seat card
    // filled), chat closed before departure, alarm "by minutes"
    'sjt_train_seat': (build: (_) { SharedPreferences.setMockInitialValues({'sjt_seat_701': '{"coach":"ঝ","seat":"32"}'}); return const TrainLiveScreen(no: '701', date: '2026-11-03'); }, mode: FakeMode.data, full: true),
    'sjt_alarm_minutes': (build: (_) { SharedPreferences.setMockInitialValues({'dest_alarm_by_min_v1': '{"by":true,"min":10}'}); return const DestAlarmScreen(); }, mode: FakeMode.data, full: true),
    // train-app (Train Tracker V2): owner approval set — timeline live /
    // timetable estimate / offline tower, rider toggle + sharing, check-in,
    // "Are you on this train?", paste a 16318 reply, Share -> Assisto,
    // alarm "help other passengers?"
    'tr2_page_live': (build: (_) => _tr2(const TrainLiveScreen(no: '701', date: '2026-11-03')), mode: FakeMode.data, full: true),
    'tr2_page_timetable': (build: (_) => _tr2(const TrainLiveScreen(no: '701', date: '2026-11-03')), mode: FakeMode.empty, full: true),
    // the timeline itself (it sits below the fold on the page shots)
    'tr2_timeline_live': (build: (_) => _tr2(const _Tr2Timeline(live: true)), mode: FakeMode.data, full: true),
    'tr2_timeline_timetable': (build: (_) => _tr2(const _Tr2Timeline(live: false)), mode: FakeMode.data, full: true),
    'tr2_offline_tower': (build: (_) => _tr2(const TrainLiveScreen(no: '701', date: '2026-11-03'), offline: true), mode: FakeMode.fail, full: true),
    'tr2_rider_consent': (build: (_) => _tr2(const TrainLiveScreen(no: '701', date: '2026-11-03'), sheet: (c) => showTrainShareConsent(c)), mode: FakeMode.data, full: true),
    'tr2_rider_sharing': (build: (_) => _tr2(const TrainLiveScreen(no: '701', date: '2026-11-03'), sharing: true), mode: FakeMode.data, full: true),
    'tr2_ask_onboard': (build: (_) => _tr2(const TrainLiveScreen(no: '701', date: '2026-11-03'), sheet: (c) => showTrainOnboardAsk(c, 'সুবর্ণ এক্সপ্রেস')), mode: FakeMode.data, full: true),
    'tr2_checkin': (build: (l) => _tr2(const TrainLiveScreen(no: '701', date: '2026-11-03'), sheet: (c) => showTrainStationSheet(c, l == 'bn' ? 'কসবা' : 'Kasba', alarm: true)), mode: FakeMode.data, full: true),
    'tr2_alarm_ask': (build: (_) => _tr2(const DestAlarmScreen(), sheet: (c) => showTrainAlarmShareAsk(c)), mode: FakeMode.data, full: true),
    'tr2_paste_16318': (build: (l) => _tr2(TrainPasteScreen(no: '701', date: '2026-11-03', stations: _tr2Stations,
        initialText: l == 'bn' ? 'ট্রেন ৭০১ সুবর্ণ এক্সপ্রেস কুমিল্লা ছেড়েছে ১০:২৫, ১৮ মিনিট দেরি' : 'TR 701 SUBARNA EXPRESS departed from CUMILLA at 10:25 AM. Late: 0:18')), mode: FakeMode.data, full: true),
    'tr2_share_in': (build: (l) => _tr2(TrainPasteScreen(initialText: l == 'bn' ? 'সুবর্ণ (৭০১) এইমাত্র ভৈরব বাজার পৌঁছাল, প্রায় ১৫ মিনিট দেরি' : 'Subarna (701) just reached Bhairab Bazar, about 15 min late'), offline: true), mode: FakeMode.data, full: true),
    'tr2_list_offline': (build: (_) => const TrainTrackerScreen(), mode: FakeMode.data, full: true),
    // mock-01-21 (owner mockups 01 + 21, row 41): rider points, the shared
    // trip plan, the "as of / from where" line (live GPS / a 12-min-old
    // 16318 reply / predicted), the bold time AT a searched station
    'mtp_points': (build: (_) => const TrainPointsScreen(), mode: FakeMode.data, full: true),
    'mtp_points_empty': (build: (_) => const TrainPointsScreen(), mode: FakeMode.empty, full: true),
    'mts_trip': (build: (_) => const SharedTripScreen(tripId: 5), mode: FakeMode.data, full: true),
    'mao_live': (build: (_) => _tr2(const TrainLiveScreen(no: '701', date: '2026-11-03')), mode: FakeMode.data, full: true),
    'mao_text': (build: (_) => _AsOfCase('text', child: _tr2(const TrainLiveScreen(no: '701', date: '2026-11-03'))), mode: FakeMode.data, full: true),
    'mao_predicted': (build: (_) => _AsOfCase('predicted', child: _tr2(const TrainLiveScreen(no: '701', date: '2026-11-03'))), mode: FakeMode.data, full: true),
    'mst_station_time': (build: (l) => TrainTrackerScreen(initialQuery: l == 'bn' ? 'বগুড়া' : 'Bogura'), mode: FakeMode.data, full: true),
    // sjlive (owner 3 Nov): Safe Journey three cards (Live Location default),
    // card 1's four buttons, Who is where now, real life; the four screens
    'sjl_hub': (build: (_) => const _SjFlags(child: SafeJourneyHubScreen(oem: _ShotOem())), mode: FakeMode.data, full: true),
    'sjl_hub_empty': (build: (_) => const SafeJourneyHubScreen(oem: _ShotOem()), mode: FakeMode.empty, full: true),
    'sjl_share': (build: (_) => const SjShareScreen(oem: _ShotOem()), mode: FakeMode.data, full: true),
    'sjl_school': (build: (_) => const SjChildSchoolScreen(), mode: FakeMode.data, full: true),
    'sjl_school_empty': (build: (_) => const SjChildSchoolScreen(), mode: FakeMode.empty, full: true),
    // sjkids: Children Corner — the guardian question card, places list, add form
    'sjkids_section': (build: (l) => Scaffold(appBar: AppBar(title: Text(l == 'bn' ? 'স্কুলে সন্তান' : 'Child School')), body: ListView(padding: const EdgeInsets.all(16), children: [Card(child: Padding(padding: const EdgeInsets.all(16), child: KidsCornerSection(plan: kcFakePlan(l), onChanged: () async {})))])), mode: FakeMode.data, full: true),
    'sjkids_places': (build: (l) => KidsPlacesScreen(plan: kcFakePlan(l)), mode: FakeMode.data, full: true),
    'sjkids_places_empty': (build: (l) => KidsPlacesScreen(plan: kcFakePlan(l, empty: true)), mode: FakeMode.data, full: true),
    'sjkids_form': (build: (l) => Scaffold(body: SafeArea(child: KidsPlaceForm(place: kcFakePlaces(l)[1]))), mode: FakeMode.data, full: true),
    'sjl_request': (build: (l) => GuardianRequestScreen(locationOnly: true, people: [
          {'member_id': 3, 'name': l == 'bn' ? 'আম্মু' : 'Ammu'},
          {'member_id': 4, 'name': l == 'bn' ? 'রিনা' : 'Rina'},
        ]), mode: FakeMode.data, full: true),
    // sjalarm: "Alarm here" from the train's stop list (station filled) + owner-only recorder
    'dest_alarm_station': (
      build: (_) => DestAlarmScreen(
          suggested: [for (final x in trainLive701()['stops'] as List) Map<String, dynamic>.from(x as Map)],
          initialStationId: 'n3'),
      mode: FakeMode.data,
      full: true
    ),
    'trip_recorder': (build: (_) => const TripRecorderScreen(), mode: FakeMode.empty, full: true),
    'kids_watch': (build: (_) => const KidsWatchScreen(), mode: FakeMode.data, full: true),
    'kids_watch_empty': (build: (_) => const KidsWatchScreen(), mode: FakeMode.empty, full: true),
    'kids_watch_error': (build: (_) => const KidsWatchScreen(), mode: FakeMode.fail, full: false),
    // gap-kidswatch: a watch SOS in the last hour (red banner: call the watch
    // + see where; the second watch says its SOS calls nobody) + Watch settings
    'kids_watch_sos': (build: (_) => const _KwSosShot(), mode: FakeMode.data, full: true),
    'kids_watch_settings': (
      build: (l) => Scaffold(
          body: SafeArea(
              child: KwWatchSettingsSheet(watch: (((fakeKidsWatchGet('/kids-watch/watches',
                      bn: l == 'bn', empty: false)!['watches']) as List)[1] as Map)
                  .cast<String, dynamic>()))),
      mode: FakeMode.data,
      full: true
    ),
    // chipbuy: add a tracker chip (bag / shoe) + "where to buy" link
    'chip_pair': (build: (_) => const Scaffold(body: ChipPairSheet()), mode: FakeMode.data, full: true),
    // itag-proof: Bluetooth iTag — empty, paired + watching, Bluetooth off
    // while watching, location off (Android 8–11), both alerts, both reasons
    'itag_empty': (build: (l) => _itagShot(l, tags: false), mode: FakeMode.data, full: true),
    'itag_paired': (build: (l) => _itagShot(l), mode: FakeMode.data, full: true),
    'itag_bt_off': (
      build: (l) => _itagShot(l, radio: const ItagRadioState(ItagRadio.off, 33), radioOff: true),
      mode: FakeMode.data,
      full: true
    ),
    'itag_location_off': (
      build: (l) => _itagShot(l, radio: const ItagRadioState(ItagRadio.locationOff, 29)),
      mode: FakeMode.data,
      full: true
    ),
    'itag_alert_left': (
      build: (l) => ItagAlertScreen(
          controller: _itagCtl(l)..leftBehind = _itagAddr,
          kind: ItagAlertKind.leftBehind,
          tagName: l == 'bn' ? 'চাবি' : 'Keys'),
      mode: FakeMode.data,
      full: true
    ),
    'itag_alert_find': (
      build: (l) => ItagAlertScreen(
          controller: _itagCtl(l)..phoneRinging = true,
          kind: ItagAlertKind.findPhone,
          tagName: l == 'bn' ? 'চাবি' : 'Keys'),
      mode: FakeMode.data,
      full: true
    ),
    'itag_reason': (build: (_) => const ItagReasonScreen(nearbyDevices: true), mode: FakeMode.data, full: true),
    'itag_reason_legacy': (
      build: (_) => const ItagReasonScreen(nearbyDevices: false),
      mode: FakeMode.data,
      full: false
    ),
    // chipbuy2: chip card — find now (acked), left-behind spot + safe place,
    // minutes choice, own-shop buy link on the pair sheet (chip_pair)
    'chip_card': (
      build: (_) => Builder(builder: (c) {
            final bn = Localizations.localeOf(c).languageCode == 'bn';
            final chip = ((fakeKidsWatchGet('/kids-watch/chips', bn: bn, empty: false)!['chips']
                    as List)
                .first as Map)
                .cast<String, dynamic>();
            return Scaffold(
                body: ListView(padding: const EdgeInsets.all(16), children: [
              ChipCard(chip: chip, onChanged: () async {}),
            ]));
          }),
      mode: FakeMode.data,
      full: true
    ),
    // missing (owner 2 Nov): Missing person alert — hub, empty, error, a nearby
    // alert (recipient), my alert (family), post form, opt-in, tip thread,
    // the reusable success-share screen
    'missing_hub': (build: (_) => const MissingHubScreen(), mode: FakeMode.data, full: true),
    'missing_hub_empty': (build: (_) => const MissingHubScreen(), mode: FakeMode.empty, full: true),
    'missing_hub_error': (build: (_) => const MissingHubScreen(), mode: FakeMode.fail, full: false),
    'missing_detail_near': (build: (_) => const MissingDetailScreen(alertId: 11), mode: FakeMode.data, full: true),
    'missing_detail_mine': (build: (_) => const MissingDetailScreen(alertId: 21), mode: FakeMode.data, full: true),
    'missing_post': (build: (_) => const MissingPostScreen(), mode: FakeMode.data, full: true),
    'missing_optin': (build: (_) => const MissingOptinScreen(), mode: FakeMode.data, full: true),
    'missing_thread': (build: (_) => const MissingThreadScreen(threadId: 7), mode: FakeMode.data, full: true),
    // blood (owner 2 Nov): Blood donor panel — find (donors near me), empty,
    // error, requests, me (listed donor), my request (responders), a request
    // near me (donor view), request form, become-a-donor (consent), thread,
    // banks (source pending), verify
    'blood_hub': (build: (_) => const BloodHubScreen(), mode: FakeMode.data, full: true),
    'books_pl': (build: (_) => const BooksScreen(businessId: 1), mode: FakeMode.data, full: true), // ledger
    'books_empty': (build: (_) => const BooksScreen(businessId: 1), mode: FakeMode.empty, full: true), // ledger
    'books_error': (build: (_) => const BooksScreen(businessId: 1), mode: FakeMode.fail, full: false), // ledger
    // acctui: accounting UI (flag accounting_v2)
    'acct_home': (build: (_) => const AcctHomeScreen(businessId: 1), mode: FakeMode.data, full: true),
    'acct_home_empty': (build: (_) => const AcctHomeScreen(businessId: 1), mode: FakeMode.empty, full: true),
    'acct_home_error': (build: (_) => const AcctHomeScreen(businessId: 1), mode: FakeMode.fail, full: false),
    'acct_entry_sale': (build: (_) => const AcctEntryScreen(businessId: 1, kind: 'sale'), mode: FakeMode.data, full: true),
    'acct_entry_expense': (build: (_) => const AcctEntryScreen(businessId: 1, kind: 'expense'), mode: FakeMode.data, full: true),
    'acct_entry_money_in': (build: (_) => const AcctEntryScreen(businessId: 1, kind: 'money_in'), mode: FakeMode.data, full: true),
    'acct_opening': (build: (_) => const AcctOpeningScreen(businessId: 1), mode: FakeMode.empty, full: false),
    'acct_reports_pl': (build: (_) => const AcctReportsScreen(businessId: 1), mode: FakeMode.data, full: true),
    'acct_reports_cf': (build: (_) => const AcctReportsScreen(businessId: 1, initialReport: 'cf'), mode: FakeMode.data, full: true),
    'acct_reports_vat': (build: (_) => const AcctReportsScreen(businessId: 1, initialReport: 'vat'), mode: FakeMode.data, full: true),
    'acct_reports_empty': (build: (_) => const AcctReportsScreen(businessId: 1), mode: FakeMode.empty, full: true),
    'acct_close': (build: (_) => const AcctCloseScreen(businessId: 1), mode: FakeMode.data, full: false),
    // ledger2: cashbox reclass, per-product VAT, year close, cost-0 warning, purchase bill fields
    'acct_cashbox': (build: (_) => const AcctCashboxScreen(businessId: 1), mode: FakeMode.data, full: true),
    'acct_cashbox_empty': (build: (_) => const AcctCashboxScreen(businessId: 1), mode: FakeMode.empty, full: false),
    'acct_vat_rates': (build: (_) => const AcctVatRatesScreen(businessId: 1), mode: FakeMode.data, full: true),
    'acct_vat_rates_empty': (build: (_) => const AcctVatRatesScreen(businessId: 1), mode: FakeMode.empty, full: false),
    'acct_close_year': (build: (_) => const AcctCloseScreen(businessId: 1), mode: FakeMode.data, full: true),
    'acct_entry_purchase': (build: (_) => const AcctEntryScreen(businessId: 1, kind: 'purchase'), mode: FakeMode.data, full: true),
    'sheet_acct_cost_gaps': (build: (_) => const Scaffold(body: SafeArea(child: AcctCostGapsSheet(businessId: 1, gaps: {'sales': 3, 'lines': 4, 'revenue': 64000, 'products': [{'product_id': 2, 'name': 'Soybean oil 1L', 'lines': 3, 'qty': 3, 'revenue': 54000, 'current_cost': 15000}, {'product_id': 3, 'name': 'Biscuits', 'lines': 1, 'qty': 1, 'revenue': 10000, 'current_cost': 0}]}))), mode: FakeMode.data, full: true),
    'acct_audit': (build: (_) => const AcctAuditScreen(businessId: 1), mode: FakeMode.data, full: true),
    'blood_hub_empty': (build: (_) => const BloodHubScreen(), mode: FakeMode.empty, full: true),
    // ownerfix: My saved donors (the old registry's donors, inside the panel)
    'blood_saved': (build: (_) => const BloodSavedScreen(), mode: FakeMode.data, full: true),
    'blood_saved_empty': (build: (_) => const BloodSavedScreen(), mode: FakeMode.empty, full: true),
    'blood_hub_error': (build: (_) => const BloodHubScreen(), mode: FakeMode.fail, full: false),
    'blood_requests': (build: (_) => const BloodHubScreen(initialTab: 1), mode: FakeMode.data, full: true),
    'blood_me': (build: (_) => const BloodHubScreen(initialTab: 2), mode: FakeMode.data, full: true),
    'blood_me_empty': (build: (_) => const BloodHubScreen(initialTab: 2), mode: FakeMode.empty, full: true),
    'blood_request_mine': (build: (_) => const BloodRequestDetailScreen(requestId: 31), mode: FakeMode.data, full: true),
    'blood_request_near': (build: (_) => const BloodRequestDetailScreen(requestId: 41), mode: FakeMode.data, full: true),
    'blood_request_form': (build: (l) => BloodRequestFormScreen(config: fakeBloodGet('/blood-panel/config', bn: l == 'bn', empty: false)!), mode: FakeMode.data, full: true),
    'blood_setup': (build: (l) => BloodDonorSetupScreen(initial: const {'district': 'dhaka'}, config: fakeBloodGet('/blood-panel/config', bn: l == 'bn', empty: false)!), mode: FakeMode.data, full: true),
    'blood_thread': (build: (_) => const BloodThreadScreen(threadId: 7), mode: FakeMode.data, full: true),
    'blood_banks': (build: (_) => const BloodBanksScreen(), mode: FakeMode.data, full: true),
    'blood_verify': (build: (_) => const BloodVerifyScreen(), mode: FakeMode.data, full: true),
    // kidaudio (owner 2 Nov): Child emergency audio — parent + child cards + log, empty, error.
    'kid_audio': (build: (_) => const KidAudioScreen(), mode: FakeMode.data, full: true),
    'kid_audio_empty': (build: (_) => const KidAudioScreen(), mode: FakeMode.empty, full: true),
    'kid_audio_error': (build: (_) => const KidAudioScreen(), mode: FakeMode.fail, full: false),
    // learncert (owner 3 Nov part C): Assisto learning certificate — list, empty,
    // load failure, language card, Quran card, revoked card, claim sheet.
    'learn_cert_list': (build: (_) => const LearnCertScreen(), mode: FakeMode.data, full: true),
    'learn_cert_empty': (build: (_) => const LearnCertScreen(), mode: FakeMode.empty, full: true),
    'learn_cert_fail': (build: (_) => const LearnCertScreen(), mode: FakeMode.fail, full: false),
    'learn_cert_card': (build: (_) => LearnCertDetailScreen(cert: fakeLangCert()), mode: FakeMode.data, full: true),
    'learn_cert_quran': (build: (_) => LearnCertDetailScreen(cert: fakeQuranCert()), mode: FakeMode.data, full: true),
    'learn_cert_revoked': (build: (_) => LearnCertDetailScreen(cert: fakeLangCert(valid: false)), mode: FakeMode.data, full: true),
    'learn_cert_claim': (build: (_) => const Scaffold(body: LearnCertClaimSheet(token: 'tok', defaultName: 'Rahim Uddin')), mode: FakeMode.data, full: true),
    'success_share': (build: (l) => SuccessShareScreen(
        title: l == 'bn' ? 'ধন্যবাদ জানান' : 'Say thank you',
        cardHeadline: l == 'bn' ? 'পাওয়া গেছে — সবাইকে ধন্যবাদ' : 'Found — thank you all',
        initialText: l == 'bn'
            ? 'আলহামদুলিল্লাহ, আমাদের সন্তানকে মিরপুর ১০-এর কাছে নিরাপদে পাওয়া গেছে। যাঁরা খুঁজেছেন আর তথ্য দিয়েছেন, সবাইকে অনেক ধন্যবাদ।'
            : 'Alhamdulillah, our child has been found safe near Mirpur 10. Thank you to everyone who looked and shared information.'),
        mode: FakeMode.data, full: true),
    'school_mode_child': (build: (_) => const SchoolModeChildScreen(), mode: FakeMode.data, full: true),
    'school_mode_child_empty': (build: (_) => const SchoolModeChildScreen(), mode: FakeMode.empty, full: false),
    // remnotes (owner Reminders & Notes review 28 Oct): before = 'reminders' /
    // 'notes_tasks' on main; after = these + the same two names here.
    'remnotes_reminders': (build: (_) => const RemindersScreen(), mode: FakeMode.data, full: true),
    'remnotes_reminders_empty': (build: (_) => const RemindersScreen(), mode: FakeMode.empty, full: true),
    'remnotes_notes': (build: (_) => const NotesTodosScreen(), mode: FakeMode.data, full: true),
    'remnotes_notes_empty': (build: (_) => const NotesTodosScreen(), mode: FakeMode.empty, full: true),
    'remnotes_todos': (build: (_) => const NotesTodosScreen(initialIndex: 1), mode: FakeMode.data, full: true),
    'remnotes_todos_empty': (build: (_) => const NotesTodosScreen(initialIndex: 1), mode: FakeMode.empty, full: true),
    'medicine_history': (build: (_) => const MedicineHistoryScreen(member: 'self'), mode: FakeMode.data, full: true),
    'emergency': (build: (_) => const EmergencyScreen(), mode: FakeMode.data, full: true),
    // emhub: the Emergency hub (SOS first, 999, then the rest by urgency)
    'emergency_hub': (build: (_) => const EmergencyHubScreen(), mode: FakeMode.data, full: true),
    // svcclean (owner 10 Nov): All Services after the cleanup + the merged tiles
    'svc_all_services': (build: (_) => const AllServicesScreen(), mode: FakeMode.data, full: true),
    'svc_lost_phone': (build: (_) => const LostPhoneTileScreen(), mode: FakeMode.data, full: true),
    // design-1214: the same tile with Always-on protection OFF (one button)
    'svc_lost_phone_off': (build: (_) => const _AtEngineOff(child: LostPhoneTileScreen()), mode: FakeMode.data, full: true),
    'svc_phone_safety': (build: (_) => const PhoneSafetyTileScreen(), mode: FakeMode.data, full: true),
    'reminders': (build: (_) => const RemindersScreen(), mode: FakeMode.data, full: true),
    // remmeter: delivery check + recharge paths (sheets shown as pages)
    'rem_check': (build: (_) {
      ExactAlarmHooks.canExact = () async => false;
      ExactAlarmHooks.notifEnabled = () async => true;
      ExactAlarmHooks.oem = const _ShotOem();
      return const Scaffold(body: ReminderDeliverySheet());
    }, mode: FakeMode.data, full: true),
    'meter_pay': (build: (_) => const Scaffold(body: PayPathSheet(meter: {'name': 'Home', 'kind': 'electricity', 'utility': 'desco', 'meter_no': '04123456789'})), mode: FakeMode.data, full: true),
    'notes_tasks': (build: (_) => const NotesTodosScreen(), mode: FakeMode.data, full: true),
    'memory': (build: (_) => const MemoryScreen(), mode: FakeMode.data, full: true),
    'subscriptions': (build: (_) => const SubscriptionsScreen(), mode: FakeMode.data, full: true),
    'connected_apps': (build: (_) => SourcesScreen(), mode: FakeMode.data, full: true),
    'in_progress': (build: (_) => const InProgressScreen(), mode: FakeMode.data, full: true),
    'settings': (build: (_) => const SettingsScreen(), mode: FakeMode.data, full: true),
    // dl1: sign-in grace screen (both steps) + the delete flow's honest guidance
    'dl1_grace': (build: (_) => const DeletionGraceScreen(), mode: FakeMode.data, full: true),
    'dl1_grace_fresh': (build: (_) => const DeletionGraceScreen(startOnFreshStep: true), mode: FakeMode.data, full: true),
    'dl1_delete_preview_bottom': (build: (_) => const DeleteAccountScreen(), mode: FakeMode.data, full: true),
    'dl1_delete_pending': (build: (_) => const DeleteAccountScreen(), mode: FakeMode.data, full: true),
    'plans': (build: (_) => const PlansScreen(), mode: FakeMode.data, full: true),
    // pay1 + NO SHOWPIECES: buy buttons only with a LIVE payment channel
    'plans_nopay_bottom': (build: (_) => const PlansScreen(), mode: FakeMode.data, full: true),
    'plans_paylive_bottom': (build: (_) => const PlansScreen(), mode: FakeMode.data, full: true),
    'credits_nopay': (build: (_) => const CreditsScreen(), mode: FakeMode.data, full: true),
    'credits_paylive': (build: (_) => const CreditsScreen(), mode: FakeMode.data, full: true),
    // billapp: out-of-credits reason banner + the refund request list
    'credits_reason': (build: (_) => const CreditsScreen(reason: CreditsOpenReason(need: 3)), mode: FakeMode.data, full: true),
    'billapp_refunds': (build: (_) => const RefundScreen(), mode: FakeMode.data, full: true),
    // a6 push: Settings → Notifications & calls + the ringing screen.
    'push_settings': (build: (_) => const PushSettingsScreen(probe: false), mode: FakeMode.data, full: true),
    'incoming_call': (build: (_) => IncomingCallScreen(payload: PushPayload({'kind': 'call', 'call_id': '7', 'chat_id': '3', 'caller_name': 'Ayesha Rahman', 'video': 'true', 'title': 'Ayesha Rahman'})), mode: FakeMode.data, full: true),
    'finance': (build: (_) => const FinanceScreen(), mode: FakeMode.data, full: true),
    'watch_feed': (build: (_) => const WatchFeedScreen(), mode: FakeMode.data, full: true),
    // ai-reply-core: My Circle chat ⋮ → AI reply (person: 4 modes, Busy on;
    // group: Off / Suggest only) + the Suggest chips above the composer
    'ai_reply_sheet': (build: (l) => Scaffold(body: SafeArea(child: AiReplySheet(api: AiReplyApi(FakeApi()), chatId: 7, group: false, name: l == 'bn' ? 'বিলাল' : 'Bilal', initial: AiReplyState.fromJson(const {'enabled': true, 'mode': 'busy', 'allowed_modes': ['off', 'suggest', 'busy', 'auto'], 'busy_until': '2026-11-17T15:30:00', 'label_on': true, 'credits_per_reply': 1, 'free_left': 12, 'unlock': 'ad'})))), mode: FakeMode.data, full: true),
    'ai_reply_group': (build: (l) => Scaffold(body: SafeArea(child: AiReplySheet(api: AiReplyApi(FakeApi()), chatId: 9, group: true, name: l == 'bn' ? 'পরিবার' : 'Family', initial: AiReplyState.fromJson(const {'enabled': true, 'mode': 'suggest', 'allowed_modes': ['off', 'suggest'], 'is_group': true, 'credits_per_reply': 1, 'free_left': 12, 'unlock': 'premium'})))), mode: FakeMode.data, full: true),
    'ai_reply_chips': (build: (l) => Scaffold(body: Align(alignment: Alignment.bottomCenter, child: Builder(builder: (ctx) => AiSuggestionStrip(suggestions: l == 'bn' ? const ['ভালো আছি, তুমি?', 'হ্যাঁ বলো', 'একটু পরে কথা বলি'] : const ['Good, and you?', 'Yes, tell me', 'Talk in a bit'], onTap: (s) => ScaffoldMessenger.of(ctx).showSnackBar(SnackBar(content: Text(s))), onClose: () => ScaffoldMessenger.of(ctx).showSnackBar(const SnackBar(content: Text('-'))))))), mode: FakeMode.data, full: true),
    // adminsafe: Account status + appeal (blocked sign-in body / signed in)
    'acct_standing_suspended': (build: (l) => AccountStandingScreen(blockedBody: fakeBlockedBody(bn: l == 'bn')), mode: FakeMode.data, full: true),
    'acct_standing_banned': (build: (l) => AccountStandingScreen(blockedBody: fakeBlockedBody(bn: l == 'bn', banned: true)), mode: FakeMode.data, full: true),
    'acct_standing_restricted': (build: (_) => const AccountStandingScreen(), mode: FakeMode.data, full: true),
    'acct_standing_good': (build: (_) => const AccountStandingScreen(), mode: FakeMode.empty, full: true),
    'jobs': (build: (_) => const JobsScreen(), mode: FakeMode.data, full: true),
    'nominee': (build: (_) => const NomineeScreen(), mode: FakeMode.data, full: true),
    'scam': (build: (_) => const ScamScreen(), mode: FakeMode.data, full: true),
    'safety': (build: (_) => const SafetyScreen(), mode: FakeMode.data, full: true),
    'crm_contacts': (build: (_) => const CrmContactsScreen(), mode: FakeMode.data, full: true),
    'crm_today': (build: (_) => Scaffold(appBar: AppBar(title: const Text('CRM')), body: const CrmTodayScreen(org: 1)), mode: FakeMode.data, full: true),
    'crm_leads': (build: (_) => Scaffold(appBar: AppBar(title: const Text('CRM')), body: const CrmLeadsScreen(org: 1)), mode: FakeMode.data, full: true),
    'crm_pipeline': (build: (_) => Scaffold(appBar: AppBar(title: const Text('CRM')), body: const CrmPipelineScreen(org: 1)), mode: FakeMode.data, full: true),
    'crm_dashboard': (build: (_) => Scaffold(appBar: AppBar(title: const Text('CRM')), body: const CrmDashboardScreen(org: 1)), mode: FakeMode.data, full: true),
    'crm_team': (build: (_) => Scaffold(appBar: AppBar(title: const Text('CRM')), body: const CrmTeamScreen(org: 1)), mode: FakeMode.data, full: true),
    'business': (build: (_) => const BusinessScreen(), mode: FakeMode.data, full: true),
    'inbox': (build: (_) => const InboxScreen(), mode: FakeMode.data, full: true),
    'guide': (build: (_) => const GuideScreen(), mode: FakeMode.data, full: true),
    // p3guides (flag official_corners for the corner tabs): official fee
    // table + ticked documents, Probashi Help, study timer, official dates.
    // viewonce: the 3-minute trim screen + the view-once photo viewer
    'vo1_trim': (build: (_) => const VideoTrimScreen(durationMs: 312000), mode: FakeMode.data, full: true),
    'vo1_viewer': (build: (_) => ViewOnceViewer(bytes: base64Decode(_vo1Png), secure: const ChannelSecureScreen()), mode: FakeMode.data, full: true),
    'p3g_guide_card': (build: (_) => const _P3gGuideCardShot(), mode: FakeMode.data, full: true),
    'p3g_probashi_help': (build: (_) => const _P3gTabShot(which: 'help'), mode: FakeMode.data, full: true),
    'p3g_probashi_help_offline': (build: (_) => const _P3gTabShot(which: 'help'), mode: FakeMode.fail, full: true),
    'p3g_timer': (build: (_) => const _P3gTabShot(which: 'timer'), mode: FakeMode.data, full: true),
    'p3g_student_official': (build: (_) => const _P3gTabShot(which: 'official'), mode: FakeMode.data, full: true),
    'agent_studio': (build: (_) => const AgentStudioScreen(), mode: FakeMode.data, full: true),
    'battery_guidance': (build: (_) => const BatteryGuidanceScreen(), mode: FakeMode.data, full: true),
    'onboarding': (build: (_) => OnboardingScreen(onDone: () {}), mode: FakeMode.data, full: true),
    // acctmode: accounts mode step + Settings sheet
    'acct_mode_onb': (build: (_) { var sel = AccountMode.business; return Scaffold(body: SafeArea(child: StatefulBuilder(builder: (c, set) => OnbAccountModeStep(selected: sel, onPick: (m) => set(() => sel = m))))); }, mode: FakeMode.data, full: true),
    'acct_mode_sheet': (build: (_) => Scaffold(body: SafeArea(child: Builder(builder: (c) => AccountModeSheet(api: c.read<AppState>().api)))), mode: FakeMode.data, full: true),
    'support': (build: (_) => const SupportScreen(), mode: FakeMode.data, full: true),
    // module 5 (P13+)
    'health_tips': (build: (_) => const HealthTipsScreen(), mode: FakeMode.data, full: true),
    'medicine_db': (build: (_) => const MedicineDbScreen(), mode: FakeMode.data, full: true),
    'birthdays': (build: (_) => const BirthdaysScreen(), mode: FakeMode.data, full: true),
    'meetings': (build: (_) => const MeetingsScreen(), mode: FakeMode.data, full: true),
    'dictionary': (build: (_) => const DictionaryScreen(), mode: FakeMode.data, full: true),
    'ride_food': (build: (_) => const RideFoodScreen(), mode: FakeMode.data, full: true),
    'ramadan': (build: (_) => const RamadanScreen(), mode: FakeMode.data, full: true),
    // p3faith: district saved -> IFB times, district chip, month + approx card, daily tracker
    'ramadan_district': (build: (_) { SharedPreferences.setMockInitialValues({'ramadan_district_v1': 'dhaka', 'faith_log_v1': '{}'}); return const RamadanScreen(); }, mode: FakeMode.data, full: true),
    // p3faith: offline Quran (real bundled Tanzil Arabic + Pickthall English)
    'quran_list': (build: (_) { SharedPreferences.setMockInitialValues({'quran_last_read_v1': '18:10'}); preloadRealQuran(); return const QuranScreen(); }, mode: FakeMode.data, full: true),
    'quran_reader': (build: (_) { SharedPreferences.setMockInitialValues({'quran_bookmarks_v1': ['1:2']}); return QuranReaderScreen(data: realQuranData(), sura: 1); }, mode: FakeMode.data, full: true),
    'quran_reader_en': (build: (_) { SharedPreferences.setMockInitialValues({'quran_translation_v1': 'en'}); return QuranReaderScreen(data: realQuranData(), sura: 112); }, mode: FakeMode.data, full: true),
    'quran_about': (build: (_) => QuranAboutScreen(notice: realQuranData().arabicNotice), mode: FakeMode.data, full: true),
    // gap-quranblood: para list + reader at the end of a sura (next sura)
    'quran_juz': (build: (_) { preloadRealQuran(); return const QuranScreen(initialTab: 1); }, mode: FakeMode.data, full: true),
    'quran_reader_end': (build: (_) => QuranReaderScreen(data: realQuranData(), sura: 112, aya: 3), mode: FakeMode.data, full: true),
    // /gap-quranblood
    // quranread: learn to read Quran (real lessons + real Tanzil Uthmani text)
    'quran_learn': (build: (_) => QuranLearnScreen(progress: qlShotProgress()), mode: FakeMode.data, full: true),
    'quran_learn_letters': (build: (_) => QuranLessonScreen(stage: kQlStages[0], lesson: kQlStages[0].lessons[0], progress: qlShotProgress(), player: QvSilentPlayer()), mode: FakeMode.data, full: true),
    'quran_learn_harakat': (build: (_) => QuranLessonScreen(stage: kQlStages[1], lesson: kQlStages[1].lessons[0], progress: qlShotProgress(), player: QvSilentPlayer()), mode: FakeMode.data, full: true),
    'quran_learn_ayat': (build: (_) { preloadRealUthmani(); return QuranLessonScreen(stage: kQlStages[7], lesson: kQlStages[7].lessons[1], progress: qlShotProgress(), player: QvSilentPlayer()); }, mode: FakeMode.data, full: true),
    'quran_learn_tajweed': (build: (_) { preloadRealUthmani(); return QuranLessonScreen(stage: kQlStages[8], lesson: kQlStages[8].lessons[2], progress: qlShotProgress(), player: QvSilentPlayer()); }, mode: FakeMode.data, full: true),
    // result state of "I read, check me": the text a phone engine returns when the last word is missed
    'quran_learn_check': (build: (_) { preloadRealUthmani(); return Scaffold(body: SafeArea(child: ReciteSheet(expected: realUthmani().text(kQlStages[7].lessons[1].items[0].ref!)!, initialHeard: '\u0642\u0644 \u0647\u0648 \u0627\u0644\u0644\u0647'))); }, mode: FakeMode.data, full: true),
    'quran_learn_about': (build: (_) { preloadRealUthmani(); return const QuranLearnAboutScreen(); }, mode: FakeMode.data, full: true),
    // quranview: bilingual ayah view (real QuranEnc texts; QF part = test fixture) + tafsir/shane nuzul sheet
    'qv_ayah': (build: (_) { SharedPreferences.setMockInitialValues({}); QuranBilingualApi.clearForTest(); return AyahViewScreen(data: realQuranData(), sura: 1, aya: 1, player: QvSilentPlayer(), api: QuranBilingualApi((p) async => fakeQuranViewGet(p)!)); }, mode: FakeMode.data, full: true),
    'qv_ayah_qf_pending': (build: (_) { SharedPreferences.setMockInitialValues({}); QuranBilingualApi.clearForTest(); return AyahViewScreen(data: realQuranData(), sura: 1, aya: 1, player: QvSilentPlayer(), api: QuranBilingualApi((p) async => fakeQuranViewGet(p, qfOn: false)!)); }, mode: FakeMode.data, full: true),
    'qv_tafsir_shan': (build: (_) { QuranBilingualApi.clearForTest(); return Scaffold(body: SafeArea(child: QuranTafsirBody(api: QuranBilingualApi((p) async => fakeQuranViewGet(p)!), sura: 80, aya: 1))); }, mode: FakeMode.data, full: true),
    'qv_tafsir_none': (build: (_) { QuranBilingualApi.clearForTest(); return Scaffold(body: SafeArea(child: QuranTafsirBody(api: QuranBilingualApi((p) async => fakeQuranViewGet(p)!), sura: 1, aya: 1))); }, mode: FakeMode.data, full: true),
    // quranshikhi: the owner-approved letter lesson (bn + en lines, four forms,
    // makhraj, under review, streak), joining letters, a new short sura.
    'quran_learn_letter': (build: (_) => QuranLessonScreen(stage: kQlStages[0], lesson: kQlStages[0].lessons[0], progress: qlShotProgress(), initialItem: 'l_ba', player: QvSilentPlayer()), mode: FakeMode.data, full: true),
    'quran_learn_joining': (build: (_) => QuranLessonScreen(stage: kQlStages[0], lesson: kQlStages[0].lessons.firstWhere((l) => l.id == 'joining'), progress: qlShotProgress(), player: QvSilentPlayer()), mode: FakeMode.data, full: true),
    'quran_learn_sura_fil': (build: (_) { preloadRealUthmani(); return QuranLessonScreen(stage: kQlStages[7], lesson: kQlStages[7].lessons.firstWhere((l) => l.id == 'fil'), progress: qlShotProgress(), player: QvSilentPlayer()); }, mode: FakeMode.data, full: true),
    'exam': (build: (_) => const ExamResultScreen(), mode: FakeMode.data, full: true),
    'circle': (build: (_) => const CircleScreen(), mode: FakeMode.data, full: true),
    // build-61: Connected Circle chat/call/privacy + Safe Journey + referral + CRM first-run
    'circle_chat': (build: (l) => CircleChatScreen(member: _circleMember(l), identity: _identity), mode: FakeMode.data, full: true),
    'circle_call_history': (build: (_) => const CircleCallHistoryScreen(), mode: FakeMode.data, full: true),
    'circle_privacy': (build: (_) => const CirclePrivacyScreen(), mode: FakeMode.data, full: true),
    'circle_search': (build: (l) => CircleSearchScreen(members: [_circleMember(l)], identity: _identity), mode: FakeMode.data, full: true),
    'referral': (build: (_) => const ReferralScreen(), mode: FakeMode.data, full: true),
    'journey_start': (build: (_) => const JourneyStartScreen(), mode: FakeMode.data, full: true),
    'journey_live': (build: (_) => const JourneyLiveScreen(journeyId: 1), mode: FakeMode.data, full: true),
    'journey_sos': (build: (_) => const JourneySosScreen(journeyId: 1), mode: FakeMode.data, full: true),
    'journey_settings': (build: (_) => const JourneySettingsScreen(), mode: FakeMode.data, full: true),
    'journey_fake_call': (build: (l) => JourneyFakeCallScreen(caller: l == 'bn' ? 'Ammu' : 'Mom'), mode: FakeMode.data, full: true),
    // Wrap in Scaffold (as the real host CrmHomeScreen does) so the interactive
    // Material widgets have a Material ancestor — without it the gallery shot
    // degrades to the framework's "no Material" gray/tofu blocks.
    'crm_firstrun': (build: (_) => Scaffold(body: CrmFirstRunScreen(onReady: () async {})), mode: FakeMode.data, full: true),
    'crm_firstrun_join': (build: (_) => Scaffold(body: CrmFirstRunScreen(onReady: () async {}, previewJoin: true)), mode: FakeMode.data, full: true),
    'legal': (build: (_) => const LegalScreen(), mode: FakeMode.data, full: true),
    // ps1-photo: Photo Studio (free / premium / unavailable / refusal / export gate)
    for (final e in ps1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // d1-photo: tools, progress + cancel, server restore, batch
    for (final e in d1PhotoShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // w1-webphoto: lifeassisto.com/photo deep link -> Photo Studio (gate kept)
    for (final e in w1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // photobar: editor + Bangladesh ID photo cards, crop / ID framer / filters / text / stickers
    for (final e in photobarShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    for (final e in c2Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // c2-calls
    for (final e in b1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // b1-calls
    for (final e in callsAShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // calls-a
    for (final e in callpipShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // callpip
    for (final e in f3Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // f3-design
    for (final e in cdeShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cde-chat
    for (final e in eGapsShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // e-gaps
    // h1-home: home ad hero (free / premium) + image in chat
    // (home hero shots: no urgent cards, so the welcome slot is visible)
    for (final e in h1Shots.entries)
      e.key: (build: e.value, mode: e.key.startsWith('home_hero') ? FakeMode.empty : FakeMode.data, full: true),
    // home_v2: the owner's new home (+ All Services, AI chat screen, picker)
    for (final e in homeV2Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // f1-founders: Founding Member badge + Send feedback sheet
    for (final e in f1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // pay1: checkout sheet (Play first / gateway only / kill-switch / not set up)
    for (final e in pay1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // admobump: Settings -> Ads privacy (UMP required / not required)
    for (final e in admobumpShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    for (final e in tl1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // tl1
    for (final e in cctv1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctv1
    for (final e in design2Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // design2-1215
    for (final e in cctvdetShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvdet
    for (final e in cctvalertsShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvalerts
    for (final e in cctvaicheckShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvaicheck
    for (final e in cctvguardShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvguard
    for (final e in cctvcapShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvcap
    for (final e in cctvactivityShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvactivity
    for (final e in cashguardShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cashguard
    for (final e in phonecamShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvphone
    for (final e in gapCctvShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // gap-cctv
    for (final e in ipcamShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvbox
    for (final e in cctvxShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvx
    for (final e in cctvevidenceShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvevidence
    for (final e in cctvescalateShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvescalate
    for (final e in cctvactShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvact
    for (final e in cctvpriceShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvprice
    for (final e in buyinsideShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // buyinside
    for (final e in safeplansShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // safeplans
    for (final e in carecallShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // carecall
    for (final e in fcbrainShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // fcbrain
    for (final e in fcsosShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // fcsos
    for (final e in fcelderShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // fcelder
    for (final e in cctvarmShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvarm
    for (final e in cctvteamShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvteam
    for (final e in cctvconnectShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvconnect
    for (final e in cctvrolesShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // cctvroles
    for (final e in booking1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // booking1
    for (final e in agentCoreShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // agent-core WP-APP
    for (final e in bizopsShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // bizops
    for (final e in budremShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // budrem
    for (final e in remhbarShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // remhbar
    for (final e in remhbudShots.entries) e.key: (build: e.value.build, mode: e.value.mode, full: true), // remhbud
    for (final e in retention1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // retention1
    for (final e in mktengineShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // mktengine
    for (final e in bizaiShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // bizai
    for (final e in bizai2Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // bizai2
    // p1-bizagent: Business AI Agent (home, first run, setup, approvals, inbox, chat)
    for (final e in p1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    for (final e in g1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // g1-bizagent
    for (final e in p4WorldShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // p4-world
    for (final e in homefeedShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // homefeed
    for (final e in p3farmShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // p3farm
    // ---- a1 Premium QA: screens that had no gallery shot ----
    'ai_chat': (build: (_) => const AiChatScreen(), mode: FakeMode.data, full: true),
    'nearby': (build: (_) => const NearbyScreen(debugLocationDenied: true), mode: FakeMode.data, full: true),
    // truth (27 Oct): live rows + licence line; business first win = ledger;
    // Safe Journey with an empty circle offers "add a family member".
    'truth_nearby_live': (build: (_) => const NearbyScreen(debugLocation: (lat: 23.738, lon: 90.395)), mode: FakeMode.data, full: true),
    // nearby (owner 3 Nov): police list + numbers, and a general category (Open in Google Maps)
    'nearby_police': (build: (_) => const NearbyScreen(placeType: 'police', debugLocation: (lat: 23.738, lon: 90.395)), mode: FakeMode.data, full: true),
    'nearby_general': (build: (_) => const NearbyScreen(placeType: 'atm', debugLocation: (lat: 23.738, lon: 90.395)), mode: FakeMode.data, full: true),
    'truth_firstwin_business': (build: (_) => Scaffold(body: SafeArea(child: Builder(builder: (c) => OnbFirstWin(role: OnbRole.business, onPick: (w) => ScaffoldMessenger.of(c).showSnackBar(SnackBar(content: Text(w.name))))))), mode: FakeMode.data, full: true),
    'truth_journey_empty_circle': (build: (_) => const JourneyStartScreen(), mode: FakeMode.empty, full: true),
    // sjstart2: "Who watches" chips (family first, more than one) + plate photo; usual-trip suggestion
    'sjstart2_watchers': (build: (l) { var sel = <int>{1, 2}; return StatefulBuilder(builder: (c, set) => Scaffold(appBar: AppBar(title: Text(AppLocalizations.of(c).journeyWhoKnows)), body: ListView(padding: const EdgeInsets.all(16), children: [
          JourneyWatcherChips(rows: [
            {'id': 1, 'name': l == 'bn' ? 'আম্মু' : 'Mum', 'relation': 'mother'},
            {'id': 2, 'name': l == 'bn' ? 'আব্বু' : 'Dad', 'relation': 'father'},
            {'id': 3, 'name': l == 'bn' ? 'রিনা (বোন)' : 'Rina (sister)', 'relation': 'sister'},
            {'id': 4, 'name': l == 'bn' ? 'রাফি (অফিস)' : 'Rafi (office)', 'relation': 'colleague'},
          ], selected: sel, onChanged: (v) => set(() => sel = v)),
          const SizedBox(height: 8),
          Text(AppLocalizations.of(c).sj2WatchCount(l == 'bn' ? const ['০', '১', '২', '৩', '৪'][sel.length] : '${sel.length}')),
          const SizedBox(height: 16),
          JourneyPlatePhotoTile(bytes: null, onPick: () => sj2PickPlatePhoto(c), onRemove: () {}),
        ]))); }, mode: FakeMode.data, full: true),
    'sjstart2_suggest': (build: (l) => JourneyStartScreen(suggest: JourneySuggestion(oLat: 23.78, oLng: 90.426, dLat: 23.7925, dLng: 90.4078, name: l == 'bn' ? 'অফিস' : 'Office', kind: 'office', mode: 'cng', usualMin: 510, times: 4)), mode: FakeMode.data, full: true),
    'used_phone_check': (build: (_) => const UsedPhoneCheckScreen(), mode: FakeMode.data, full: true),
    // b6-antitheft: always-on Lost/Stolen engine (status, options, honest limits)
    'at_protection_off': (build: (_) => const AlwaysOnProtectionScreen(), mode: FakeMode.empty, full: true),
    'at_protection_on': (build: (_) => const AlwaysOnProtectionScreen(), mode: FakeMode.data, full: true),
    'at_timeline': (build: (_) => const AntiTheftTimelineScreen(), mode: FakeMode.data, full: true),
    'vehicles': (build: (_) => const MyVehiclesScreen(), mode: FakeMode.data, full: true),
    'smartwatch': (build: (_) => const SmartwatchScreen(), mode: FakeMode.data, full: true),
    'unseen': (build: (_) => const UnseenWorldScreen(), mode: FakeMode.data, full: true),
    // a2-cctv Premium QA (Business + Money)
    'biz_hub': (build: (_) => const BusinessHubScreen(), mode: FakeMode.data, full: true),
    'biz_products': (build: (_) => const ProductsScreen(businessId: 1), mode: FakeMode.data, full: true),
    'biz_khata': (build: (l) { SharedPreferences.setMockInitialValues({}); return KhataScreen(business: {'id': 1, 'name': l == 'bn' ? 'আমার দোকান' : 'My Shop', 'role': 'owner'}); }, mode: FakeMode.data, full: true),
    'biz_cashbox': (build: (l) => CashboxScreen(business: {'id': 1, 'name': l == 'bn' ? 'আমার দোকান' : 'My Shop', 'role': 'owner'}), mode: FakeMode.data, full: true),
    'biz_customers': (build: (_) => const CustomersScreen(businessId: 1), mode: FakeMode.data, full: true),
    'biz_quick_sell': (build: (_) => const QuickSellScreen(businessId: 1), mode: FakeMode.data, full: true),
    // bizbar: low-stock filter, due checkout (names the customer), hub card
    'bb_staff': (build: (_) => const StaffScreen(businessId: 1), mode: FakeMode.data, full: true),
    'bb_staff_empty': (build: (_) => const StaffScreen(businessId: 1), mode: FakeMode.empty, full: true),
    'bb_low_stock': (build: (_) => const ProductsScreen(businessId: 1, lowOnly: true), mode: FakeMode.data, full: true),
    'bb_checkout': (build: (_) => const Scaffold(body: CheckoutSheet(cart: {'lines': [{'id': 1, 'product_id': 5, 'product_name': 'Soap', 'variant_key': '__base__', 'qty': 2, 'unit_price': 10000}], 'subtotal': 20000, 'total': 20000}, businessId: 1)), mode: FakeMode.data, full: true),
    'bb_low_stock_card': (build: (_) => Scaffold(body: ListView(padding: const EdgeInsets.all(16), children: [LowStockCard(businessId: 1, onOpen: () {})])), mode: FakeMode.data, full: false),
    'biz_reports': (build: (_) => const ReportsScreen(businessId: 1), mode: FakeMode.data, full: true),
    'biz_orders': (build: (_) => const OrdersScreen(), mode: FakeMode.data, full: true),
    'biz_payments': (build: (_) => const PaymentsScreen(), mode: FakeMode.data, full: true),
    'money_report': (build: (_) => const MoneyReportScreen(), mode: FakeMode.data, full: true),
    'money_networth': (build: (_) => const MoneyNetWorthScreen(), mode: FakeMode.data, full: true),
    'money_trends': (build: (_) => const MoneyTrendsScreen(), mode: FakeMode.data, full: true),
    'money_loan_detail': (build: (l) => MoneyLoanDetailScreen(item: {'localId': 'l1', 'serverId': 1, 'data': {'id': 1, 'kind': 'given', 'person': l == 'bn' ? 'রহিম' : 'Rahim', 'amount': '2000', 'paid': '500'}}), mode: FakeMode.data, full: true),
    'biz_products_empty': (build: (_) => const ProductsScreen(businessId: 1), mode: FakeMode.empty, full: false),
    // ledger100: digital khata to 100
    'ldg_send': (build: (l) => TagadaSendScreen(business: const {'id': 1, 'name': 'Rahim Store', 'role': 'owner'}, parties: fakeKhataParties('customer', l == 'bn')), mode: FakeMode.data, full: true),
    'ldg_schedule': (build: (l) => Scaffold(body: SafeArea(child: TagadaScheduleSheet(business: const {'id': 1, 'role': 'owner'}, party: fakeKhataParties('customer', l == 'bn')[0]))), mode: FakeMode.data, full: true),
    'ldg_free': (build: (_) => const Scaffold(body: SafeArea(child: KhataFreePromiseDetails())), mode: FakeMode.data, full: true),
    'ldg_statement': (build: (l) => khataStatementPreview(const {'id': 1, 'role': 'owner'}, fakeKhataParties('customer', l == 'bn')[0]), mode: FakeMode.data, full: true),
    'ldg_khata_pending': (build: (l) { SharedPreferences.setMockInitialValues({'khata_outbox_v1': jsonEncode([{'cid': 'kx-shot0001', 'biz': 1, 'party': 1, 'pname': 'Karim Store', 'book': 'customer', 'kind': 'entry', 'dir': 'gave', 'amt': 50000, 'note': '', 'at': '2026-10-27T10:00:00', 'created': '2026-10-27T04:00:00Z', 'state': 'pending'}, {'cid': 'kx-shot0002', 'biz': 1, 'party': 3, 'pname': 'Salma', 'book': 'customer', 'kind': 'payment', 'dir': '', 'amt': 10000, 'note': '', 'at': '2026-10-27T10:00:00', 'created': '2026-10-27T04:01:00Z', 'state': 'failed', 'err': l == 'bn' ? 'এন্ট্রি ভুল।' : 'Invalid entry.'}])}); return KhataScreen(business: {'id': 1, 'name': l == 'bn' ? 'আমার দোকান' : 'My Shop', 'role': 'owner'}); }, mode: FakeMode.data, full: true),
    'biz_khata_error': (build: (l) { SharedPreferences.setMockInitialValues({}); return KhataScreen(business: const {'id': 1, 'name': 'X', 'role': 'owner'}); }, mode: FakeMode.fail, full: false), // ledger100: no saved copy -> the error state
    'biz_reports_loading': (build: (_) => const ReportsScreen(businessId: 1), mode: FakeMode.slow, full: false),
    // a2-cctv Premium QA batch 2
    'crm_home': (build: (_) => const CrmHomeScreen(previewOrg: 1), mode: FakeMode.data, full: true),
    'crm_companies': (build: (_) => Scaffold(appBar: AppBar(title: const Text('CRM')), body: const CrmCompaniesScreen(org: 1)), mode: FakeMode.data, full: true),
    'crm_reports': (build: (_) => Scaffold(appBar: AppBar(title: const Text('CRM')), body: const CrmReportsScreen(org: 1)), mode: FakeMode.data, full: true),
    'crm_lead_detail': (build: (_) => const CrmLeadDetailScreen(org: 1, leadId: 1), mode: FakeMode.data, full: true),
    // crm100: one customer history page, merged customer list, quotes, send
    'crm100_history': (build: (_) => const CustomerHistoryScreen(target: CustomerTarget(phone: '01712345678')), mode: FakeMode.data, full: true),
    'crm100_history_empty': (build: (_) => const CustomerHistoryScreen(target: CustomerTarget(phone: '01811111111')), mode: FakeMode.empty, full: false),
    'crm100_customers': (build: (_) => const CustomerListScreen(), mode: FakeMode.data, full: true),
    'crm100_customers_empty': (build: (_) => const CustomerListScreen(), mode: FakeMode.empty, full: false),
    // invoices: hub, 80 mm / 58 mm / A4 paper, settings, new service invoice
    'inv_hub': (build: (_) => const InvoicesScreen(businessId: 1), mode: FakeMode.data, full: true),
    'inv_hub_empty': (build: (_) => const InvoicesScreen(businessId: 1), mode: FakeMode.empty, full: false),
    'inv_paper_80': (build: (_) => InvoiceScreen(initial: fakeSaleInvoice(), paper: InvoicePaper.mm80), mode: FakeMode.data, full: true),
    'inv_paper_58_plain': (build: (_) => InvoiceScreen(initial: fakeSaleInvoice(template: 'cafe', vat: false, due: 10000), paper: InvoicePaper.mm58), mode: FakeMode.data, full: true),
    'inv_paper_a4_lawyer': (build: (_) => InvoiceScreen(initial: {...fakeSaleInvoice(template: 'lawyer'), 'kind': 'manual', 'payment_method': ''}, paper: InvoicePaper.a4, lang: 'en'), mode: FakeMode.data, full: true),
    'inv_settings': (build: (_) => const InvoiceSettingsScreen(businessId: 1), mode: FakeMode.data, full: true),
    'inv_new': (build: (_) => const NewInvoiceScreen(businessId: 1), mode: FakeMode.data, full: true),
    // invdesign: one paper per business-type design (switch invoice_designs on)
    'inv_design_cafe': (build: (l) => _InvDesignFlags(child: InvoiceScreen(initial: fakeDesignInvoice('cafe'), paper: InvoicePaper.mm58, lang: l)), mode: FakeMode.data, full: true),
    'inv_design_restaurant': (build: (l) => _InvDesignFlags(child: InvoiceScreen(initial: fakeDesignInvoice('restaurant'), paper: InvoicePaper.mm80, lang: l)), mode: FakeMode.data, full: true),
    'inv_design_fine_dining': (build: (l) => _InvDesignFlags(child: InvoiceScreen(initial: fakeDesignInvoice('fine_dining'), paper: InvoicePaper.a4, lang: l)), mode: FakeMode.data, full: true),
    'inv_design_ecommerce': (build: (l) => _InvDesignFlags(child: InvoiceScreen(initial: fakeDesignInvoice('ecommerce'), paper: InvoicePaper.mm80, lang: l)), mode: FakeMode.data, full: true),
    'inv_design_retail': (build: (l) => _InvDesignFlags(child: InvoiceScreen(initial: fakeDesignInvoice('retail'), paper: InvoicePaper.mm58, lang: l)), mode: FakeMode.data, full: true),
    'inv_design_electronics': (build: (l) => _InvDesignFlags(child: InvoiceScreen(initial: fakeDesignInvoice('electronics'), paper: InvoicePaper.a4, lang: l)), mode: FakeMode.data, full: true),
    'inv_design_lawyer': (build: (l) => _InvDesignFlags(child: InvoiceScreen(initial: fakeDesignInvoice('lawyer'), paper: InvoicePaper.a4, lang: l)), mode: FakeMode.data, full: true),
    'inv_design_vat_invoice': (build: (l) => _InvDesignFlags(child: InvoiceScreen(initial: fakeDesignInvoice('vat_invoice'), paper: InvoicePaper.a4, lang: l)), mode: FakeMode.data, full: true),
    'inv_design_tax_consultant': (build: (l) => _InvDesignFlags(child: InvoiceScreen(initial: fakeDesignInvoice('tax_consultant'), paper: InvoicePaper.a4, lang: l)), mode: FakeMode.data, full: true),
    'inv_design_service': (build: (l) => _InvDesignFlags(child: InvoiceScreen(initial: fakeDesignInvoice('service'), paper: InvoicePaper.a4, lang: l)), mode: FakeMode.data, full: true),
    'inv_design_both': (build: (_) => const _InvDesignFlags(child: InvoiceScreen(initial: null, loader: _invRestaurant, paper: InvoicePaper.mm80, lang: 'both')), mode: FakeMode.data, full: true),
    'inv_design_settings': (build: (_) => const _InvDesignFlags(child: InvoiceSettingsScreen(businessId: 1)), mode: FakeMode.data, full: true),
    'crm100_quotes': (build: (_) => const ShopQuoteListScreen(), mode: FakeMode.data, full: true),
    'crm100_quote_builder': (build: (_) => const ShopQuoteBuilderScreen(customerName: 'Karim Mia', customerPhone: '01712345678'), mode: FakeMode.data, full: true),
    'crm100_send': (build: (_) => const Scaffold(body: SafeArea(child: CrmSendSheet(target: CustomerTarget(phone: '01712345678'), name: 'Karim Mia', initialText: 'Hello Karim Mia, your saree is ready.'))), mode: FakeMode.data, full: false),
    'biz_order_detail': (build: (_) => const OrderDetailScreen(orderId: 101), mode: FakeMode.data, full: true),
    'money_import': (build: (_) => const MoneyImportScreen(), mode: FakeMode.data, full: true),
    // callmoney: after-call note + money from notifications (consent, review, sheet)
    'cmn_settings': (build: (_) { SharedPreferences.setMockInitialValues({'cm_consent_call_v1': 'x', 'cm_consent_money_v1': 'x', 'cm_callnote_on': true, 'cm_money_on': true}); NotifListenChannel.instance = FakeNotifBridge(st: const NotifListenStatus(available: true, granted: true, callNote: true, money: true)); return const CallMoneySettingsScreen(); }, mode: FakeMode.data, full: true),
    'cmn_settings_off': (build: (_) { SharedPreferences.setMockInitialValues({}); NotifListenChannel.instance = FakeNotifBridge(); return const CallMoneySettingsScreen(); }, mode: FakeMode.data, full: true),
    'cmn_consent_money': (build: (_) => const NotifConsentScreen(feature: 'money'), mode: FakeMode.data, full: true),
    'cmn_consent_call': (build: (_) => const NotifConsentScreen(feature: 'call'), mode: FakeMode.data, full: true),
    'cmn_review': (build: (_) { SharedPreferences.setMockInitialValues({'cm_consent_money_v1': 'x', 'cm_money_on': true}); NotifListenChannel.instance = FakeNotifBridge(queue: fakeMoneyQueue()); return const MoneyNotifReviewScreen(focusId: 1); }, mode: FakeMode.data, full: true),
    // gap-callmoney: SMS + app of one payment = one card; unclear amount -> type it
    'cmn_review_gaps': (build: (_) { SharedPreferences.setMockInitialValues({'cm_consent_money_v1': 'x', 'cm_money_on': true}); NotifListenChannel.instance = FakeNotifBridge(queue: fakeMoneyQueueGaps()); return const MoneyNotifReviewScreen(focusId: 11); }, mode: FakeMode.data, full: true),
    'cmn_review_empty': (build: (_) { SharedPreferences.setMockInitialValues({}); NotifListenChannel.instance = FakeNotifBridge(); return const MoneyNotifReviewScreen(); }, mode: FakeMode.empty, full: true),
    'cmn_callnote': (build: (_) => const Scaffold(body: CallNoteSheet(launch: NotifLaunch(kind: 'callnote', mode: 'type', source: 'sim'), offline: true)), mode: FakeMode.data, full: true),
    // ai-reply-notif: consent, per-app list (on / off / revoked + unlock), companion card preview
    'arn_consent': (build: (_) => const AiReplyNotifConsentScreen(), mode: FakeMode.data, full: true),
    'arn_settings': (build: (_) { SharedPreferences.setMockInitialValues({'arn_consent_v1': 'x', 'arn_on': true, 'arn_apps': ['mycircle', 'whatsapp']}); AiReplyNotifChannel.instance = FakeAiReplyBridge(st: const AiReplyNativeStatus(available: true, granted: true, on: true, apps: ['mycircle', 'whatsapp'], hasToken: true, noCreditCount: 2, installedPackages: {'com.whatsapp', 'com.facebook.orca', 'com.imo.android.imoim'})); return const AiReplyNotifSettingsScreen(); }, mode: FakeMode.data, full: true),
    'arn_settings_off': (build: (_) { SharedPreferences.setMockInitialValues({}); AiReplyNotifChannel.instance = FakeAiReplyBridge(); return const AiReplyNotifSettingsScreen(); }, mode: FakeMode.data, full: true),
    'arn_settings_revoked': (build: (_) { SharedPreferences.setMockInitialValues({'arn_consent_v1': 'x', 'arn_on': true, 'arn_apps': ['whatsapp']}); AiReplyNotifChannel.instance = FakeAiReplyBridge(st: const AiReplyNativeStatus(available: true, granted: false, apps: ['whatsapp'])); return const AiReplyNotifSettingsScreen(); }, mode: FakeMode.data, full: true),
    'arn_companion': (build: (_) => Scaffold(body: ListView(padding: const EdgeInsets.all(16), children: const [AiReplyCompanionCard()])), mode: FakeMode.data, full: false),
    'shop_cameras': (build: (_) => const ShopBoxScreen(initialTab: 1), mode: FakeMode.data, full: true),
    'shop_alerts': (build: (_) => const ShopBoxScreen(initialTab: 2), mode: FakeMode.data, full: true),
    'shop_report': (build: (_) => const ShopBoxScreen(initialTab: 3), mode: FakeMode.data, full: true),
    'crm_leads_empty': (build: (_) => Scaffold(appBar: AppBar(title: const Text('CRM')), body: const CrmLeadsScreen(org: 1)), mode: FakeMode.empty, full: false),
    'biz_orders_error': (build: (_) => const OrdersScreen(), mode: FakeMode.fail, full: false),
    // a2-cctv Premium QA batch 3 (data stubs + sheets/dialogs)
    'money_wrapped_data': (build: (_) => const MoneyWrappedScreen(), mode: FakeMode.data, full: true),
    'money_wrapped_thin': (build: (_) => const MoneyWrappedScreen(), mode: FakeMode.empty, full: false),
    'crm_lead_full': (build: (_) => const CrmLeadDetailScreen(org: 1, leadId: 1), mode: FakeMode.data, full: true),
    'crm_proposal': (build: (l) => CrmProposalScreen(org: 1, lead: {'id': 1, 'name': l == 'bn' ? 'করিম গার্মেন্টস' : 'Karim Garments', 'company': 'Karim Garments Ltd'}), mode: FakeMode.data, full: true),
    'sheet_product_new': (build: (_) => const Scaffold(body: SafeArea(child: ProductEditSheet(businessId: 1, role: SellRole('owner')))), mode: FakeMode.data, full: true),
    'sheet_product_edit': (build: (l) => Scaffold(body: SafeArea(child: ProductEditSheet(businessId: 1, role: const SellRole('owner'), product: {'id': 1, 'name': l == 'bn' ? 'পাঞ্জাবি' : 'Panjabi', 'category': l == 'bn' ? 'পোশাক' : 'Clothing', 'sku': 'PJ-01', 'barcode': '', 'description': '', 'variants': [{'key': '__base__', 'size': '', 'colour': '', 'sell_price': 120000, 'cost_price': 80000, 'min_price': 100000, 'stock': 8, 'barcode': '', 'low_stock_at': 3}]}))), mode: FakeMode.data, full: true),
    'sheet_product_staff': (build: (_) => const Scaffold(body: SafeArea(child: ProductEditSheet(businessId: 1, role: SellRole('staff')))), mode: FakeMode.data, full: false),
    'sheet_customer_new': (build: (_) => const Scaffold(body: SafeArea(child: CustomerEditSheet(businessId: 1))), mode: FakeMode.data, full: true),
    'sheet_customer_edit': (build: (l) => Scaffold(body: SafeArea(child: CustomerEditSheet(businessId: 1, customer: {'id': 1, 'name': l == 'bn' ? 'নাদিয়া' : 'Nadia', 'phone': '01712345678', 'area': l == 'bn' ? 'মিরপুর' : 'Mirpur', 'address': '', 'notes': '', 'vip': true}))), mode: FakeMode.data, full: true),
    'sheet_khata_due': (build: (l) => Scaffold(body: SafeArea(child: khataEntrySheetPreview({'id': 1, 'name': 'X', 'role': 'owner'}))), mode: FakeMode.data, full: true),
    'sheet_khata_payment': (build: (l) => Scaffold(body: SafeArea(child: khataEntrySheetPreview({'id': 1, 'name': 'X', 'role': 'owner'}, isDue: false))), mode: FakeMode.data, full: true),
    'dialog_sale_void': (build: (_) => const Scaffold(body: Center(child: SaleVoidDialog())), mode: FakeMode.data, full: true),
    // a2-cctv: Shop Box (CCTV Part 4) — Business plan stubbed in FakeApi
    'shop_box': (build: (_) => const ShopBoxScreen(), mode: FakeMode.data, full: true),
    'shop_eod': (build: (_) => const ShopEodScreen(siteId: 1), mode: FakeMode.data, full: true),
    'shop_live_offline': (build: (l) => ShopLiveScreen(cameraId: 1, cameraName: l == 'bn' ? 'ক্যাশ কাউন্টার' : 'Cash counter'), mode: FakeMode.data, full: true),
    'shop_mode_pair': (build: (_) => const ShopBoxModeScreen(), mode: FakeMode.data, full: true),
    'shop_mode_paired': (build: (l) => ShopBoxModeScreen(preview: (token: 'demo', cameraId: 1, site: l == 'bn' ? 'মিরপুর শাখা' : 'Mirpur branch', camera: l == 'bn' ? 'ক্যাশ কাউন্টার' : 'Cash counter')), mode: FakeMode.data, full: true),
    'shop_cam_settings': (build: (l) => Scaffold(body: SafeArea(child: ShopCameraSettingsSheet(camera: {'id': 1, 'name': l == 'bn' ? 'ক্যাশ কাউন্টার' : 'Cash counter', 'enabled': true, 'online': false, 'last_seen': '2026-10-21T03:10:00Z', 'restricted_zone': true, 'hours': {'open': '09:00', 'close': '22:00'}, 'camera_token': 'demo-cam-token-xyz'}))), mode: FakeMode.data, full: true),
    // v1-vehicle: vehicle tracking (live map, playback, engine cut, OBD, Car Mode, fleet)
    'veh_tracking': (build: (_) => const VehicleTrackingScreen(), mode: FakeMode.data, full: true),
    'veh_tracker': (build: (_) => const VehicleTrackerScreen(trackerId: 1), mode: FakeMode.data, full: true),
    'veh_tracker_bottom': (build: (_) => const VehicleTrackerScreen(trackerId: 1), mode: FakeMode.data, full: true),
    'veh_settings_bottom': (build: (l) => VehicleTrackerSettingsScreen(tracker: {'id': 1, 'name': l == 'bn' ? 'পরিবারের গাড়ি' : 'Family car', 'live': {'lat': 23.79, 'lng': 90.41}, 'settings': {'speed_limit_kmh': 80, 'night_ignition_alert': true, 'night_start': '23:00', 'night_end': '05:00', 'moving_interval_s': 5, 'parked_interval_s': 180, 'geofences': [{'id': 'h', 'name': l == 'bn' ? 'বাসা' : 'Home', 'lat': 23.78, 'lng': 90.41, 'radius_m': 400}], 'cutoff_requires_approval': true, 'approver_member_id': 1}}), mode: FakeMode.data, full: true),
    'veh_pair_sheet': (build: (_) => const Scaffold(body: SafeArea(child: PairTrackerSheet(monthCredits: 50))), mode: FakeMode.data, full: true),
    'veh_obd_bottom': (build: (_) => const VehicleObdScreen(trackerId: 1, previewReading: ObdReading(coolantC: 88, batteryV: 12.4, rpm: 790, dtcs: ['P0301'])), mode: FakeMode.data, full: true),
    // veh100b: engine-hot warning (dongle reading over 105 °C)
    'veh_obd_hot': (build: (_) => const VehicleObdScreen(previewReading: ObdReading(coolantC: 112, batteryV: 12.1, rpm: 900)), mode: FakeMode.data, full: false),
    'veh_car_mode': (build: (_) => const CarModeScreen(), mode: FakeMode.data, full: true),
    'veh_fleet': (build: (_) => const FleetDashboardScreen(), mode: FakeMode.data, full: true),
    'veh_fleet_locked': (build: (_) => const FleetDashboardScreen(), mode: FakeMode.data, full: false),
    'veh_tracking_empty': (build: (_) => const VehicleTrackingScreen(), mode: FakeMode.empty, full: false),
    'veh_tracking_error': (build: (_) => const VehicleTrackingScreen(), mode: FakeMode.fail, full: false),
    // cctvveh: owner checklist — honest empty states with one big button + how-to
    'vehicles_empty': (build: (_) => const MyVehiclesScreen(), mode: FakeMode.empty, full: false),
    'veh_drivers_empty': (build: (_) => const VehicleDriversScreen(), mode: FakeMode.empty, full: false),
    'shop_box_empty': (build: (_) => const ShopBoxScreen(), mode: FakeMode.empty, full: false),
    'shop_cameras_empty': (build: (_) => const ShopBoxScreen(initialTab: 1), mode: FakeMode.empty, full: false),
    // state variants (single representative each)
    'subscriptions_empty': (build: (_) => const SubscriptionsScreen(), mode: FakeMode.empty, full: false),
    'subscriptions_loading': (build: (_) => const SubscriptionsScreen(), mode: FakeMode.slow, full: false),
    'subscriptions_error': (build: (_) => const SubscriptionsScreen(), mode: FakeMode.fail, full: false),
    'vault_empty': (build: (_) => const VaultScreen(previewUnlocked: true), mode: FakeMode.empty, full: false),
    'vault_error': (build: (_) => const VaultScreen(previewUnlocked: true), mode: FakeMode.fail, full: false),
    // p3docs: Documents end-to-end lock (off / locked on a new phone) + share link
    'vde2e_off': (build: (_) => VaultE2EScreen(lock: VaultLock(kv: MemoryKv()), backend: FakeE2E(), keyring: VaultE2E(kv: MemoryKv())), mode: FakeMode.data, full: true),
    'vde2e_locked': (build: (_) => VaultE2EScreen(lock: VaultLock(kv: MemoryKv()), backend: FakeE2E({'ok': true, 'recovery_wrap': true, 'helpers': [{'id': 1, 'helper_name': 'Rahima'}], 'sealed_docs': 2, 'help_inbox': 0}), keyring: VaultE2E(kv: MemoryKv())), mode: FakeMode.data, full: true),
    'vde2e_share': (build: (_) => Scaffold(body: VaultShareSheet(docId: 1, title: 'Passport', backend: FakeE2E(), loadPlain: () async => null)), mode: FakeMode.data, full: false),
    // ---- c3-msg ---- ticks, decrypted previews, typing, unread, presence
    'c3_chat_list': (build: (_) => Scaffold(appBar: AppBar(title: Builder(builder: (ctx) => Text(AppLocalizations.of(ctx).sidebarMyCircle))), body: MsgrHubChatList(identity: C3Fake.me, members: const [])), mode: FakeMode.data, full: true),
    'c3_chat': (build: (l) => CircleChatScreen(member: C3Fake.member(l == 'bn'), identity: C3Fake.me), mode: FakeMode.data, full: true),
    // sitefix: website hero — My Circle chat with live location, voice note, reached-safely card
    'c3_circle_hero': (build: (l) => CircleChatScreen(member: C3Fake.memberHero(l == 'bn'), identity: C3Fake.me), mode: FakeMode.data, full: true),
    'ps_circle_media': (build: (l) => CircleChatScreen(member: C3Fake.memberMedia(l == 'bn'), identity: C3Fake.me), mode: FakeMode.data, full: true), // order5
    'c3_msg_info': (build: (l) => Scaffold(appBar: AppBar(), body: Align(alignment: Alignment.bottomCenter, child: Material(elevation: 6, child: MessageInfoView(load: () async => C3Fake.info(l == 'bn'))))), mode: FakeMode.data, full: true),
    'c3_notif_settings': (build: (_) => const MsgrSetNotificationsScreen(), mode: FakeMode.data, full: true),
    // x2-ticks: new outgoing bubble + ✓ / ✓✓ / blue ✓✓, photos, receipts off
    'c3_x2_msg_info_off': (build: (l) => Scaffold(appBar: AppBar(), body: Align(alignment: Alignment.bottomCenter, child: Material(elevation: 6, child: MessageInfoView(load: () async => C3Fake.infoOff(l == 'bn'))))), mode: FakeMode.data, full: true),
    'c3_x2_contact_info': (build: (l) => ContactInfoScreen(member: C3Fake.member(l == 'bn')), mode: FakeMode.data, full: true),
    // e2-keys: opens at the "N unread messages" divider + honest can't-decrypt bubble
    'c3_e2_chat_unread': (build: (l) => CircleChatScreen(member: C3Fake.member4(l == 'bn'), identity: C3Fake.me), mode: FakeMode.data, full: true),
    // ---- /c3-msg ----
    // t1-ticks: chat headers, date separators, legacy info, version gate
    for (final e in t1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // mr1: message requests + full last seen
    for (final e in mr1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // a1-circle: header never cut, same-name rows, call events in the chat
    for (final e in a1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // p3: @Assisto sheet + cards, scam warning, safety cards, stories + notes
    for (final e in p3Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // assisto-share: server-driven Share cards + the admin edit sheet
    for (final e in shareShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // md1: E2E media (attach sheet, bubbles, chat, viewer, preview, recorder)
    for (final e in md1Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // circlemedia: edge-to-edge photo bubble, album layouts 1..6, album sending, preview, viewer
    for (final e in circlemediaShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // p2-money: sponsor card, Sponsored post, offers, paywall
    for (final e in p2Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // p5-growth: Invite friends + Founding seat + branded share sheet
    for (final e in p5Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // wa-polish: go-to-latest + count, Not sent · Tap to retry, call-ended talk time
    for (final e in waPolishShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // wa-polish2: bubble grouping, composer mic + recording strip, Call info
    for (final e in waPolish2Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // circlea: links + E2E preview, safe-link warning, Family / Others picker, Guardians
    for (final e in circleaShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // guardian2: two guardians — who sees me, approve, co-guardian, SOS responder
    for (final e in guardian2Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // bubbles: the floating chat bubble window (can't open / signed out)
    for (final e in bubblesShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // bubbles2: install-day bubbles step (+ on / phone blocks), settings Turn on, My Circle row, in-call bubbles
    for (final e in bubbles2Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // at100: remote switches (owner / offline / trusted), watched phones, intruder consent
    for (final e in at100Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // cityapp: City Service (route options, steps, metro guide, around me, live, women, offices)
    for (final e in cityShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    for (final e in gapNearbyShots.entries) e.key: (build: e.value, mode: FakeMode.fail, full: true), // gap-nearby
    for (final e in cityEmptyShots.entries) e.key: (build: e.value, mode: FakeMode.empty, full: true),
    // mapapp: City map (Badda, Motijheel, Mirpur routes, airport, Google view, trip card)
    for (final e in cityMapShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // aivoice: no-key banner, voice-conversation bar, Bangla voice help
    for (final e in aivoiceShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // mock-02: Hey Assisto self-test (running / result / off) + wake history
    for (final e in mock02Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),

    for (final e in lpteachShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // lpteach
    for (final e in quranShikhiShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true), // quranshikhi
    // aibar: credit line under an AI answer + a not-sent turn with Send again
    for (final e in aibarShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // gap-aichat: Assisto AI cut answer -> full sentence + hint + Continue
    for (final e in gapAichatShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // callsbar: weak-network video call, rating, honest group call, low data
    for (final e in callsbarShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // group-calls: 8-tile grid, video on mobile data, Add person, Join bar
    for (final e in groupCallShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // merge-03-06 (owner yes 24 Dec): Hikvision/Dahua direct scan, channels, result;
    // digital legacy rule + nominee page — compare with owner_actions/mockups 03_*, 06_*
    for (final e in m0306Shots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),

    // meet05 (mockup 05): Team meetings lobby, meeting in progress, summary
    for (final e in meetingShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // remote support (mockup 04): consent page, no-Usage-access card, helper view, covered
    for (final e in remoteSupportShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
    // invite-join: Join X's circle (form / signed in / expired / offline),
    // share sheet, invited-not-joined list
    for (final e in inviteShots.entries) e.key: (build: e.value, mode: FakeMode.data, full: true),
  };
}

/// a11y1: the gallery's one-time test setup (no-network, anti-theft channel
/// mock, fonts), shared with the a11y sweep (a11y_guidelines_test.dart).
Future<void> gallerySetUpAll() async {
  TestWidgetsFlutterBinding.ensureInitialized();
  // Screens like SafetyScreen/EmergencyScreen read SharedPreferences in
  // initState; provide an in-memory store so the gallery renders them.
  SharedPreferences.setMockInitialValues({});
  HttpOverrides.global = _NoNet();
  // b6-antitheft: the engine channel answers like a running Realme engine
  // (an unanswered channel left the protection screen on its spinner).
  TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
      .setMockMethodCallHandler(const MethodChannel('com.assisto/antitheft'),
          (call) async {
    switch (call.method) {
      case 'capabilities':
        return {'sdk': 33, 'brand': 'realme', 'canCamera': true,
                'canReadSimNumber': false};
      case 'isRunning':
        return galleryAntitheftRunning; // design-1214: the "off" shot
      default:
        return null;
    }
  });
  await loadAppFonts(); // f1-design: Inter + Noto Sans Bengali
  final root = Platform.environment['FLUTTER_ROOT'] ??
      '${Platform.environment['HOME']}/assisto/tools/flutter';
  final icons = '$root/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf';
  if (File(icons).existsSync()) await _loadFont('MaterialIcons', icons);
  // integration b296: load the circle identity once in real time, so
  // CircleScreen's 8 s loadGuard never waits on a vault load that a fake-async
  // test zone cannot finish (a11y "circle bn-x1.3" left the timer pending).
  try {
    await IdentityVault.instance.get().timeout(const Duration(seconds: 15));
  } catch (_) {}
}

/// a11y1: pumps gallery spec [name] exactly like the screenshot gallery
/// (360x800, or 360x1800 for `_bottom`), shared with the a11y sweep.
Future<void> galleryPump(WidgetTester tester, String name, String lang,
    Brightness brightness, Widget screen, FakeMode mode,
    {required GlobalKey key, double textScale = 1.0}) async {
  galleryPrime(name); // db1
  final tall = name.endsWith('_bottom');
  await tester.binding.setSurfaceSize(Size(360, tall ? 1800 : 800));
  final app = _stub(lang: lang, mode: mode);
  if (name.startsWith('fm_')) app.user = f1Founder(app.user!); // f1-founders
  FakeApi.delPending = name.startsWith('dl1_') && name.contains('pending'); // dl1
  if (name.startsWith('dl1_grace')) app.deletionGraceAt = DateTime(2026, 10, 29); // dl1
  final mode2 = brightness == Brightness.light ? ThemeMode.light : ThemeMode.dark;
  await tester.pumpWidget(MultiProvider(
    providers: [
      ChangeNotifierProvider<AppState>.value(value: app),
      ChangeNotifierProvider<Updater>(create: (_) => Updater()),
    ],
    child: RepaintBoundary(
      key: key,
      child: MediaQuery(
        data: MediaQueryData(size: Size(360, tall ? 1800 : 800), textScaler: TextScaler.linear(textScale)),
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          locale: Locale(lang),
          supportedLocales: AppLocalizations.supportedLocales,
          localizationsDelegates: const [
            AppLocalizations.delegate,
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
            BnDayPeriods.delegate, // qa1
          ],
          theme: AssistoTheme.light,
          darkTheme: AssistoTheme.dark,
          themeMode: mode2,
          home: Builder(builder: (_) => screen),
        ),
      ),
    ),
  ));
  await tester.runAsync(() async {
    for (final el in find.byType(Image).evaluate()) {
      final img = el.widget as Image;
      await precacheImage(img.image, el)
          .timeout(const Duration(seconds: 5), onTimeout: () {});
    }
    await Future.delayed(const Duration(milliseconds: 250));
  });
  for (var i = 0; i < 4; i++) {
    await tester.pump(const Duration(milliseconds: 60));
  }
  if (name.startsWith('ps_') || name.startsWith('d2p_')) {
    // order5: media bubbles add their Image.file after the first frames —
    // decode those too so the store shot shows the real photo.
    for (var pass = 0; pass < 6; pass++) {
      await tester.runAsync(() async {
        for (final el in find.byType(Image).evaluate()) {
          final img = el.widget as Image;
          await precacheImage(img.image, el)
              .timeout(const Duration(seconds: 5), onTimeout: () {});
        }
        await Future.delayed(const Duration(milliseconds: 1500));
      });
      await tester.pump(const Duration(milliseconds: 100));
      await tester.pump(const Duration(milliseconds: 100));
    }
  }
  if (name.endsWith('_menu')) {
    try {
      final mv = find.byIcon(Icons.more_vert_rounded);
      if (mv.evaluate().isNotEmpty) { await tester.tap(mv.first); await tester.pumpAndSettle(const Duration(milliseconds: 300)); }
    } catch (_) {}
  }
}

void main() {
  setUpAll(() async {
    await gallerySetUpAll();
    Directory(_outDir).createSync(recursive: true);
  });

  final specs = gallerySpecs(); // db1


  Future<void> shoot(WidgetTester tester, String name, String lang,
      Brightness brightness, Widget screen, FakeMode mode) async {
    // Real elevation shadows (flutter_test draws them as solid black outlines
    // by default, which looks like a bug in review shots). Restored below.
    debugDisableShadows = false;
    // designv2: review shots show the FULL design look (phones with a real
    // GPU), not the lite look emulators / tests get. Fixed pumps only; the
    // _menu shots settle, so they stay lite (a looping pulse never settles).
    if (!name.endsWith('_menu')) DsPerf.debugLite = false;
    addTearDown(() => DsPerf.debugLite = null);
    final key = GlobalKey();
    await galleryPump(tester, name, lang, brightness, screen, mode,
        key: key, textScale: _textScale);
    if (_a11y) await _a11yAudit(tester, name, lang, brightness); // f2-design
    final boundary =
        key.currentContext!.findRenderObject() as RenderRepaintBoundary;
    final image =
        await tester.runAsync(() => boundary.toImage(pixelRatio: 2.0)) as ui.Image;
    final bytes =
        await tester.runAsync(() => image.toByteData(format: ui.ImageByteFormat.png));
    File('$_outDir/${name}_${lang}_${brightness == Brightness.light ? 'light' : 'dark'}$_scaleSuffix.png')
        .writeAsBytesSync(bytes!.buffer.asUint8List());
    image.dispose();
    // Drain any pending "slow load" timer so the test tears down cleanly.
    // _slow() schedules a fake-async Future.delayed(1200ms) at pumpWidget time,
    // so we must advance the fake clock (not real async) to fire it.
    if (mode == FakeMode.slow) {
      await tester.pump(const Duration(milliseconds: 1400));
      await tester.pump();
    }
    debugDisableShadows = true;
  }

  final onlyEnv = Platform.environment['ASSISTO_SHOT_ONLY'];
  final only = (onlyEnv == null || onlyEnv.isEmpty) ? null : onlyEnv.split(',').toSet();
  specs.forEach((name, spec) {
    if (only != null && !only.contains(name)) return;
    final langs = ['bn', 'en'];
    final brights = [Brightness.light, Brightness.dark];
    for (final lang in langs) {
      for (final b in brights) {
        if (!spec.full && !(lang == 'en' && b == Brightness.light) &&
            !(lang == 'bn' && b == Brightness.dark)) {
          continue; // variants: only en-light + bn-dark
        }
        testWidgets('shot $name $lang ${b.name}', (tester) async {
          await shoot(tester, name, lang, b, spec.build(lang), spec.mode);
        });
      }
    }
  });
}


/// remmeter: instant OEM facts for the delivery-check shot.
class _ShotOem implements OemGuideNative {
  const _ShotOem();
  @override
  Future<OemInfo?> info() async => const OemInfo(batteryOptIgnored: false);
  @override
  Future<OemOpen> available(String step) async => OemOpen.none;
  @override
  Future<OemOpen> open(String step) async => OemOpen.none;
}


/// sjlive: show all three Safe Journey cards in the gallery (the alarm and
/// train flags are the owner's to flip); restored when the shot is done.
class _SjFlags extends StatefulWidget {
  final Widget child;
  const _SjFlags({required this.child});
  @override
  State<_SjFlags> createState() => _SjFlagsState();
}

class _SjFlagsState extends State<_SjFlags> {
  Map<String, bool>? _was;
  @override
  void initState() {
    super.initState();
    _was = FeatureFlags.instance.debugOverride;
    FeatureFlags.instance.debugOverride = {
      ...?_was, 'dest_alarm': true, 'train_tracker': true};
  }

  @override
  void dispose() {
    FeatureFlags.instance.debugOverride = _was;
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => widget.child;
}


/// invdesign: the invoice designs switch on for the gallery shot only.
Future<Map<String, dynamic>> _invRestaurant(BuildContext _) async => fakeDesignInvoice('restaurant');

class _InvDesignFlags extends StatefulWidget {
  final Widget child;
  const _InvDesignFlags({required this.child});
  @override
  State<_InvDesignFlags> createState() => _InvDesignFlagsState();
}

class _InvDesignFlagsState extends State<_InvDesignFlags> {
  Map<String, bool>? _was;
  @override
  void initState() {
    super.initState();
    _was = FeatureFlags.instance.debugOverride;
    FeatureFlags.instance.debugOverride = {...?_was, 'invoice_designs': true};
  }

  @override
  void dispose() {
    FeatureFlags.instance.debugOverride = _was;
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => widget.child;
}

/// p3guides: one expanded e-namjari card (published fee table, sources,
/// last-checked date, 1 of 3 documents ticked).
class _P3gGuideCardShot extends StatefulWidget {
  const _P3gGuideCardShot();
  @override
  State<_P3gGuideCardShot> createState() => _P3gGuideCardShotState();
}

/// Behaves like GuideScreen: bookmark + ticks change the card, links tell
/// the user (no browser in tests), "What do I need?" opens the real sheet.
class _P3gGuideCardShotState extends State<_P3gGuideCardShot> {
  final Set<int> _ticked = {0};
  bool _saved = false;

  void _open(String url) => ScaffoldMessenger.of(context)
    ..clearSnackBars()
    ..showSnackBar(SnackBar(content: Text(url)));

  @override
  Widget build(BuildContext context) {
    final bn = Localizations.localeOf(context).languageCode == 'bn';
    final svc = GuideService.fromJson(p3gFakeEmutation(bn));
    return Scaffold(
      appBar: AppBar(title: Text(svc.name)),
      body: ListView(padding: const EdgeInsets.all(16), children: [
        GuideServiceCard(
          service: svc,
          bookmarked: _saved,
          onToggleBookmark: () => setState(() => _saved = !_saved),
          onOpenLink: _open,
          onWhatDoINeed: () => showGuideNeedSheet(context, svc, onOpenLink: _open),
          initiallyExpanded: true,
          checkedDocs: _ticked,
          onToggleDoc: (i) => setState(() {
            if (!_ticked.remove(i)) _ticked.add(i);
          }),
        ),
      ]),
    );
  }
}

/// p3guides: the Probashi Help / Student Timer / Official tabs, with the
/// official_corners switch on for the shot (restored afterwards).
class _P3gTabShot extends StatefulWidget {
  final String which;
  const _P3gTabShot({required this.which});
  @override
  State<_P3gTabShot> createState() => _P3gTabShotState();
}

class _P3gTabShotState extends State<_P3gTabShot> {
  Map<String, bool>? _was;
  @override
  void initState() {
    super.initState();
    _was = FeatureFlags.instance.debugOverride;
    FeatureFlags.instance.debugOverride = {...?_was, 'official_corners': true};
  }

  @override
  void dispose() {
    FeatureFlags.instance.debugOverride = _was;
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    String title;
    Widget body;
    switch (widget.which) {
      case 'help':
        title = tr.p3gTabHelp;
        body = const ProbashiHelpTab();
      case 'timer':
        title = tr.p3gTabTimer;
        body = const StudyTimerTab();
      default:
        title = tr.p3gTabOfficial;
        body = StudentOfficialTab(onSaved: () {});
    }
    return Scaffold(appBar: AppBar(title: Text(title)), body: body);
  }
}
// p3life: a date N days from today (gallery trip end for the documents tab)
String _p3lIso(int days) {
  final x = DateTime.now().add(Duration(days: days));
  return '${x.year.toString().padLeft(4, '0')}-${x.month.toString().padLeft(2, '0')}-${x.day.toString().padLeft(2, '0')}';
}

/// learnwire: Language Partner + learning certificate switches on for the
/// gallery shot only.
class _LwFlags extends StatefulWidget {
  final Widget child;
  const _LwFlags({required this.child});
  @override
  State<_LwFlags> createState() => _LwFlagsState();
}

class _LwFlagsState extends State<_LwFlags> {
  Map<String, bool>? _was;
  @override
  void initState() {
    super.initState();
    _was = FeatureFlags.instance.debugOverride;
    FeatureFlags.instance.debugOverride = {...?_was, 'language_packs': true, 'learning_certificate': true};
  }

  @override
  void dispose() {
    FeatureFlags.instance.debugOverride = _was;
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => widget.child;
}
// viewonce: a real 1x1 PNG for the view-once viewer shot
const _vo1Png =
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';


// ---------------------------------------------------------------- train-app
const _tr2Stations = [
  TrainSmsStation('o5', 'কুমিল্লা', 'Cumilla'),
  TrainSmsStation('o9', 'ভৈরব বাজার', 'Bhairab Bazar'),
];

class _Tr2Native extends TrainNative {
  @override
  Future<TrainCell?> servingCell() async =>
      const TrainCell(mcc: '470', mnc: '1', tac: 1234, cid: 56789, rat: 'lte');
}

/// train-app: gallery setup — flags on (owner-only until approved), no GPS,
/// the offline pack on the "phone" when [offline], a running share when
/// [sharing], and a sheet opened fully (no slide-in) when [sheet].
Widget _tr2(Widget child,
    {bool offline = false, bool sharing = false, Future<Object?> Function(BuildContext)? sheet}) {
  TrainNative.disabledForTests = true;
  TrainFgs.disabled = true;
  trainSheetsInstant = true;
  TrainNative.I = _Tr2Native();
  TrainOfflineStore.I = TrainOfflineStore(dir: Directory.systemTemp);
  if (offline) {
    TrainOfflineStore.I.debugSet(TrainOfflinePack.fromJson(trainOfflinePackJson(), savedAt: DateTime.now()));
  }
  final c = TrainShareController(useService: false, persist: false, position: () async => null);
  if (sharing) {
    c.value = const TrainShareState(shareId: 41, trainNo: '701', status: 'active', accepted: 23, rejected: 1);
  }
  TrainShareController.I = c;
  return _SjFlags(child: _Tr2Host(sheet: sheet, child: child));
}

/// mock-21 gallery: the fake /live answer for one as-of case while the shot
/// is on screen (set before the child loads, cleared when it goes).
class _AsOfCase extends StatefulWidget {
  const _AsOfCase(this.which, {required this.child});
  final String which;
  final Widget child;
  @override
  State<_AsOfCase> createState() => _AsOfCaseState();
}

class _AsOfCaseState extends State<_AsOfCase> {
  @override
  void initState() {
    super.initState();
    trainLiveAsOfCase = widget.which;
  }

  @override
  void dispose() {
    trainLiveAsOfCase = null;
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => widget.child;
}

class _Tr2Host extends StatefulWidget {
  const _Tr2Host({required this.child, this.sheet});
  final Widget child;
  final Future<Object?> Function(BuildContext)? sheet;
  @override
  State<_Tr2Host> createState() => _Tr2HostState();
}

class _Tr2HostState extends State<_Tr2Host> {
  final _key = GlobalKey();

  @override
  void initState() {
    super.initState();
    final open = widget.sheet;
    if (open != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        final ctx = _key.currentContext;
        if (ctx != null) open(ctx);
      });
    }
  }

  @override
  Widget build(BuildContext context) => KeyedSubtree(key: _key, child: widget.child);
}

/// train-app: the V2 timeline as on the train page (freshness chip + line),
/// shown from the top so the owner sees every state on one shot.
class _Tr2Timeline extends StatelessWidget {
  const _Tr2Timeline({required this.live});
  final bool live;
  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final line = trainLine701(DateTime.now(), live: live);
    return Scaffold(
      appBar: AppBar(title: Text(t.sjtLineTitle)),
      body: ListView(padding: const EdgeInsets.all(12), children: [
        Align(
            alignment: AlignmentDirectional.centerStart,
            child: TrainFreshChip(fresh: TrainFresh(live ? 'live' : 'timetable'))),
        const SizedBox(height: 12),
        TrainLineView(
            line: line,
            live: live,
            speedKmh: live ? 62 : null,
            riders: live ? 3 : 0,
            // as on the train page: a station tap opens the check-in sheet
            onStation: (st) => showTrainStationSheet(
                context, trainLineName(st, Localizations.localeOf(context).languageCode == 'bn'),
                alarm: false)),
      ]),
    );
  }
}

// gap-kidswatch: shows KidsWatchScreen with a live watch SOS, then turns the
// fake back to normal (no other shot sees the SOS)
class _KwSosShot extends StatefulWidget {
  const _KwSosShot();
  @override
  State<_KwSosShot> createState() => _KwSosShotState();
}

class _KwSosShotState extends State<_KwSosShot> {
  @override
  void initState() {
    fakeKwSosActive = true;
    super.initState();
  }

  @override
  void dispose() {
    fakeKwSosActive = false;
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => const KidsWatchScreen();
}


// itag-proof: a fake tag for the gallery (made-up address, no Bluetooth).
const _itagAddr = 'AA:BB:CC:DD:EE:01';

class _ShotItagPlatform implements ItagPlatform {
  _ShotItagPlatform(this.st);
  final ItagRadioState st;
  @override
  Future<ItagRadioState> state() async => st;
  @override
  Future<List<ItagFound>> scan({Duration duration = const Duration(seconds: 8)}) async =>
      const [ItagFound(_itagAddr, 'iTAG', -52, true)];
  @override
  Future<bool> connect(String address) async => st.radio == ItagRadio.ready;
  @override
  Future<bool> ring(String address, int level) async => true;
  @override
  Future<bool> linkLoss(String address, int level) async => true;
  @override
  Future<int?> battery(String address) async => 87;
  @override
  Future<void> disconnect(String address) async {}
  // the real app opens Bluetooth settings over this channel (ItagChannel.kt)
  @override
  Future<void> openSettings() async {
    try {
      await const MethodChannel('com.assisto/itag').invokeMethod<bool>('openSettings');
    } catch (_) {} // no native side in tests
  }
  @override
  Stream<ItagEvent> get events => const Stream.empty();
}

class _ShotItagStore extends ItagStore {
  _ShotItagStore(this.tags);
  final List<ItagTag> tags;
  @override
  Future<List<ItagTag>> load() async => tags;
  @override
  Future<void> save(List<ItagTag> tags) async {}
  @override
  Future<bool> buttonRingsPhone() async => true;
}

class _ShotItagSound implements itag_shot.DestAlarmSound {
  @override
  Future<bool> start({required bool sound, required bool vibrate}) async => true;
  @override
  Future<void> stop() async {}
  @override
  Future<bool> speak(String text, String lang) async => true;
  @override
  Future<bool> playClip(String path) async => true;
  @override
  Future<bool> vibrateOnce() async => true;
}

ItagController _itagCtl(String l,
    {bool tags = true, ItagRadioState radio = const ItagRadioState(ItagRadio.ready, 33)}) {
  final now = DateTime(2026, 11, 18, 9, 40).millisecondsSinceEpoch;
  return ItagController(
    platform: _ShotItagPlatform(radio),
    sound: _ShotItagSound(),
    store: _ShotItagStore(tags
        ? [
            ItagTag(_itagAddr, l == 'bn' ? 'চাবি' : 'Keys', now,
                battery: 87, batteryMs: now, lastSeen: ItagPlace(23.7808, 90.4130, now)),
          ]
        : const []),
    locate: () async => null,
  );
}

Widget _itagShot(String l,
    {bool tags = true,
    ItagRadioState radio = const ItagRadioState(ItagRadio.ready, 33),
    bool radioOff = false}) {
  final c = _itagCtl(l, tags: tags, radio: radio)
    ..watching = tags
    ..radioOff = radioOff;
  return ItagScreen(controller: c, locationAllowed: () async => true);
}


/// design-1214: the anti-theft engine answers "not running" for one shot.
bool galleryAntitheftRunning = true;

class _AtEngineOff extends StatefulWidget {
  final Widget child;
  const _AtEngineOff({required this.child});
  @override
  State<_AtEngineOff> createState() => _AtEngineOffState();
}

class _AtEngineOffState extends State<_AtEngineOff> {
  @override
  void initState() {
    super.initState();
    galleryAntitheftRunning = false;
  }

  @override
  void dispose() {
    galleryAntitheftRunning = true;
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => widget.child;
}
