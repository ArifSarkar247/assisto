// ads-nine (REMAINING_WORK P2 #4): THE never-list guard that ad_placements.dart
// refers to. Real assertions against the actual ad gating code:
//
//  1. NO ad of any kind on SOS, safety, calls, child, Quran, blood donor,
//     Family Care and payment screens:
//       a. static — no source file of those features reaches an ad API
//          (three owner-approved, named exceptions, each checked);
//       b. static — every screen of those features holds AdBlockContext
//          (AdBlockedState), which stops EVERY ad (SDK init, request,
//          app-open, interstitial, rewarded, banner, native) while it is open,
//          even if the owner switched that registry spot on;
//       c. rules — every surface refuses every key of those features for a
//          Free user with every server switch on.
//  2. Zero ads for paid plans and for child (minor) accounts.
//  3. The owner / tester accounts (server `test_ads_only`) only ever get
//     Google's TEST units, also in a release build.
//  4. Location: the ads SDK is never given a location — the ONE AdRequest is
//     built in admob_sdk.dart with no location / keyword / content data, and
//     nothing in lib/ads/ touches a location API.
import 'dart:io';

import 'package:assisto/ads/ad_control.dart';
import 'package:assisto/ads/ad_placements.dart';
import 'package:assisto/ads/ad_rules.dart';
import 'package:assisto/calls/call_controller.dart' show CallEndReason;
import 'package:assisto/calls/call_rating.dart' show afterCallAdAllowed, afterCallNoAdOrigins;
import 'package:assisto/safety/ad_block_context.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

/// Screen keys per never-category (the names a slot / placement would use).
const neverKeys = <String, List<String>>{
  'sos': ['sos', 'voice_sos', 'journey_sos', 'sos_alarm', 'sos_sender', 'sos_triggers',
      'emergency', 'emergency_hub', 'fall_detect', 'fall_check'],
  'safety': ['safety', 'safe_journey', 'journey_live', 'journey_start', 'journey_watch',
      'journey_settings', 'journey_map_pick', 'lost_stolen', 'my_lost_phone',
      'lost_phone_check', 'antitheft', 'phone_safety', 'lost_mode', 'destination_alarm',
      'missing_hub', 'missing_detail'],
  'calls': ['circle_call', 'incoming_call', 'in_call', 'call_history', 'circle_calls',
      'care_call', 'carecall_ring', 'cctv_alarm_call', 'chats_calls'],
  'child': ['child', 'child_accounts', 'kids_watch', 'kid_audio', 'school_mode_child',
      'kids_places', 'kid_school', 'sj_child_school', 'guardian_journey',
      'circle_guardians', 'guardian_request'],
  'quran': ['quran', 'quran_reader', 'quran_learn', 'quran_lesson', 'quran_learn_about',
      'ayah_view', 'quran_shikhi', 'shikhi'],
  'blood': ['blood_donor', 'blood_panel', 'blood_hub', 'blood_setup', 'blood_request',
      'blood_request_form', 'blood_thread', 'blood_threads', 'blood_banks',
      'blood_saved', 'blood_verify'],
  'family_care': ['family_care', 'family', 'family_v3', 'family_alerts', 'famcare',
      'elder_watch', 'elderly_home', 'elder_setup', 'elder_join', 'are_you_ok',
      'care_call_new', 'probashi_family'],
  'payment': ['payment', 'checkout', 'plans', 'topup', 'top_up', 'billing', 'purchase',
      'payment_ladder', 'credits_topup', 'business_plans', 'subscription', 'plans_v2'],
};

/// Every screen of those features -> its file. Each must hold the context.
const heldScreens = <String, String>{
  // SOS / emergency
  'EmergencyScreen': 'lib/screens/emergency_screen.dart',
  'EmergencyHubScreen': 'lib/screens/emergency_hub_screen.dart',
  'VoiceSosScreen': 'lib/screens/voice_sos_screen.dart',
  'SosAlarmScreen': 'lib/family_sos/sos_alarm_screen.dart',
  'SosSenderScreen': 'lib/family_sos/sos_sender_screen.dart',
  'SosTriggersScreen': 'lib/screens/sos_triggers_screen.dart',
  'FallDetectScreen': 'lib/screens/fall_detect_screen.dart',
  'FallCheckScreen': 'lib/screens/fall_detect_screen.dart',
  // safety
  'SafetyScreen': 'lib/screens/safety_screen.dart',
  'SafeJourneyHubScreen': 'lib/screens/safe_journey/sj_hub_screen.dart',
  'SjShareScreen': 'lib/screens/safe_journey/sj_share_screen.dart',
  'SjPrivateAskScreen': 'lib/screens/safe_journey/sj_private_ask_screen.dart',
  'JourneyLiveScreen': 'lib/screens/journey_live_screen.dart',
  'JourneyStartScreen': 'lib/screens/journey_start_screen.dart',
  'JourneySettingsScreen': 'lib/screens/journey_settings_screen.dart',
  'JourneyMapPickScreen': 'lib/screens/journey_map_pick_screen.dart',
  'JourneySosScreen': 'lib/screens/journey_sos_screen.dart',
  'JourneyWatchScreen': 'lib/screens/journey_watch_screen.dart',
  'LostStolenScreen': 'lib/screens/lost_stolen_screen.dart',
  'MyLostPhoneScreen': 'lib/screens/my_lost_phone_screen.dart',
  'LostPhoneCheckScreen': 'lib/screens/lost_phone_check_screen.dart',
  'PhoneSafetyScreen': 'lib/screens/phone_safety_screen.dart',
  'MissingHubScreen': 'lib/screens/missing/missing_hub_screen.dart',
  'MissingDetailScreen': 'lib/screens/missing/missing_detail_screen.dart',
  'MissingPostScreen': 'lib/screens/missing/missing_post_screen.dart',
  'MissingOptinScreen': 'lib/screens/missing/missing_optin_screen.dart',
  'MissingThreadScreen': 'lib/screens/missing/missing_thread_screen.dart',
  // calls
  'IncomingCallScreen': 'lib/push/incoming_call_screen.dart',
  'CircleCallScreen': 'lib/screens/circle_call_screen.dart',
  'CareCallScreen': 'lib/carecall/carecall_screen.dart',
  'CareCallNewScreen': 'lib/carecall/carecall_new_screen.dart',
  'CareCallRingScreen': 'lib/carecall/carecall_ring_screen.dart',
  'CctvAlarmCallScreen': 'lib/screens/watchman/cctv_alarm_call_screen.dart',
  // child
  'KidsWatchScreen': 'lib/screens/kids_watch/kids_watch_screen.dart',
  'SchoolModeChildScreen': 'lib/screens/kids_watch/school_mode_child_screen.dart',
  'KidAudioScreen': 'lib/screens/kid_audio/kid_audio_screen.dart',
  'KidsPlacesScreen': 'lib/screens/safe_journey/kids_corner.dart',
  'KidSchoolScreen': 'lib/screens/kid_school_screen.dart',
  '_ChildDetailScreen': 'lib/screens/kid_school_screen.dart',
  'SjChildSchoolScreen': 'lib/screens/safe_journey/sj_child_school_screen.dart',
  'GuardianJourneyScreen': 'lib/screens/guardian_journey_screen.dart',
  'CircleGuardiansScreen': 'lib/screens/circle_guardians_screen.dart',
  'GuardianRequestScreen': 'lib/screens/guardian_request_screen.dart',
  // Quran
  'QuranScreen': 'lib/screens/quran_screen.dart',
  'QuranReaderScreen': 'lib/screens/quran_screen.dart',
  'AyahViewScreen': 'lib/quran/ayah_view_screen.dart',
  'QuranLearnScreen': 'lib/quran_learn/quran_learn_screen.dart',
  'QuranLessonScreen': 'lib/quran_learn/quran_learn_screen.dart',
  'QuranLearnAboutScreen': 'lib/quran_learn/quran_learn_screen.dart',
  // blood donor
  'BloodHubScreen': 'lib/screens/blood/blood_hub_screen.dart',
  'BloodDonorSetupScreen': 'lib/screens/blood/blood_donor_setup_screen.dart',
  'BloodRequestDetailScreen': 'lib/screens/blood/blood_request_detail_screen.dart',
  'BloodRequestFormScreen': 'lib/screens/blood/blood_request_form_screen.dart',
  'BloodBanksScreen': 'lib/screens/blood/blood_banks_screen.dart',
  'BloodThreadScreen': 'lib/screens/blood/blood_thread_screen.dart',
  'BloodThreadsScreen': 'lib/screens/blood/blood_threads_screen.dart',
  'BloodVerifyScreen': 'lib/screens/blood/blood_verify_screen.dart',
  'BloodSavedScreen': 'lib/screens/blood/blood_saved_screen.dart',
  // Family Care (incl. elder easy home)
  'FamilyScreen': 'lib/screens/family_screen.dart',
  'FamilyV3Screen': 'lib/family_v3/family_v3_screen.dart',
  'FamilyAlertsScreen': 'lib/screens/family_alerts_screen.dart',
  'FcBrainSettingsScreen': 'lib/family_v3/brain/fc_brain_settings_screen.dart',
  'ElderWatchScreen': 'lib/eldercare/elder_watch_screen.dart',
  'ElderSetupScreen': 'lib/eldercare/elder_setup_screen.dart',
  'ElderJoinScreen': 'lib/eldercare/elder_join_screen.dart',
  'AreYouOkScreen': 'lib/eldercare/are_you_ok_screen.dart',
  'ElderlyHomeScreen': 'lib/screens/elderly_home_screen.dart',
  'ProbashiFamilyScreen': 'lib/screens/probashi/probashi_family_screen.dart',
};

/// Directories whose EVERY `...Screen extends StatefulWidget` must hold it
/// (a new screen there fails this test until it does).
const heldDirs = [
  'lib/quran/', 'lib/quran_learn/', 'lib/screens/blood/', 'lib/eldercare/',
  'lib/carecall/', 'lib/family_sos/', 'lib/family_v3/', 'lib/screens/kids_watch/',
  'lib/screens/kid_audio/', 'lib/screens/missing/', 'lib/screens/safe_journey/',
];

/// Source files of the never-list features (directories + file names).
final _protectedDir = RegExp(r'^lib/(quran|quran_learn|family_sos|family_v3|eldercare|'
    r'carecall|calls|payments|plans_v2|billing|screens/safe_journey|screens/kids_watch|'
    r'screens/kid_audio|screens/blood|screens/missing)/');
final _protectedName = RegExp(r'(sos|emergency|quran|blood|famcare|family|elder|care_?call|'
    r'journey|kid|child|school_mode|guardian|payment|checkout|plans|topup|billing|purchase|'
    r'lost_stolen|lost_phone|fall_detect|incoming_call|circle_call|safety_screen)[^/]*\.dart$');

/// Anything that loads / shows / places an ad.
final _adApi = RegExp(r"import\s+'[^']*\bads/[^']*'|package:google_mobile_ads|"
    r'AdBannerSlot\(|AdSpotCard\(|AdMomentOnShow\(|AdExit\.|RewardedAdSheet|showRewarded|'
    r'showInterstitial|HeroAd\b|SponsorCard|AdsService\.instance|AdmobSdk\.');

/// The owner-approved exceptions, each with the ONLY ad reference allowed.
const _allowed = <String, String>{
  // app-open SUPPRESSION on a call entry (it prevents an ad, never shows one)
  'lib/calls/call_launch.dart': "import '../ads/app_open_gate.dart' show AppEntry;",
  // owner ads order 10 Nov part D: the after-call review card (native) after a
  // normal >= 10 s My Circle call — never after SOS / emergency / Care Call
  // (afterCallAdAllowed, tested below)
  'lib/screens/circle_call_screen.dart': "import '../ads/after_call_ad.dart'",
  // owner part D: AI-chat "credits ran out" sheet — the user-chosen rewarded
  // "watch to earn" (not a payment screen; no ad on the purchase path)
  'lib/payments/credits_out_sheet.dart': "import '../ads/ads_service.dart';",
};

List<File> _dart() => Directory('lib')
    .listSync(recursive: true)
    .whereType<File>()
    .where((f) => f.path.endsWith('.dart'))
    .toList();

String _p(File f) => f.path.replaceAll('\\', '/');

AdConfig _free({Map<String, dynamic> extra = const {}, bool control = false}) {
  final every = [for (final k in neverKeys.values) ...k];
  return AdConfig.fromJson({
    'plan': 'free',
    'paid': false,
    'ads_enabled': true,
    'real_ids': true,
    'app_id': AdIds.ownerAppId,
    'units': {
      'app_open': 'ca-app-pub-2506398550427515/1',
      'rewarded': 'ca-app-pub-2506398550427515/2',
      'banner': 'ca-app-pub-2506398550427515/3',
      'interstitial': 'ca-app-pub-2506398550427515/4',
      'native': 'ca-app-pub-2506398550427515/5',
    },
    'placements': {'app_open': true, 'native_home': true, 'banner': true,
        'interstitial': true, 'rewarded': true},
    'app_open_enabled': true,
    'rewarded_enabled': true,
    'appopen_daily_cap': 6,
    'interstitial_daily_cap': 6,
    // a careless (or hostile) server lists every never key everywhere
    'banner_screens': [...every, 'dictionary'],
    'interstitial_moments': [...every, 'photo_after_save'],
    if (control)
      'control': {
        'placements': {
          for (final s in AdControl.spots) s.key: {'on': true, 'type': s.defaultTypeId},
        },
      },
    ...extra,
  });
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('1a. static: never-list feature code reaches no ad API', () {
    test('protected files found (the scan is real)', () {
      final prot = _dart().where((f) =>
          _protectedDir.hasMatch(_p(f)) || _protectedName.hasMatch(_p(f).split('/').last));
      expect(prot.length, greaterThan(150));
      for (final must in [
        'lib/screens/quran_screen.dart', 'lib/screens/blood/blood_hub_screen.dart',
        'lib/family_sos/sos_alarm_screen.dart', 'lib/eldercare/elder_watch_screen.dart',
        'lib/screens/circle_call_screen.dart', 'lib/screens/kid_school_screen.dart',
      ]) {
        expect(prot.map(_p), contains(must));
      }
    });

    test('no ad API outside the three named exceptions', () {
      final bad = <String>[];
      for (final f in _dart()) {
        final path = _p(f);
        if (path.startsWith('lib/ads/') || path.startsWith('lib/l10n/')) continue;
        if (!_protectedDir.hasMatch(path) && !_protectedName.hasMatch(path.split('/').last)) {
          continue;
        }
        final src = f.readAsStringSync();
        final hits = _adApi.allMatches(src).map((m) => m.group(0)!).toSet();
        if (hits.isEmpty) continue;
        final ok = _allowed[path];
        if (ok == null) {
          bad.add('$path: $hits');
          continue;
        }
        // the exception may use only what it is allowed for
        expect(src, contains(ok), reason: path);
      }
      expect(bad, isEmpty, reason: 'ad API in a never-list feature:\n${bad.join('\n')}');
    });

    test('the exceptions stay narrow', () {
      final call = File('lib/screens/circle_call_screen.dart').readAsStringSync();
      expect(call, contains('afterCallAdAllowed('));
      final launch = File('lib/calls/call_launch.dart').readAsStringSync();
      expect(_adApi.allMatches(launch).length, 1);
      final sheet = File('lib/payments/credits_out_sheet.dart').readAsStringSync();
      // never the banner / interstitial / native APIs, only the rewarded sheet
      for (final no in ['AdBannerSlot(', 'AdSpotCard(', 'showInterstitial', 'AdExit.']) {
        expect(sheet, isNot(contains(no)), reason: no);
      }
    });

    test('package:google_mobile_ads only in lib/ads/ (+ the Photo Studio bridge)', () {
      final bad = [
        for (final f in _dart())
          if (!_p(f).startsWith('lib/ads/') &&
              f.readAsStringSync().contains('package:google_mobile_ads'))
            _p(f),
      ];
      // Photo Studio's rewarded / interstitial bridge (a normal, Free-only
      // owner part D spot). Any other file importing the SDK fails here.
      expect(bad, ['lib/photo_studio/admob_photo_bridge.dart']);
    });
  });

  group('1b. static: every never-list screen holds AdBlockContext', () {
    for (final e in heldScreens.entries) {
      test(e.key, () {
        final src = File(e.value).readAsStringSync();
        final re = RegExp('extends State<${e.key}>\\s*with[^{]*AdBlockedState<${e.key}>');
        expect(re.hasMatch(src), isTrue, reason: '${e.value}: ${e.key} must hold AdBlockedState');
      });
    }

    test('every Screen in the never-list feature folders holds it', () {
      final missing = <String>[];
      for (final f in _dart()) {
        final path = _p(f);
        if (!heldDirs.any(path.startsWith)) continue;
        final src = f.readAsStringSync();
        for (final m in RegExp(r'class (\w+Screen) extends StatefulWidget').allMatches(src)) {
          final c = m.group(1)!;
          if (!RegExp('AdBlockedState<$c>').hasMatch(src)) missing.add('$path: $c');
        }
      }
      expect(missing, isEmpty, reason: missing.join('\n'));
    });

    testWidgets('a held screen stops every ad — even a registry spot the owner turned ON',
        (t) async {
      AdBlockContext.resetForTest(planAllowsAds: true);
      addTearDown(() => AdBlockContext.resetForTest(planAllowsAds: true));
      final cfg = _free(control: true);
      // the owner switched the Quran / blood / Family Care spots on — owner
      // 017: the registry itself now refuses them (never an ad there) ...
      for (final k in ['quran', 'blood_donor', 'family_care', 'sos', 'payment', 'child_accounts',
          'chats_calls']) {
        expect(AdControl.kindFor(k, cfg, loggedIn: true), isNull, reason: k);
      }
      // ... yet while such a screen is open nothing can load or show
      await t.pumpWidget(const MaterialApp(home: _HeldPage(child: AdBlockGate(
          child: SizedBox(key: Key('ad'), height: 50)))));
      expect(AdBlockContext.holders, contains('_HeldPage'));
      expect(AdBlockContext.blocked, isTrue);
      expect(AdBlockContext.blockedNow, isTrue);
      expect(AdBlockContext.sdkAllowed, isFalse);
      expect(find.byKey(const Key('ad')), findsNothing);
      // closed: inline slots come back, full-screen ads wait the cooldown
      await t.pumpWidget(const MaterialApp(home: AdBlockGate(
          child: SizedBox(key: Key('ad'), height: 50))));
      await t.pump();
      expect(AdBlockContext.blockedNow, isFalse);
      expect(AdBlockContext.reason(), 'cooldown');
      expect(find.byKey(const Key('ad')), findsOneWidget);
    });
  });

  group('1c. rules: every surface refuses every never-list key', () {
    final now = DateTime(2026, 12, 21, 12);
    for (final cat in neverKeys.entries) {
      test(cat.key, () {
        for (final control in [false, true]) {
          final cfg = _free(control: control);
          for (final k in cat.value) {
            final r = 'control=$control ${cat.key}:$k';
            expect(AdRules.isBlockedScreen(k), isTrue, reason: r);
            for (final kind in [AdKind.appOpen, AdKind.rewarded]) {
              expect(
                  AdRules.decide(kind: kind, screen: k, config: cfg, now: now, loggedIn: true,
                          userOptedIn: true)
                      .allowed,
                  isFalse,
                  reason: '$r $kind');
            }
            for (final s in AdSurface.values) {
              expect(AdPlacements.screenAllowed(s, k), isFalse, reason: '$r $s');
            }
            if (!control) {
              expect(AdPlacements.banner(k, cfg, loggedIn: true).allowed, isFalse, reason: r);
              expect(AdPlacements.inline(k, cfg, loggedIn: true), isNull, reason: r);
            }
            expect(
                AdPlacements.interstitial(k, cfg,
                        loggedIn: true, now: now, firstUseDay: DateTime(2026, 1, 1))
                    .allowed,
                isFalse,
                reason: r);
          }
        }
      });
    }

    test('registry safety spots: off unless the server explicitly says on', () {
      final noRows = _free(extra: {'control': {'placements': {}}});
      final legacy = _free();
      for (final s in AdControl.spots.where((s) => s.safety)) {
        expect(s.defaultOn, isFalse, reason: s.key);
        expect(AdControl.kindFor(s.key, noRows, loggedIn: true), isNull, reason: s.key);
        expect(AdControl.kindFor(s.key, legacy, loggedIn: true), isNull, reason: s.key);
      }
      for (final k in ['sos', 'family_care', 'blood_donor', 'care_call', 'quran',
          'child_accounts', 'chats_calls', 'payment', 'lost_mode', 'safe_journey_active']) {
        expect(AdControl.spot(k)?.safety, isTrue, reason: k);
      }
    });

    test('the Dart fence and the server fence carry the same tokens', () {
      final py = File('../backend/core/logic/ads.py').readAsStringSync();
      final block = RegExp(r'BLOCKED_TOKENS = \(([\s\S]*?)\n\)').firstMatch(py)!.group(1)!;
      final server = RegExp(r'"([a-z_]+)"').allMatches(block.split('\n').where((l) =>
          !l.trimLeft().startsWith('#')).join('\n')).map((m) => m.group(1)!).toSet();
      final app = AdRules.blockedTokens.toSet();
      // the app fence may be stricter (it also guards app-only surfaces), the
      // server's must never hold a token the app lacks
      expect(server.difference(app), isEmpty);
      for (final tkn in ['famcare', 'elder', 'carecall', 'ayah', 'shikhi', 'subscri', 'fall_',
          'are_you_ok',
          'blood', 'quran', 'sos', 'call', 'child', 'kid', 'family', 'pay', 'plans']) {
        expect(server, contains(tkn), reason: tkn);
        expect(app, contains(tkn), reason: tkn);
      }
    });

    test('after-call card: never after SOS / emergency / Care Call / child listen-in', () {
      expect(afterCallNoAdOrigins, containsAll(['sos', 'emergency', 'kid_audio', 'care_call']));
      for (final o in afterCallNoAdOrigins) {
        expect(
            afterCallAdAllowed(origin: o, talkTime: const Duration(minutes: 5),
                endReason: CallEndReason.hangup),
            isFalse,
            reason: o);
      }
      expect(
          afterCallAdAllowed(origin: 'circle', talkTime: const Duration(seconds: 9),
              endReason: CallEndReason.hangup),
          isFalse);
      for (final r in CallEndReason.values.where((r) => r != CallEndReason.hangup)) {
        expect(
            afterCallAdAllowed(origin: 'circle', talkTime: const Duration(minutes: 1),
                endReason: r),
            isFalse,
            reason: '$r');
      }
    });
  });

  group('2. zero ads for paid plans and child accounts', () {
    final now = DateTime(2026, 12, 21, 12);
    void expectZero(AdConfig cfg, String why) {
      expect(cfg.adsEnabled, isFalse, reason: why);
      // AdsService: AdBlockContext.planAllowsAds = adsEnabled && !paid
      expect(cfg.adsEnabled && !cfg.paid, isFalse, reason: why);
      for (final k in ['home', 'dictionary', 'credits', 'photo_studio', 'circle_list',
          ...AdControl.spots.map((s) => s.key)]) {
        expect(AdControl.kindFor(k, cfg, loggedIn: true), isNull, reason: '$why $k');
        expect(AdPlacements.inline(k, cfg, loggedIn: true), isNull, reason: '$why $k');
        expect(AdPlacements.banner(k, cfg, loggedIn: true).allowed, isFalse, reason: '$why $k');
        for (final kind in [AdKind.appOpen, AdKind.rewarded]) {
          expect(
              AdRules.decide(kind: kind, screen: k, config: cfg, now: now, loggedIn: true,
                      userOptedIn: true)
                  .allowed,
              isFalse,
              reason: '$why $k $kind');
        }
      }
      for (final p in AdExitPlacement.values) {
        expect(
            AdPlacements.interstitial(p.id, cfg,
                    loggedIn: true, now: now, firstUseDay: DateTime(2026, 1, 1))
                .allowed,
            isFalse,
            reason: '$why ${p.id}');
      }
    }

    test('control: a Free account with every switch on DOES get ads (the matrix is real)', () {
      final cfg = _free(control: true);
      expect(cfg.adsEnabled, isTrue);
      expect(AdControl.kindFor('home', cfg, loggedIn: true), AdKind.native);
      expect(AdPlacements.inline('dictionary', cfg, loggedIn: true), AdKind.banner);
    });

    for (final plan in ['premium', 'plus', 'business', 'premium_pro', 'probashi',
        'safe_family', 'child_plan', 'founder', 'trial', 'annual']) {
      test('$plan: nothing anywhere, even if the server forgot to say paid', () {
        for (final control in [false, true]) {
          expectZero(_free(control: control, extra: {'plan': plan, 'paid': false}),
              '$plan control=$control');
        }
      });
    }

    test('child account (server ads_off_reason minor): nothing anywhere', () {
      for (final control in [false, true]) {
        expectZero(
            _free(control: control, extra: {
              'paid': true, // the server sends a minor as paid=true ...
              'ads_enabled': false, // ... and ads_enabled=false
              'ads_off_reason': 'minor',
            }),
            'minor control=$control');
        // even when only ads_enabled=false arrived (paid flag lost)
        expectZero(
            _free(control: control, extra: {'ads_enabled': false, 'ads_off_reason': 'minor'}),
            'minor-ads_enabled-only control=$control');
      }
    });

    test('the SDK never starts for paid / child / unknown', () {
      AdBlockContext.resetForTest(planAllowsAds: true);
      addTearDown(() => AdBlockContext.resetForTest(planAllowsAds: true));
      for (final v in <bool?>[false, null]) {
        AdBlockContext.planAllowsAds = v;
        expect(AdBlockContext.sdkAllowed, isFalse, reason: '$v');
        expect(AdBlockContext.blockedNow || v == null, isTrue, reason: '$v');
      }
    });
  });

  group('3. owner / tester accounts: Google TEST units only', () {
    late bool keep;
    setUp(() => keep = AdIds.realUnitsAllowed);
    tearDown(() => AdIds.realUnitsAllowed = keep);

    test('test_ads_only -> every format loads a TEST unit, also in a release build', () {
      AdIds.realUnitsAllowed = true; // release build
      final tester = _free(extra: {'test_ads_only': true, 'real_ids': false});
      // and a server bug that ALSO said real_ids for a tester
      final buggy = _free(extra: {'test_ads_only': true, 'real_ids': true});
      for (final cfg in [tester, buggy]) {
        expect(cfg.configured, isFalse);
        for (final k in AdKind.values) {
          final u = cfg.unitFor(k, builtAppId: AdIds.ownerAppId);
          expect(u, AdIds.testUnit(k), reason: '$k');
          expect(AdIds.isTestId(u!), isTrue, reason: '$k');
        }
      }
      // control: a normal Free user in a release build gets the real unit
      expect(_free().unitFor(AdKind.banner, builtAppId: AdIds.ownerAppId),
          'ca-app-pub-2506398550427515/3');
    });

    test('a debug / profile / staging build never loads a real unit', () {
      AdIds.realUnitsAllowed = false;
      for (final k in AdKind.values) {
        final u = _free().unitFor(k, builtAppId: AdIds.ownerAppId);
        expect(u == null || AdIds.isTestId(u), isTrue, reason: '$k');
      }
    });
  });

  group('4. location is never given to the ads SDK', () {
    test('the ONE AdRequest: built only in admob_sdk.dart, no location / targeting data', () {
      final builders = <String>[];
      for (final f in _dart()) {
        final src = f.readAsStringSync();
        if (RegExp(r'\bAdRequest\(|AdManagerAdRequest\(').hasMatch(src)) builders.add(_p(f));
      }
      expect(builders, ['lib/ads/admob_sdk.dart']);
      final sdk = File('lib/ads/admob_sdk.dart').readAsStringSync();
      final calls = RegExp(r'AdRequest\(([^)]*)\)').allMatches(sdk).toList();
      expect(calls.length, 1);
      expect(calls.single.group(1)!.trim(), 'nonPersonalizedAds: !personalisedNow');
      for (final no in ['location', 'keywords', 'contentUrl', 'neighboringContentUrls',
          'extras', 'mediationExtras']) {
        expect(calls.single.group(1), isNot(contains(no)), reason: no);
      }
    });

    test('nothing in lib/ads/ touches a location API', () {
      for (final f in Directory('lib/ads').listSync().whereType<File>()) {
        final src = f.readAsStringSync();
        for (final no in ['geolocator', 'package:location', 'geocoding', 'LocationParams',
            'Position(', 'getCurrentPosition', 'getLastKnownPosition', '/maps/']) {
          expect(src, isNot(contains(no)), reason: '${_p(f)}: $no');
        }
      }
    });
  });
}

/// A stand-in safety screen: holds the context exactly like the real ones.
class _HeldPage extends StatefulWidget {
  const _HeldPage({required this.child});
  final Widget child;
  @override
  State<_HeldPage> createState() => _HeldPageState();
}

class _HeldPageState extends State<_HeldPage> with AdBlockedState<_HeldPage> {
  @override
  Widget build(BuildContext context) => widget.child;
}
