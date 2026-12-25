// Reality audit — every flow, in the owner's priority order, in ONE app
// process (one APK build). Run by .github/workflows/reality.yml:
//
//   flutter drive --driver=test_driver/integration_test.dart \
//     --target=integration_test/reality_all_test.dart \
//     --dart-define=REALITY_API_BASE=http://10.0.2.2:8700
//
// Evidence: <external files>/reality/{results.json,shots/*.png} on the device
// (pulled by tools/reality/run_flows.sh) + the driver's response JSON.
// A single flow's failure is recorded (class C) and the next flow still runs.
import 'flows/antitheft_snatch_flow.dart'; // at100
import 'flows/billing_flow.dart';
import 'flows/budget_remittance_flow.dart';
import 'flows/city_flow.dart'; // gap-city
import 'flows/carecall_proof_flow.dart'; // gap-carecall
import 'flows/business_flow.dart';
import 'flows/camflows_flow.dart'; // camflows
import 'flows/cctv_alert_flow.dart'; // flag-cctv-e2e
import 'flows/phonecam_fgs_flow.dart'; // guardbox-play
import 'flows/bizq_flow.dart'; // qbiz
import 'flows/biz_assist_proof_flow.dart'; // bizasst (P2 #8)
import 'flows/crm_auto_proof_flow.dart'; // rows-15-17 (row 15)
import 'flows/ps_secretary_proof_flow.dart'; // rows-15-17 (row 17)
import 'flows/rel33_proof_flow.dart'; // rel-33-36-39 (row 33)
import 'flows/rel36_proof_flow.dart'; // rel-33-36-39 (row 36)
import 'flows/rel39_vault_proof_flow.dart'; // rel-33-36-39 (row 39)
import 'flows/crm100_flow.dart'; // crm100
import 'flows/circle_chat_flow.dart'; // circle-chat
import 'flows/circle_real_call_flow.dart';
import 'flows/circle_screenshare_flow.dart'; // circle-screenshare
import 'flows/group_call_flow.dart'; // group-calls
import 'flows/calls_two_emu_flow.dart'; // calls-2emu
import 'flows/docs_voice_settings_flow.dart';
import 'flows/e2e_proof_flows.dart'; // e2eproof
import 'flows/offline_first_flow.dart'; // offline1st
import 'flows/family_alerts_flow.dart';
import 'flows/flagproof_flow.dart'; // flagproof
import 'flows/mess_v2_flow.dart'; // messv2
import 'flows/family_circle_flow.dart';
import 'flows/family_v3_flow.dart'; // fcscreen
import 'flows/family_ledger_flow.dart'; // famledger
import 'flows/home_flow.dart';
import 'flows/my_circle_add_flow.dart';
import 'flows/invite_join_flow.dart'; // invite-join
import 'flows/my_circle_ticks_flow.dart';
import 'flows/onboarding_flow.dart';
import 'flows/personal_flow.dart';
import 'flows/quranblood_flow.dart'; // gap-quranblood
import 'flows/remmeter_flow.dart';
import 'flows/recovery_flow.dart'; // gap-recovery
import 'flows/safe_journey_flow.dart';
import 'flows/sos_journey_flow.dart'; // qjourney
import 'flows/journey_v2_flow.dart'; // qjourney
import 'flows/kidswatch_flow.dart'; // gap-kidswatch
import 'flows/itag_flow.dart'; // itag-proof
import 'flows/sj_proof_flow.dart'; // sjproof
import 'flows/antitheft_e2e_flow.dart'; // antitheft-e2e
import 'flows/antitheft_nine_flow.dart'; // antitheft-nine
import 'flows/antitheft_battery_flow.dart'; // antitheft-nine
import 'flows/train_proof_flow.dart'; // train-e2e
import 'flows/pay_proof_flow.dart'; // plans-credits
import 'flows/sweep_flow.dart';
import 'flows/vehicle_st906_flow.dart'; // vehicle-e2e
import 'flows/vehicle_gt06_flow.dart'; // vehicle-e2e2
import 'flows/save_sweep_flow.dart'; // savesweep
import 'flows/lp_teach_flow.dart'; // lpteach
import 'flows/lp_flow.dart'; // gap-lp
import 'flows/ai_reply_flow.dart'; // ai-reply-core
import 'flows/ledger_proof_flow.dart'; // proof-ledger
import 'flows/nearby_city_flow.dart'; // gap-nearby
import 'flows/homefeed_flow.dart'; // homefeed
import 'flows/home_slownet_flow.dart'; // home-slownet
import 'flows/safe_plans_flow.dart'; // e2e-49-31 (row 49)
import 'flows/quran_proof_flow.dart'; // e2e-49-31 (row 31)
import 'flows/agent_core_flow.dart'; // e2e-16-20 (row 16)
import 'flows/voice_actions_flow.dart'; // e2e-16-20 (row 20)
import 'flows/photo_studio_proof_flow.dart'; // e2e-22-37 (row 22)
import 'flows/food_calories_proof_flow.dart'; // e2e-22-37 (row 37)
import 'flows/ride_food_proof_flow.dart'; // e2e-17-43 (row 43)
import 'flows/wedding_rsvp_proof_flow.dart'; // e2e-42-44 (row 42)
import 'flows/farmer_proof_flow.dart'; // e2e-42-44 (row 44)
import 'flows/job_hunter_proof_flow.dart'; // e2e-27-34 (row 27)
import 'flows/cv_mock_proof_flow.dart'; // e2e-28-29 (rows 28, 29)
import 'flows/mkt_market_proof_flow.dart'; // e2e-23-24 (rows 23, 24)
import 'flows/learn_cert_proof_flow.dart'; // e2e-47-32 (row 32)
import 'flows/admin_feed_proof_flow.dart'; // e2e-51-38 (rows 51 + 38)
import 'flows/nominee_row60_flow.dart'; // e2e-60 (row 60)
import 'flows/meeting_row60_flow.dart'; // meet05 (row 60, mockup 05)
import 'flows/remote_row60_flow.dart'; // remote support (row 60, mockup 04)
import 'flows/wake_ads_proof_flow.dart'; // e2e-19-54 (rows 19, 54)
import 'flows/unseen_world_proof_flow.dart'; // e2e-27-34 (row 34)
import 'flows/circle_extras_flow.dart'; // circle-extras + e2e-48-50 (rows 48, 50)
import 'flows/linkchan_two_emu_flow.dart'; // linkchan (rows 50, 48 on two emulators)
import 'flows/rows_18_59_proof_flow.dart'; // rows-18-59 (row 18 callmoney, row 59 kid audio)
import 'flows/rel_40_46_55_proof_flow.dart'; // rel-40-46-55 (rows 40, 46, 55 reliability)
import 'flows/priv_rows_proof_flow.dart'; // priv-16-21-26-30 (rows 16/21/26 privacy, 26/30 reliability)
import 'support/harness.dart';

void main() {
  Harness.I.init();
  const only = String.fromEnvironment('REALITY_ONLY'); // e.g. "home,personal"
  bool on(String g) => only.isEmpty || only.split(',').contains(g);
  if (on('start')) registerOnboardingFlows();
  if (on('home')) registerHomeFlows();
  if (on('personal')) registerPersonalFlows();
  if (on('personal')) registerRemMeterFlows(); // remmeter
  if (on('personal') || on('city')) registerCityFlows(); // gap-city (City Service, CI sample data)
  if (on('personal')) registerBudgetRemittanceFlows(); // budrem (flag allow-listed for A by the seed)
  if (on('personal') || on('billing')) registerBillingFlows(); // billapp
  if (on('family')) registerSosNumbersFlows(); // sos-numbers: first after sign-in
  if (on('family')) registerFamilyCircleFlows();
  if (on('family')) registerSafeJourneyFlows(); // journey100
  if (on('family')) registerFamilyAlertsFlows(); // family100
  if (on('family')) registerFamilyV3Flows(); // fcscreen
  // famledger: shared family ledger, two accounts + a non-member (also opt-in alone: only=famledger)
  if (on('family') || only.split(',').contains('famledger')) registerFamLedgerFlows();
  if (on('family') || on('mess')) registerMessV2Flows(); // messv2
  if (on('family')) registerSosJourneyFlows(); // qjourney
  if (on('family')) registerJourneyV2Flows(); // qjourney
  if (on('family')) registerAntiTheftSnatchFlows(); // at100: two-phone snatch proof
  // rt2: My Circle is its own CI group (its own runner + emulator), so a
  // device death in the long family+circle run can no longer cost both.
  if (on('circle')) registerMyCircleAddFlows(); // m3-circle
  if (on('circle')) registerInviteJoinFlows(); // invite-join
  if (on('circle')) registerMyCircleTicksFlows(); // c3-msg
  if (on('circle') || on('calls')) registerCircleRealCallFlows(); // c2-calls
  if (on('circle') || on('calls') || on('screenshare')) registerCircleScreenShareFlows(); // circle-screenshare
  if (on('circle') || on('calls')) registerGroupCallFlows(); // group-calls: 3-way proof
  // circle-chat: My Circle chat end-to-end proof (4 accounts, airplane-mode
  // cuts, 20 MB media) -> opt-in group 'chat' only (reality.yml only=chat)
  if (only.split(',').contains('chat')) registerCircleChatFlows();
  if (on('business')) registerBusinessFlows();
  if (on('business')) registerCrm100Flows(); // crm100
  if (on('business')) registerBizQualityFlows(); // qbiz
  if (on('docs')) registerDocsVoiceSettingsFlows();
  if (on('lp')) registerLpFlows(); // gap-lp: Language Partner (seed allow-lists A + lp_seed)
  if (on('lp')) registerLpTeachFlows(); // lpteach: German course path + lesson card (row 30)
  // savesweep: per-form fill -> Save -> reopen -> still there (group 'save')
  if (on('save')) registerSaveSweepFlows();
  // flagproof: hidden features' two-account proofs (group 'flagproof')
  if (on('flagproof')) registerFlagproofFlows();
  if (on('quranblood')) registerQuranBloodFlows(); // gap-quranblood
  // gap-nearby: Nearby + City proof (real GPS moves, airplane mode) -> opt-in group 'nearbycity'
  if (only.split(',').contains('nearbycity')) registerNearbyCityFlows();
  if (on('sweep')) registerSweepFlow();
  // homefeed: Today facts (dated, outage honest, offline copy < 1 s) — opt-in group 'homefeed'
  if (only.split(',').contains('homefeed')) registerHomefeedFlows();
  // home-slownet: Home on 2G / packet loss / black-holed / no network (row 5)
  // -> opt-in (e2e.yml start+homenet: the host shapes the network)
  if (only.split(',').contains('homenet')) registerHomeSlownetFlows();
  // circle-extras / e2e-48-50: channels, view-once, linked phones, key restore
  // (rows 48 + 50) -> opt-in (reality.yml 'cx' / e2e.yml start+chanlink)
  if (only.split(',').contains('cx') || only.split(',').contains('chanlink')) {
    registerCircleExtrasFlows();
  }
  // linkchan: rows 50 + 48 on TWO emulators (linkchan2emu.yml): A = 'lk2'
  // (the commander), B = 'lk2peer' (a fresh install driven by A's commands)
  if (only.split(',').contains('lk2')) {
    registerLinkChanTwoEmuFlows();
    registerLinkChanQuitFlow();
  }
  if (only.split(',').contains('lk2peer')) registerLinkChanPeerFlow();
  // e2eproof: the 8 proof flows need settings_e2eproof's fakes -> opt-in only (e2e.yml)
  if (only.split(',').contains('e2e')) registerE2eProofFlows();
  // aichat-nine: the AI chat proof flows alone (e2e.yml group=start+aichat)
  if (only.split(',').contains('aichat') && !only.split(',').contains('e2e')) {
    registerAichatProofFlows();
    registerKhataExpenseFlow(); // aichat-reliab: e2e7 (chat expense confirm card)
  }
  // camflows: CCTV brand clouds need settings_e2eproof + the vendor sim -> opt-in (camflows.yml)
  if (only.split(',').contains('camflows')) registerCamflowsFlows();
  // flag-cctv-e2e: CCTV alert -> action (same fakes as camflows) -> opt-in (camflows.yml only=start,cctv)
  if (only.split(',').contains('cctv')) registerCctvAlertFlows();
  // guardbox-play: phone camera + camera FGS (emulated camera + sidecar) -> opt-in (guardbox-fgs.yml)
  if (only.split(',').contains('pcfgs')) registerPhonecamFgsFlows();
  // sjproof: Safe Journey V2 proof needs settings_e2eproof's sj-sim + fakes -> opt-in (e2e.yml start+sjproof)
  if (only.split(',').contains('sjproof')) registerSjProofFlows();
  // train-e2e: Train Tracker E2E needs settings_e2eproof's train-sim + Redis -> opt-in (train-e2e.yml)
  if (only.split(',').contains('trainproof')) registerTrainProofFlows();
  // ai-reply-core: My Circle AI reply needs the e2e fake AI + flag -> opt-in (REALITY_ONLY=aireply)
  if (only.split(',').contains('aireply')) registerAiReplyFlows();
  // antitheft-e2e: native engine + sensor traces + secure lock + SIM hook
  // (debug build only) -> opt-in (e2e.yml start+atproof)
  if (only.split(',').contains('atproof')) registerAntiTheftE2eFlows();
  // antitheft-nine: thief photo, remote alarm/lock in Doze, alert p95 (e2e.yml
  // start+atnine, google_apis + emulated front camera) and the battery hour
  if (only.split(',').contains('atnine')) registerAntiTheftNineFlows();
  if (only.split(',').contains('atbattery')) registerAntiTheftBatteryFlow();
  // gap-kidswatch: kids watch + a simulated watch over TCP (tracker :5023) -> opt-in (reality.yml only=kidswatch)
  if (only.split(',').contains('kidswatch')) registerKidsWatchFlows();
  // calls-2emu: needs the SECOND emulator running the call peer + the control
  // channel (calls2emu.yml / tools/calls2emu/run.sh) -> opt-in only
  if (only.split(',').contains('calls2emu')) registerCallsTwoEmuFlows();
  if (only.split(',').contains('calls2emu')) registerCallsQualityFlows(); // calls-quality
  if (only.split(',').contains('calls2emu')) registerGroupCallsTwoEmuFlows(); // group-calls
  // gap-carecall: Care Call main path (needs settings_e2eproof's tick + outbox) -> opt-in (e2e.yml start+carecall)
  if (only.split(',').contains('carecall')) registerCareCallProofFlows();
  // gap-recovery: lost phone -> email code -> keys back; needs settings_e2eproof
  // + E2E_FAKE_EMAIL=1 (captured mail) -> opt-in only (e2e.yml group=start+recovery)
  if (only.split(',').contains('recovery')) registerRecoveryFlows();
  // plans-credits: plans & credits proof needs settings_e2eproof's fake gateway -> opt-in (e2e.yml start+payproof)
  if (only.split(',').contains('payproof')) registerPayProofFlows();
  // vehicle-e2e: simulated ST-906 over TCP (tracker :5023) -> opt-in (reality.yml only=vehicle)
  if (only.split(',').contains('vehicle')) registerVehicleSt906Flows();
  // itag-proof: Bluetooth iTag with a fake tag behind the platform channel -> opt-in (reality.yml only=itag)
  if (only.split(',').contains('itag')) registerItagFlows();
  // e2e-49-31: safety plans + two guardians (row 49) and Quran / Noorani /
  // Ramadan (row 31) -> opt-in (e2e.yml start+safeplans / start+quranproof)
  if (only.split(',').contains('safeplans')) registerSafePlansFlows();
  if (only.split(',').contains('quranproof')) registerQuranProofFlows();
  // e2e-16-20: Agent Core (row 16) + voice & text actions (row 20) -> opt-in
  // (e2e.yml start+agentvoice)
  if (only.split(',').contains('agentvoice')) {
    registerAgentCoreFlows();
    registerVoiceActionFlows();
    registerVoiceGuardFlows(); // voice-actions 22 Dec: va6 wrong-action guards
  }
  // e2e-22-37: Photo Studio (row 22) + food photo -> calories (row 37) ->
  // opt-in (e2e.yml start+photofood)
  if (only.split(',').contains('photofood')) {
    registerPhotoStudioProofFlows();
    registerFoodCaloriesProofFlows();
  }
  // e2e-17-43: ride & food (row 43) -> opt-in (e2e.yml start+ridefood)
  if (only.split(',').contains('ridefood')) registerRideFoodProofFlows();
  // e2e-42-44: wedding & events + guest RSVP (row 42) + farmer mode (row 44)
  // -> opt-in (e2e.yml start+wedfarm)
  if (only.split(',').contains('wedfarm')) {
    registerWeddingRsvpProofFlows();
    registerFarmerProofFlows();
  }
  // e2e-27-34: Job Hunter (row 27) + Unseen World travel discovery (row 34)
  // -> opt-in (e2e.yml start+jobtravel)
  if (only.split(',').contains('jobtravel')) {
    registerJobHunterProofFlows();
    registerUnseenWorldProofFlows();
  }
  // e2e-28-29: CV builder (row 28) + mock interview (row 29) -> opt-in
  // (e2e.yml start+cvmock)
  if (only.split(',').contains('cvmock')) registerCvMockProofFlows();
  // e2e-23-24: marketing engine (row 23) + Assisto Market (row 24) -> opt-in
  // (e2e.yml start+mktmarket)
  if (only.split(',').contains('mktmarket')) registerMktMarketProofFlows();
  // bizasst (P2 #8): business assistant — AI sales replies, COD, booking bot
  // (rows 14/15/25/26) -> opt-in (e2e.yml start+bizasst)
  if (only.split(',').contains('bizasst')) registerBizAssistProofFlows();
  // rows-15-17: CRM + CRM automation (row 15) + Personal secretary (row 17)
  // -> opt-in (e2e.yml start+crmsec)
  if (only.split(',').contains('crmsec')) {
    registerCrmAutoProofFlows();
    registerPsSecretaryProofFlows();
  }
  // rel-33-36-39: reliability of rows 33 (Budget & Remittance / Probashi),
  // 36 (tasks / estimator / planner), 39 (Document vault) -> opt-in
  // (e2e.yml start+relrows, seed_rel_rows)
  if (only.split(',').contains('relrows')) {
    registerRel33ProofFlows();
    registerRel36ProofFlows();
    registerRel39VaultProofFlows();
  }
  // e2e-47-32: learning certificate (row 32) -> opt-in (e2e.yml start+learncert)
  if (only.split(',').contains('learncert')) registerLearnCertProofFlows();
  // e2e-51-38: Owner Admin all pages (row 51) + home Today feed (row 38) -> opt-in
  // (e2e.yml start+adminfeed)
  if (only.split(',').contains('adminfeed')) registerAdminFeedProofFlows();
  // e2e-60: digital inheritance / nominee access (row 60) -> opt-in (e2e.yml start+row60)
  if (only.split(',').contains('row60')) registerNomineeRow60Flows();
  if (only.split(',').contains('row60')) registerMeetingRow60Flows(); // meet05
  if (only.split(',').contains('row60')) registerRemoteRow60Flows(); // remote support
  // e2e-19-54: Hey Assisto wake word (row 19) + ads/consent (row 54) -> opt-in
  // (e2e.yml start+wakeads)
  if (only.split(',').contains('wakeads')) registerWakeAdsProofFlows();
  // rows-18-59: money from notifications + after-call note on the REAL listener
  // (modem SMS, SIM call, shade taps; google_apis for the SMS app) and the
  // child's emergency audio on the child's phone -> opt-in (e2e.yml
  // start+callmoney / start+kidaudio, seed_rows_18_59)
  if (only.split(',').contains('callmoney')) registerCallMoneyProofFlows();
  if (only.split(',').contains('kidaudio')) registerKidAudioProofFlows();
  // rel-40-46-55: reliability of the Service guide + Student corner (row 40),
  // Blood donor (row 46) and app start (row 55) -> opt-in (e2e.yml
  // start+bloodguide, seed_rel_40_46_55)
  if (only.split(',').contains('bloodguide')) registerRel404655Flows();
  // priv-16-21-26-30: privacy of Agent Core (16), Care Call (21), booking
  // bot (26) + reliability of booking (26) and the language companion (30)
  // -> opt-in (e2e.yml start+privrows, seed_priv_rows)
  if (only.split(',').contains('privrows')) registerPrivRowsFlows();
  if (only.split(',').contains('vehicle')) registerVehicleGt06Flows(); // vehicle-e2e2: Concox GT06N binary
  // offline1st: the offline proof (real airplane mode) — nightly with the
  // e2e proof flows, or alone with REALITY_ONLY=offline (e2e.yml input)
  // proof-ledger: offline khata / cashbox / mess across a REAL app kill +
  // mess month close + invoice papers — opt-in group 'ledger' only (two
  // drives, tools/reality/run_flows.sh)
  if (only.split(',').contains('ledger')) registerLedgerProofFlows();
  if (only.split(',').contains('e2e') || only.split(',').contains('offline')) {
    registerOfflineFirstFlows();
  }
}
