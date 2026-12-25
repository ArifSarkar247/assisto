// e2e-19-54 (board rows 19 + 54) — emulator E2E proof for the "Hey Assisto"
// wake word and for ads (AdMob) + consent (Google UMP). Run by e2e.yml with
// group=start+wakeads (settings_e2eproof + the seed_wake_ads seed).
//
// The REAL app against the REAL server. Faked, and only behind the phone's
// platform channels:
//  * the Google Mobile Ads SDK + Google UMP (plugins.flutter.io/
//    google_mobile_ads[/ump]): every ad the app would load is RECORDED (unit,
//    personalised or not, which safety screen held the no-ad context) and
//    answered "no fill" — nothing ever reaches Google, and every unit the
//    app asks for must be one of Google's public TEST units;
//  * the microphone permission prompt in wk1 only (permission_handler), to
//    answer "Don't allow" — wk2 uses the real, pre-granted permission.
// The wake word itself is the REAL native service: the real model from the
// CI server, the real microphone foreground service, its real notification
// and Battery Saver, read back from Android (dumpsys, tools/reality/
// run_flows.sh host verbs). A "detection" is the exact intent the service
// fires when it hears the phrase (AssistEntryActivity) — no voice is played.
//
//   wk1  OFF by default; turning it on shows the Bangla disclosure BEFORE any
//        permission prompt; "Not now" = nothing; "Agree" -> the mic prompt;
//        "Don't allow" -> honest Bangla reason + Open (settings), still off
//   wk2  ON -> model download + the microphone foreground service with its
//        Bangla notification; Battery Saver pauses it (mic released) and
//        resumes it; Pause 1 h / Resume; OFF stops the service + notification
//        at once; a detection opens Assisto Voice
//   wk3  (mock-02) "Test the wake word": 10 tries counted from REAL
//        detections (synthetic eSpeak clips fed to the real engine by the
//        service's CI-only debug audio), near-misses missed, no Voice/no
//        history during the test, result saved; a detection outside the
//        test opens Assisto Voice and is logged (time only) as "heard
//        nothing"; "I didn't say it" nudges the threshold on the phone;
//        Clear history empties it
//   ad1  EEA user: Google's consent form shows BEFORE any ad request (and
//        before the SDK starts); "Do not consent" -> non-personalised only
//        (even though the owner allows personalised ads); the form closed
//        without an answer -> no SDK start, no ad request at all
//   ad2  consent changed later from Settings ("Ads privacy"): withdraw ->
//        no ad request; answer again -> non-personalised requests
//   ad3  Bangladesh (no consent needed): no form, the honest Settings line
//        (no dead button), personalised allowed by the owner; the tester
//        list gets TEST units, a normal user's real units are never loaded
//        by a debug build; a failed / hanging ad never blocks a screen
//   ad4  no ad request — not even an SDK start — on any SOS, safety, call,
//        child, Quran, blood donor, Family Care or payment screen, with the
//        app's own ad paths poked while each screen is open
//   ad5  a paid plan (Premium trial) -> zero ad requests anywhere
import 'dart:async';
import 'dart:io';
import 'dart:typed_data';

import 'package:assisto/ads/ad_placements.dart' show BannerPacer;
import 'package:assisto/ads/ad_rules.dart';
import 'package:assisto/ads/admob_banner_bridge.dart';
import 'package:assisto/ads/admob_consent_bridge.dart';
import 'package:assisto/ads/admob_sdk.dart';
import 'package:assisto/ads/ads_service.dart';
import 'package:assisto/ads/consent.dart';
import 'package:assisto/api.dart';
import 'package:assisto/carecall/carecall_screen.dart';
import 'package:assisto/family_v3/family_v3_screen.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/push/incoming_call_screen.dart' as incoming;
import 'package:assisto/push/push_payload.dart';
import 'package:assisto/push/push_service.dart' show appNavigatorKey;
import 'package:assisto/safety/ad_block_context.dart';
import 'package:assisto/screens/blood/blood_hub_screen.dart';
import 'package:assisto/screens/dictionary_screen.dart';
import 'package:assisto/screens/emergency_hub_screen.dart';
import 'package:assisto/screens/guide_screen.dart';
import 'package:assisto/screens/kids_watch/kids_watch_screen.dart';
import 'package:assisto/screens/meetings_screen.dart';
import 'package:assisto/screens/plans_screen.dart';
import 'package:assisto/screens/quran_screen.dart';
import 'package:assisto/screens/safe_journey/sj_hub_screen.dart';
import 'package:assisto/screens/safety_screen.dart';
import 'package:assisto/screens/saved_items_screen.dart';
import 'package:assisto/screens/settings_screen.dart';
import 'package:assisto/screens/birthdays_screen.dart';
import 'package:assisto/screens/quick_tools_screen.dart';
import 'package:assisto/screens/voice_assistant_screen.dart';
import 'package:assisto/screens/voice_assistant_settings_screen.dart';
import 'package:assisto/screens/voice_sos_screen.dart';
import 'package:assisto/screens/wake_disclosure_screen.dart';
import 'package:assisto/voice/va_native.dart';
import 'package:assisto/voice/va_wake.dart';
import 'package:assisto/voice/wake_history.dart';
import 'package:assisto/screens/wake_history_screen.dart';
import 'package:assisto/screens/wake_test_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';
// ignore: implementation_imports
import 'package:google_mobile_ads/src/ad_instance_manager.dart' show instanceManager;
// ignore: implementation_imports
import 'package:google_mobile_ads/src/ump/user_messaging_codec.dart';

import '../support/harness.dart';

final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)));

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'bn';
  return c;
}

Future<void> _bangla(RFlow f) async {
  if (f.app.locale?.languageCode != 'bn') {
    await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
    await f.pumpFor(const Duration(seconds: 2));
  }
}

Future<void> _english(RFlow f) async {
  await f.backToHome();
  await f.net(() => f.app.setLocale(const Locale('en'), syncServer: false));
  await f.pumpFor(const Duration(seconds: 2));
}

// ------------------------------------------------------------ host verbs
int _hostN = 0;

/// `REALITY_HOST <verb> <file>`: the CI host runs adb and pushes the output
/// back as the ack file (tools/reality/run_flows.sh host_verb).
Future<Map<String, String>> _host(RFlow f, String verb, {int seconds = 60}) async {
  final file = '${f.r.id}_${verb}_${_hostN++}';
  final d = await f.tester.runAsync(() => f.h.outDir());
  final ack = File('${d!.path}/acks/$file');
  // ignore: avoid_print
  print('REALITY_HOST $verb $file');
  final out = await f.tester.runAsync(() async {
    final end = DateTime.now().add(Duration(seconds: seconds));
    while (DateTime.now().isBefore(end)) {
      if (await ack.exists()) {
        await Future<void>.delayed(const Duration(milliseconds: 400));
        return ack.readAsString();
      }
      await Future<void>.delayed(const Duration(milliseconds: 300));
    }
    return null;
  });
  if (out == null) throw TestFailure('the CI host never did "$verb" (no ack in ${seconds}s)');
  f.note('host $verb: ${out.trim().split('\n').where((l) => !l.startsWith('rec:')).join(' | ')}');
  final kv = <String, String>{};
  for (final l in out.split('\n')) {
    final i = l.indexOf('=');
    if (i > 0 && !l.startsWith('rec:')) kv.putIfAbsent(l.substring(0, i).trim(), () => l.substring(i + 1).trim());
  }
  return kv;
}

int _n(Map<String, String> kv, String k) => int.tryParse(kv[k] ?? '') ?? -1;

// ------------------------------------------------------------ ads phone
class _Hit {
  _Hit(this.i, this.method, this.unit, this.npa, this.holders, this.screen, {this.extra = ''});
  final int i;
  /// a load: 'clean' when the request carries no keywords / URLs / extras
  /// (nothing about the user goes to Google); the SDK config: the rating.
  final String extra;
  final String method;
  final String unit;
  final bool? npa;
  final Set<String> holders;
  final String screen;
  @override
  String toString() => '$method unit=$unit npa=$npa held=$holders on=$screen $extra';
}

const _umpName = 'plugins.flutter.io/google_mobile_ads/ump';
final _ump = MethodChannel(_umpName, StandardMethodCodec(UserMessagingCodec()));

/// The phone's Google Mobile Ads SDK + UMP, faked behind their platform
/// channels. Android ConsentStatus ints: 1 notRequired, 2 required, 3 obtained.
class _AdsPhone {
  _AdsPhone(this.tester);
  final WidgetTester tester;
  final log = <_Hit>[];
  int _i = 0;

  /// What the test says is on screen right now (for the record).
  String screen = 'home';

  // UMP state
  int consent = 2;
  int privacy = 1; // 0 notRequired, 1 required
  bool canRequest = false;

  /// What the user does when Google's consent form shows: 'no' = "Do not
  /// consent" (answered -> obtained, ads allowed but only non-personalised),
  /// 'close' = closed without an answer (still required, no ads).
  String formAnswer = 'no';

  /// What the user does in the privacy options form: 'withdraw' | 'answer'.
  String privacyAnswer = 'withdraw';
  int formsShown = 0;
  int privacyFormsShown = 0;

  /// 'fail' = every load answers "no fill"; 'hang' = never answers.
  String loadMode = 'fail';

  void _rec(String m, {String unit = '', bool? npa, String extra = ''}) {
    log.add(_Hit(_i++, m, unit, npa, AdBlockContext.holders, screen, extra: extra));
  }

  List<_Hit> since(int mark) => log.where((h) => h.i >= mark).toList();
  int get mark => _i;
  List<_Hit> loads(int mark) => since(mark).where((h) => h.method.startsWith('load')).toList();
  int firstIndex(String m, [int mark = 0]) =>
      since(mark).firstWhere((h) => h.method == m, orElse: () => _Hit(-1, '', '', null, const {}, '')).i;

  void install() {
    final bm = tester.binding.defaultBinaryMessenger;
    bm.setMockMethodCallHandler(instanceManager.channel, (call) async {
      final a = call.arguments is Map ? call.arguments as Map : const {};
      final m = call.method;
      if (m.startsWith('load')) {
        final req = a['request'];
        final clean = req is AdRequest &&
            (req.keywords ?? const []).isEmpty &&
            req.contentUrl == null &&
            (req.neighboringContentUrls ?? const []).isEmpty &&
            (req.extras ?? const {}).isEmpty;
        _rec(m,
            unit: '${a['adUnitId'] ?? ''}',
            npa: req is AdRequest ? req.nonPersonalizedAds : null,
            extra: clean ? 'clean' : 'DIRTY $req');
        if (loadMode == 'hang') return Completer<Object?>().future;
        throw PlatformException(code: '3', message: 'no fill (e2e fake)');
      }
      _rec(m, extra: m == 'MobileAds#updateRequestConfiguration' ? 'rating=${a['maxAdContentRating']}' : '');
      if (m == 'MobileAds#initialize') return InitializationStatus(<String, AdapterStatus>{});
      return null;
    });
    bm.setMockMethodCallHandler(_ump, (call) async {
      final m = call.method;
      _rec(m);
      switch (m) {
        case 'ConsentInformation#requestConsentInfoUpdate':
          return null;
        case 'UserMessagingPlatform#loadAndShowConsentFormIfRequired':
          if (consent == 2) {
            formsShown++;
            _rec('FORM_SHOWN');
            if (formAnswer == 'no') {
              consent = 3;
              canRequest = true;
            } else {
              canRequest = false;
            }
          }
          return null;
        case 'ConsentInformation#getConsentStatus':
          return consent;
        case 'ConsentInformation#canRequestAds':
          return canRequest;
        case 'ConsentInformation#getPrivacyOptionsRequirementStatus':
          return privacy;
        case 'UserMessagingPlatform#showPrivacyOptionsForm':
          privacyFormsShown++;
          _rec('PRIVACY_FORM_SHOWN');
          if (privacyAnswer == 'withdraw') {
            consent = 2;
            canRequest = false;
          } else {
            consent = 3;
            canRequest = true;
          }
          return null;
        case 'ConsentInformation#isConsentFormAvailable':
          return true;
      }
      return null;
    });
  }

  void remove() {
    final bm = tester.binding.defaultBinaryMessenger;
    bm.setMockMethodCallHandler(instanceManager.channel, null);
    bm.setMockMethodCallHandler(_ump, null);
  }
}

/// A fresh ads session on the fake SDK: the consent gate, the SDK init, the
/// banner pacer and the plan context start over (what a new app process
/// does), the config is read from the server again.
Future<void> _freshAdsSession(RFlow f) async {
  AdmobSdk.resetForTest();
  AdConsent.instance.resetForTest(bridge: AdmobConsentBridge());
  BannerPacer.resetForTest();
  AdBlockContext.planAllowsAds = null;
  AdsService.instance.attachForTest(f.app);
  final cfg = await f.net(() => AdsService.instance.refreshConfig(force: true));
  f.note('ads config: free=${!cfg.paid} adsEnabled=${cfg.adsEnabled} personalized=${cfg.personalized}');
}

/// Push a normal banner page and wait until the fake SDK saw its banner
/// request (or [expectLoad] false: make sure none comes).
Future<List<_Hit>> _bannerPage(RFlow f, _AdsPhone p, Widget page, String key,
    {bool expectLoad = true, double seconds = 25}) async {
  await f.backToHome();
  final mark = p.mark;
  p.screen = key;
  await f.pushScreen(page, settleSeconds: 2);
  if (expectLoad) {
    final end = DateTime.now().add(Duration(milliseconds: (seconds * 1000).round()));
    while (DateTime.now().isBefore(end) &&
        !p.loads(mark).any((h) => h.method == 'loadBannerAd' || h.method == 'loadNativeAd')) {
      await f.tester.pump(const Duration(milliseconds: 300));
    }
    if (p.loads(mark).isEmpty) {
      throw TestFailure('no ad request on the normal page "$key" (positive control): ${p.since(mark)}');
    }
  } else {
    await f.pumpFor(const Duration(seconds: 8));
  }
  final got = p.since(mark);
  if (f.tester.takeException() != null) throw TestFailure('the page "$key" threw');
  p.screen = 'home';
  return got;
}

void _allTestUnits(_AdsPhone p) {
  final bad = p.log.where((h) => h.method.startsWith('load') && !AdIds.isTestId(h.unit)).toList();
  if (bad.isNotEmpty) throw TestFailure('a non-TEST ad unit was requested: $bad');
  // nothing about the user rides along (no keywords / URLs / extras; the
  // request API has no location at all) and the family-app rating holds
  final dirty = p.log.where((h) => h.method.startsWith('load') && h.extra != 'clean').toList();
  if (dirty.isNotEmpty) throw TestFailure('an ad request carried extra data: $dirty');
  final rating = p.log.where((h) => h.method == 'MobileAds#updateRequestConfiguration').toList();
  if (rating.any((h) => h.extra != 'rating=T')) throw TestFailure('max ad content rating is not T: $rating');
}

void registerWakeAdsProofFlows() {
  // ============================================================ wake word
  realityFlow('wk1_off_default_disclosure_mic_denied', 'Hey Assisto',
      'OFF by default; on -> the Bangla disclosure BEFORE any permission prompt; Not now = nothing; Agree -> mic prompt; Do not allow -> honest Bangla reason + Open settings, still OFF',
      (f) async {
    await f.home();
    await _bangla(f);
    const perms = MethodChannel('flutter.baseflow.com/permissions/methods');
    final asked = <Object?>[];
    final bm = f.tester.binding.defaultBinaryMessenger;
    try {
      await f.step('off by default: nothing wanted, the service is not running', () async {
        if (await f.net(VaWake.wanted)) throw TestFailure('"Hey Assisto" is ON on a fresh install');
        if (await f.net(VaWake.disclosureAccepted)) throw TestFailure('disclosure already accepted');
        final st = await f.net(VaNative.wakeStatus);
        f.note('native status at start: $st');
        if (st == null) throw TestFailure('the native wake engine is missing from this build');
        if ('${st['state']}' == 'listening' || st['wanted'] == true) {
          throw TestFailure('the wake service runs by default: $st');
        }
        final kv = await _host(f, 'wake_dump');
        if (_n(kv, 'svc_records') > 0 || _n(kv, 'notif7310') > 0) {
          throw TestFailure('a microphone service / notification exists before the user turned it on: $kv');
        }
      });
      await f.step('Voice settings: the "Hey Assisto" card, switch OFF', () async {
        await f.openRoute('voice_settings');
        await f.waitFor(find.byType(VoiceAssistantSettingsScreen), what: 'voice settings');
        final sw = find.byKey(const Key('va-wake-switch'));
        await f.scrollToBuilt(sw, seconds: 30, what: 'the Hey Assisto switch (model served + engine in the APK)');
        await f.tester.ensureVisible(sw);
        await f.pumpFor(const Duration(milliseconds: 500));
        if (f.tester.widget<Switch>(sw).value) throw TestFailure('the switch is ON by default');
        f.expectVisible(_sees(_bn.vaWkStatusOff), 'status "বন্ধ"');
        await f.shot('wk-off-default');
      });
      bm.setMockMethodCallHandler(perms, (call) async {
        asked.add(call.method);
        if (call.method == 'requestPermissions') {
          final l = (call.arguments as List).cast<int>();
          // 7 = microphone: "Don't allow" + "Don't ask again"
          return {for (final p in l) p: p == 7 ? 4 : 1};
        }
        if (call.method == 'checkPermissionStatus') return 0;
        if (call.method == 'shouldShowRequestPermissionRationale') return false;
        return null;
      });
      await f.step('switch -> the disclosure FIRST (no prompt yet) -> Not now -> still OFF', () async {
        await f.tap(find.byKey(const Key('va-wake-switch')), settleSeconds: 2);
        await f.waitFor(find.byType(WakeDisclosureScreen), what: 'the disclosure');
        f.expectVisible(_sees(_bn.vaWkDiscTitle), 'Bangla disclosure title');
        f.expectVisible(_sees('মাইক্রোফোন'), 'the reason names the microphone');
        if (asked.isNotEmpty) throw TestFailure('a permission prompt came before the disclosure: $asked');
        await f.shot('wk-disclosure');
        await f.tap(find.text(_bn.vaWkDiscNo).last, settleSeconds: 2);
        await f.waitFor(find.byType(VoiceAssistantSettingsScreen), what: 'back on settings');
        if (find.byType(WakeDisclosureScreen).evaluate().isNotEmpty) throw TestFailure('disclosure still open');
        if (asked.isNotEmpty) throw TestFailure('"Not now" still asked for a permission: $asked');
        if (await f.net(VaWake.disclosureAccepted)) throw TestFailure('"Not now" was saved as a yes');
        if (await f.net(VaWake.wanted)) throw TestFailure('"Not now" turned it on');
      });
      await f.step('Agree -> the mic prompt -> Don\'t allow -> Bangla reason + Open, still OFF', () async {
        await f.tap(find.byKey(const Key('va-wake-switch')), settleSeconds: 2);
        await f.waitFor(find.byType(WakeDisclosureScreen), what: 'the disclosure again');
        await f.tap(find.text(_bn.vaWkDiscAgree).last, settleSeconds: 3);
        await f.waitFor(find.byKey(const Key('va-wake-mic-denied')), seconds: 10,
            what: 'the honest "no microphone permission" message');
        f.expectVisible(_sees(_bn.voiceNoPermission), 'Bangla reason');
        f.expectVisible(find.widgetWithText(SnackBarAction, _bn.open), 'Open (settings) action');
        if (!asked.contains('requestPermissions')) throw TestFailure('the mic permission was never asked: $asked');
        await f.shot('wk-mic-denied');
        if (await f.net(VaWake.wanted)) throw TestFailure('ON without the microphone permission');
        final st = await f.net(VaNative.wakeStatus);
        if ('${st?['state']}' == 'listening') throw TestFailure('listening without permission: $st');
      });
    } finally {
      bm.setMockMethodCallHandler(perms, null);
      await f.backToHome();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 5));

  realityFlow('wk2_on_fgs_saver_pause_off_detect', 'Hey Assisto',
      'ON -> real model download + microphone foreground service + Bangla notification; Battery Saver pauses (mic released) and resumes; Pause 1 h / Resume; OFF -> service + notification gone at once; a detection opens Assisto Voice',
      (f) async {
    await f.home();
    await _bangla(f);
    if (!await f.net(VaWake.disclosureAccepted)) await f.net(VaWake.acceptDisclosure);
    final sw = find.byKey(const Key('va-wake-switch'));
    Future<void> openSettings() async {
      await f.openRoute('voice_settings');
      await f.waitFor(find.byType(VoiceAssistantSettingsScreen), what: 'voice settings');
      await f.scrollToBuilt(sw, seconds: 30, what: 'the Hey Assisto switch');
      await f.tester.ensureVisible(sw);
      await f.pumpFor(const Duration(milliseconds: 500));
    }

    Future<Map<Object?, Object?>> status() async =>
        (await f.net<Map<Object?, Object?>?>(VaNative.wakeStatus)) ?? const {};
    Future<void> untilState(String want, {String? reason, double seconds = 20}) =>
        f.eventually('native wake state $want${reason == null ? '' : '/$reason'}', () async {
          final s = await VaNative.wakeStatus();
          return '${s?['state']}' == want && (reason == null || '${s?['reason']}' == reason);
        }, seconds: seconds);
    try {
      await f.step('Battery Saver ON first (baseline: no service, no notification)', () async {
        final kv = await _host(f, 'wake_saver');
        if (_n(kv, 'svc_records') > 0 || _n(kv, 'notif7310') > 0) throw TestFailure('already running: $kv');
      });
      await f.step('switch ON -> model download -> service runs, PAUSED by Battery Saver', () async {
        await openSettings();
        await f.tap(sw, settleSeconds: 2);
        await f.eventually('the service started (model downloaded + sha256 checked on the phone)', () async {
          final s = await VaNative.wakeStatus();
          return '${s?['state']}' == 'paused' || '${s?['state']}' == 'listening';
        }, seconds: 90);
        await untilState('paused', reason: 'saver', seconds: 15);
        if (!await f.net(VaWake.wanted)) throw TestFailure('running but not saved as wanted');
        final kv = await _host(f, 'wake_dump');
        if (_n(kv, 'svc_records') < 1) throw TestFailure('no WakeWordService: $kv');
        if (kv['svc_isForeground'] != 'true' && !kv.containsKey('svc_foregroundServiceType')) {
          f.note('foreground flag not printed by this dumpsys: $kv');
        }
        if (_n(kv, 'notif7310') < 1) throw TestFailure('no foreground notification while the service runs: $kv');
        f.note('paused notification: ${kv['notif_android.title']}');
        if (_n(kv, 'rec_lines_uid') != 0) throw TestFailure('mic still recording while paused by Battery Saver: $kv');
        await openSettings();
        f.expectVisible(_sees(_bn.vaWkStatusPausedSaver), 'Bangla "paused: Battery Saver"');
        await f.shot('wk-paused-saver');
      });
      await f.step('Battery Saver OFF -> listening: mic in use + Bangla "listening" notification', () async {
        await _host(f, 'saver_off');
        await untilState('listening', seconds: 15);
        final kv = await _host(f, 'wake_dump');
        if (_n(kv, 'notif7310') < 1) throw TestFailure('no notification while listening: $kv');
        final title = kv['notif_android.title'] ?? '';
        if (title.isNotEmpty && !title.contains('অ্যাসিস্টো')) throw TestFailure('notification not in Bangla: $title');
        f.note('listening: recordings by Assisto=${kv['rec_lines_uid']}');
        // proves the recording probe itself works (so the 0s below mean "mic off")
        if (_n(kv, 'rec_lines_uid') < 1) throw TestFailure('Android shows no recording by Assisto while listening: $kv');
      });
      await f.step('Pause 1 h -> paused (user), mic released; Resume -> listening', () async {
        await openSettings();
        await f.tap(find.text(_bn.vaWkPause1h), settleSeconds: 2);
        await untilState('paused', reason: 'user', seconds: 10);
        final kv = await _host(f, 'wake_dump');
        if (_n(kv, 'rec_lines_uid') != 0) throw TestFailure('mic still recording during "Pause 1 h": $kv');
        if (_n(kv, 'notif7310') < 1) throw TestFailure('the notification must stay while paused: $kv');
        await f.shot('wk-paused-user');
        await f.tap(find.text(_bn.vaWkResume), settleSeconds: 1);
        await untilState('listening', seconds: 10);
      });
      await f.step('switch OFF -> stopped AT ONCE: no service, no notification, not wanted', () async {
        await openSettings();
        final t0 = DateTime.now();
        await f.tap(sw, settleSeconds: 1);
        await untilState('stopped', seconds: 5);
        final ms = DateTime.now().difference(t0).inMilliseconds;
        f.note('off -> stopped in ${ms}ms');
        if (await f.net(VaWake.wanted)) throw TestFailure('still wanted after OFF');
        final kv = await _host(f, 'wake_dump');
        if (_n(kv, 'svc_records') > 0) throw TestFailure('the microphone service survived OFF: $kv');
        if (_n(kv, 'notif7310') > 0) throw TestFailure('the notification survived OFF: $kv');
        if (_n(kv, 'rec_lines_uid') != 0) throw TestFailure('the microphone is still recording after OFF: $kv');
        f.expectVisible(_sees(_bn.vaWkStatusOff), 'status "বন্ধ"');
        await f.shot('wk-off');
      });
      await f.step('a detection (the service\'s own assist intent) opens Assisto Voice', () async {
        await f.backToHome();
        await _host(f, 'assist');
        await f.waitFor(find.byType(VoiceAssistantScreen), seconds: 20, what: 'Assisto Voice');
        // hands-free: the mic is already granted -> no "why the microphone"
        // dialog between the wake word and listening (bug fixed 16 Dec)
        await f.pumpFor(const Duration(seconds: 3));
        if (find.byKey(const Key('perm-reason-mic')).evaluate().isNotEmpty) {
          await f.shot('wk-detect-reason-dialog');
          throw TestFailure('a microphone reason dialog interrupts the hands-free wake word (mic already granted)');
        }
        await f.shot('wk-detect-voice');
        await f.backToHome();
      });
    } finally {
      try {
        await _host(f, 'saver_off');
      } catch (_) {}
      if ('${(await status())['state']}' != 'stopped') await f.net(VaWake.stop);
      await f.backToHome();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

  // mock-02 (rows 19/20): "Test the wake word" + wake history on the REAL
  // wake service. The CI emulator has no voice, so the service's CI-only
  // debug audio (WakeDebugFeed.kt; refused by release builds) feeds
  // synthetic eSpeak clips (tools/wakeword/proof/make_clips.py) to the REAL
  // engine + detector in place of the microphone — every count on the page
  // is a real detection of the shipped model.
  realityFlow('wk3_selftest_history_false_wake', 'Hey Assisto',
      'Test the wake word: 10 tries counted from REAL detections (synthetic clips into the real engine) - positives heard, 2 near-miss phrases missed, no Assisto Voice and nothing in the history during the test, result saved on the card; a detection outside the test opens Assisto Voice and lands in the wake history as heard nothing; the not-me answer nudges the threshold on the phone; Clear history empties it',
      (f) async {
    await f.home();
    await _bangla(f);
    final pos = <(String, Uint8List)>[];
    final neg = <(String, Uint8List)>[];
    await f.step('the synthetic clips reach the phone (eSpeak voices, no real person)', () async {
      final kv = await _host(f, 'wake_clips', seconds: 90);
      f.note('clips pushed: ${kv['pushed']}');
      final files = await f.net(() async {
        final d = Directory('${(await f.h.outDir()).path}/wakeclips');
        if (!await d.exists()) return <File>[];
        final l = d.listSync().whereType<File>().where((x) => x.path.endsWith('.raw')).toList()
          ..sort((a, b) => a.path.compareTo(b.path));
        return l;
      });
      for (final x in files) {
        final name = x.uri.pathSegments.last;
        final bytes = await f.net(() => x.readAsBytes());
        if (name.startsWith('pos_') && pos.length < 8) pos.add((name, bytes));
        if (name.startsWith('neg_') && neg.length < 2) neg.add((name, bytes));
      }
      if (pos.length < 8 || neg.length < 2) {
        throw TestFailure('need 8 positive + 2 negative clips, got ${pos.length} + ${neg.length}');
      }
    });
    final sw = find.byKey(const Key('va-wake-switch'));
    Future<void> openSettings() async {
      await f.openRoute('voice_settings');
      await f.waitFor(find.byType(VoiceAssistantSettingsScreen), what: 'voice settings');
      await f.scrollToBuilt(sw, seconds: 30, what: 'the Hey Assisto switch');
      await f.tester.ensureVisible(sw);
      await f.pumpFor(const Duration(milliseconds: 500));
    }

    Future<Map<Object?, Object?>> status() async =>
        (await f.net<Map<Object?, Object?>?>(VaNative.wakeStatus)) ?? const {};
    int detections(Map<Object?, Object?> s) => s['detections'] is int ? s['detections'] as int : -1;
    String bnNum(int n) => String.fromCharCodes('$n'.codeUnits.map((c) => 0x09E6 + c - 0x30));
    int shown(String key) {
      final txt = find.descendant(of: find.byKey(Key(key)), matching: find.byType(Text)).first;
      final s = f.tester.widget<Text>(txt).data ?? '';
      final latin = String.fromCharCodes(
          s.codeUnits.map((c) => c >= 0x09E6 && c <= 0x09EF ? c - 0x09E6 + 0x30 : c));
      return int.tryParse(latin.replaceAll(RegExp(r'[^0-9]'), '')) ?? -1;
    }

    var heardPos = 0;
    final heardClips = <Uint8List>[];
    try {
      await f.step('CI test audio on (debuggable build), "Hey Assisto" ON at the default sensitivity', () async {
        final armed = await f.net(() => VaNative.wakeDebugFeed(true));
        if (armed != 'ok') throw TestFailure('the CI test audio was refused: $armed');
        if (!await f.net(VaWake.disclosureAccepted)) await f.net(VaWake.acceptDisclosure);
        await openSettings();
        if (!f.tester.widget<Switch>(sw).value) await f.tap(sw, settleSeconds: 2);
        await f.eventually('the wake service listens (model downloaded + checked on the phone)', () async {
          final s = await VaNative.wakeStatus();
          return '${s?['state']}' == 'listening';
        }, seconds: 90);
      });
      final before = await f.net(WakeHistory.load);
      late int startCount;
      await f.step('Settings -> Test the wake word: the page arms the self-test on the service', () async {
        await openSettings();
        final open = find.byKey(const Key('va-wake-test'));
        await f.scrollToBuilt(open, what: 'the Test the wake word button');
        await f.tester.ensureVisible(open);
        await f.tap(open, settleSeconds: 2);
        await f.waitFor(find.byType(WakeTestScreen), what: 'the self-test page');
        f.expectVisible(_sees(_bn.vaWtSayNow), 'Bangla "Now say: Hey Assisto"');
        f.expectVisible(_sees(_bn.vaWtPrivacy), 'test audio stays on the phone');
        await f.eventually('the service knows a self-test runs', () async {
          final s = await VaNative.wakeStatus();
          return s?['selfTest'] == true;
        }, seconds: 10);
        startCount = detections(await status());
        if (startCount < 0) throw TestFailure('the service reports no detection counter');
      });
      await f.step('10 tries: 8 positive clips then 2 near-miss phrases, each counted from the engine', () async {
        final clips = [...pos, ...neg];
        for (var i = 0; i < 10; i++) {
          await f.waitFor(
              find.text(_bn.vaWtTry(bnNum(i + 1), bnNum(10))),
              seconds: 25,
              what: 'try ${i + 1} of 10');
          await f.pumpFor(const Duration(milliseconds: 1600)); // the try is armed
          final c0 = detections(await status());
          final r = await f.net(() => VaNative.wakeDebugReplay(clips[i].$2));
          if (r == null || !r.startsWith('queued')) throw TestFailure('clip ${clips[i].$1} not queued: $r');
          final end = DateTime.now().add(const Duration(seconds: 25));
          while (DateTime.now().isBefore(end) &&
              shown('wake-test-heard') + shown('wake-test-missed') < i + 1) {
            await f.tester.pump(const Duration(milliseconds: 250));
          }
          final h = shown('wake-test-heard'), m = shown('wake-test-missed');
          if (h + m != i + 1) throw TestFailure('try ${i + 1} never resolved (heard $h, missed $m)');
          final heardNow = detections(await status()) > c0;
          f.note('${clips[i].$1}: ${heardNow ? 'heard' : 'missed'}');
          if (i < 8 && heardNow) {
            heardPos++;
            heardClips.add(clips[i].$2);
          }
          if (i >= 8 && heardNow) throw TestFailure('a near-miss phrase woke it: ${clips[i].$1}');
          if (i == 6) await f.shot('wk3-selftest-running');
          if (find.byType(VoiceAssistantScreen).evaluate().isNotEmpty) {
            throw TestFailure('Assisto Voice opened during the self-test');
          }
        }
      });
      await f.step('result: the page counts = the engine counts; saved; nothing in the history', () async {
        await f.waitFor(find.byKey(const Key('wake-test-result')), what: 'the result');
        final h = shown('wake-test-heard'), m = shown('wake-test-missed');
        final delta = detections(await status()) - startCount;
        f.note('self-test: heard $h, missed $m, engine detections $delta, positives heard $heardPos/8');
        if (h != delta) throw TestFailure('page says heard $h but the engine detected $delta');
        if (h + m != 10) throw TestFailure('not 10 tries: $h + $m');
        if (heardPos < 5) throw TestFailure('only $heardPos of 8 positive clips detected');
        f.expectVisible(_sees(_bn.vaWtResultTitle(bnNum(h), bnNum(10))), 'Bangla result line');
        await f.shot('wk3-selftest-result');
        final last = await f.net(WakeHistory.lastSelfTest);
        if (last == null || last.heard != h || last.total != 10) throw TestFailure('result not saved: $last');
        final after = await f.net(WakeHistory.load);
        if (after.length != before.length) throw TestFailure('self-test detections went into the history');
        await f.tap(find.byKey(const Key('wake-test-done')), settleSeconds: 2);
        await f.waitFor(find.byType(VoiceAssistantSettingsScreen), what: 'back on settings');
        await f.scrollToBuilt(find.byKey(const Key('va-wake-last-test')), what: 'the last-test line');
        if ((await status())['selfTest'] == true) throw TestFailure('self-test still armed after leaving the page');
      });
      late int wakeId;
      await f.step('a detection outside the test opens Assisto Voice and is logged (time only)', () async {
        await f.backToHome();
        final r = await f.net(() => VaNative.wakeDebugReplay(heardClips.first));
        if (r == null || !r.startsWith('queued')) throw TestFailure('clip not queued: $r');
        await f.waitFor(find.byType(VoiceAssistantScreen), seconds: 30, what: 'Assisto Voice after the wake word');
        await f.pumpFor(const Duration(seconds: 3));
        await f.shot('wk3-voice-after-wake');
        await f.backToHome(); // nothing said -> "woke but heard nothing"
        await f.pumpFor(const Duration(seconds: 2));
        final ev = await f.net(WakeHistory.load);
        if (ev.length != before.length + 1) throw TestFailure('history has ${ev.length}, want ${before.length + 1}');
        final e = ev.first;
        wakeId = e.id;
        if (e.heardSomething || !e.asks) throw TestFailure('the wake-up should be "heard nothing", unanswered: ${e.said}');
        final raw = await f.net(VaNative.wakeLog);
        if (raw.any((m) => m.keys.any((k) => !{'id', 't'}.contains(k)))) {
          throw TestFailure('the native log keeps more than the time: $raw');
        }
      });
      await f.step('Wake history: today 1, maybe wrong 1, battery labelled estimate; the not-me answer nudges the threshold', () async {
        final bias0 = ((await status())['bias'] as num?)?.toDouble() ?? -1;
        await openSettings();
        final open = find.byKey(const Key('va-wake-history'));
        await f.scrollToBuilt(open, what: 'the Wake history button');
        await f.tester.ensureVisible(open);
        await f.tap(open, settleSeconds: 2);
        await f.waitFor(find.byType(WakeHistoryScreen), what: 'wake history');
        await f.waitFor(find.byKey(ValueKey('wake-history-item-$wakeId')), what: 'the wake-up row');
        f.expectVisible(_sees(_bn.vaWhNothing), 'Bangla "woke but heard nothing"');
        f.expectVisible(_sees(_bn.vaWhBattery), 'battery labelled (estimate)');
        if (shown('wake-history-woke') < 1) throw TestFailure('woke today shows ${shown('wake-history-woke')}');
        if (shown('wake-history-wrong') < 1) throw TestFailure('maybe wrong shows ${shown('wake-history-wrong')}');
        await f.shot('wk3-history');
        await f.tap(find.byKey(ValueKey('wake-history-notme-$wakeId')), settleSeconds: 2);
        await f.waitFor(_sees(_bn.vaWhMarkedNotMe), what: 'the answer is shown');
        await f.eventually('the threshold nudge is stored on the phone', () async {
          final s = await VaNative.wakeStatus();
          final b = (s?['bias'] as num?)?.toDouble() ?? -1;
          return b > bias0 && b <= 0.0301;
        }, seconds: 10);
        final ev = await f.net(WakeHistory.load);
        if (ev.first.verdict != WakeVerdict.notMe) throw TestFailure('answer not saved');
        await f.shot('wk3-history-not-me');
      });
      await f.step('Clear history -> confirm -> empty (native log + notes)', () async {
        await f.tap(find.byKey(const Key('wake-history-clear')), settleSeconds: 1);
        await f.tap(find.byKey(const Key('wake-history-clear-yes')), settleSeconds: 2);
        await f.waitFor(_sees(_bn.vaWhEmpty), what: 'the empty history');
        final ev = await f.net(WakeHistory.load);
        if (ev.isNotEmpty) throw TestFailure('history not cleared: ${ev.length}');
        await f.shot('wk3-history-cleared');
      });
    } finally {
      try {
        await f.net(() => VaNative.wakeDebugFeed(false));
        await f.net(() => VaNative.wakeSelfTest(0));
        await f.net(() => VaNative.wakeSetBias(0));
      } catch (_) {}
      if ('${(await status())['state']}' != 'stopped') await f.net(VaWake.stop);
      await f.backToHome();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 10));

  // ============================================================ ads + consent
  realityFlow('ad1_eea_form_first_no_means_npa', 'Ads and consent',
      'EEA: the Google consent form BEFORE the SDK starts and before any ad request; "Do not consent" -> non-personalised only (owner allows personalised); form closed unanswered -> no SDK start, no request',
      (f) async {
    await f.home();
    final p = _AdsPhone(f.tester)..install();
    try {
      await f.step('EEA user, form closed WITHOUT an answer -> no SDK start, no ad request', () async {
        p
          ..consent = 2
          ..privacy = 1
          ..canRequest = false
          ..formAnswer = 'close';
        await _freshAdsSession(f);
        final mark = p.mark;
        final got = await _bannerPage(f, p, const SavedItemsScreen(), 'saved_items', expectLoad: false);
        if (p.formsShown != 1) throw TestFailure('the consent form did not show: ${p.since(mark)}');
        if (got.any((h) => h.method == 'MobileAds#initialize')) throw TestFailure('SDK started without consent');
        if (p.loads(mark).isNotEmpty) throw TestFailure('ad requested without consent: ${p.loads(mark)}');
        f.expectVisible(find.byType(SavedItemsScreen), 'the page works without ads');
      });
      await f.step('EEA user, "Do not consent" -> form FIRST, then SDK, then a NON-personalised request', () async {
        p
          ..consent = 2
          ..canRequest = false
          ..formAnswer = 'no'
          ..formsShown = 0;
        await _freshAdsSession(f);
        if (!AdmobSdk.personalized) throw TestFailure('seed: the owner should allow personalised ads');
        final mark = p.mark;
        await _bannerPage(f, p, const DictionaryScreen(), 'dictionary');
        final form = p.firstIndex('FORM_SHOWN', mark);
        final upd = p.firstIndex('ConsentInformation#requestConsentInfoUpdate', mark);
        final init = p.firstIndex('MobileAds#initialize', mark);
        final load = p.loads(mark).first;
        f.note('order: update=$upd form=$form init=$init load=${load.i}');
        if (!(upd >= 0 && upd < form && form < init && init < load.i)) {
          throw TestFailure('wrong order (consent must come first): ${p.since(mark)}');
        }
        if (load.npa != true) throw TestFailure('"Do not consent" got a PERSONALISED request: $load');
        if (!AdIds.isTestId(load.unit)) throw TestFailure('not a TEST unit: $load');
        if (find.byType(AdWidget).evaluate().isNotEmpty) throw TestFailure('an ad view for a failed load');
        await f.shot('ad-eea-npa');
      });
      _allTestUnits(p);
    } finally {
      p.remove();
      await f.backToHome();
    }
  }, timeout: const Duration(minutes: 5));

  realityFlow('ad2_change_consent_from_settings', 'Ads and consent',
      'Settings -> "Ads privacy" opens the Google privacy options; withdraw -> no ad request; answer again -> non-personalised requests',
      (f) async {
    await f.home();
    await _bangla(f);
    final p = _AdsPhone(f.tester)..install();
    try {
      p
        ..consent = 2
        ..privacy = 1
        ..formAnswer = 'no';
      await _freshAdsSession(f);
      await f.step('Settings shows "Ads privacy" (EEA) -> tap -> Google\'s privacy form -> withdraw', () async {
        await f.backToHome();
        await f.pushScreen(const SettingsScreen(), settleSeconds: 3);
        final tile = find.byKey(const Key('settings-ad-privacy'));
        await f.scrollToBuilt(tile, seconds: 25, what: 'Settings -> Ads privacy (EEA)');
        f.expectVisible(_sees(_bn.adsPrivacyTitle), 'Bangla title');
        await f.shot('ad-settings-privacy');
        p.privacyAnswer = 'withdraw';
        await f.tap(tile, settleSeconds: 3);
        if (p.privacyFormsShown != 1) throw TestFailure('the privacy options form did not open');
        if (AdConsent.instance.canServe) throw TestFailure('still serving after the consent was withdrawn');
      });
      await f.step('withdrawn -> a normal page requests NO ad', () async {
        final mark = p.mark;
        p.formAnswer = 'close';
        await _bannerPage(f, p, const GuideScreen(), 'guide', expectLoad: false);
        if (p.loads(mark).isNotEmpty) throw TestFailure('ad after withdrawal: ${p.loads(mark)}');
      });
      await f.step('answer again in Settings -> the next page gets a NON-personalised request', () async {
        await f.backToHome();
        await f.pushScreen(const SettingsScreen(), settleSeconds: 3);
        final tile = find.byKey(const Key('settings-ad-privacy'));
        await f.scrollToBuilt(tile, seconds: 25, what: 'Ads privacy');
        p.privacyAnswer = 'answer';
        await f.tap(tile, settleSeconds: 3);
        if (p.privacyFormsShown != 2) throw TestFailure('the privacy options form did not open again');
        final mark = p.mark;
        await _bannerPage(f, p, const MeetingsScreen(), 'meetings');
        final load = p.loads(mark).first;
        if (load.npa != true) throw TestFailure('EEA answer got a personalised request: $load');
      });
      _allTestUnits(p);
    } finally {
      p.remove();
      await f.backToHome();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 5));

  realityFlow('ad3_bd_no_form_testers_failure_safe', 'Ads and consent',
      'Bangladesh: no form, honest Settings line, personalised allowed; tester list -> TEST units, a normal user real units never loaded by a debug build; a failed or hanging ad never blocks a page',
      (f) async {
    await f.home();
    await _bangla(f);
    final p = _AdsPhone(f.tester)..install();
    try {
      p
        ..consent = 1
        ..privacy = 0
        ..canRequest = true;
      await _freshAdsSession(f);
      await f.step('no consent needed: no form, a PERSONALISED request (owner allows it)', () async {
        final mark = p.mark;
        await _bannerPage(f, p, const BirthdaysScreen(), 'birthdays');
        if (p.formsShown != 0) throw TestFailure('a consent form where none is needed');
        final load = p.loads(mark).first;
        if (load.npa != false) throw TestFailure('owner allows personalised + no consent needed, got npa=${load.npa}');
      });
      await f.step('Settings: the honest "not needed here" line, not a dead button', () async {
        await f.backToHome();
        await f.pushScreen(const SettingsScreen(), settleSeconds: 3);
        final info = find.byKey(const Key('settings-ad-privacy-info'));
        await f.scrollToBuilt(info, seconds: 25, what: 'the honest ads-privacy line');
        f.expectVisible(_sees(_bn.adsPrivacyNotRequired.substring(0, 20)), 'Bangla line');
        if (find.byKey(const Key('settings-ad-privacy')).evaluate().isNotEmpty) {
          throw TestFailure('a tappable privacy row where no form exists');
        }
        await f.shot('ad-settings-bd');
      });
      await f.step('tester list (owner phones) -> TEST units; a normal user\'s REAL units never load in this build', () async {
        final a = await f.net(() => _apiA(f).getJson('/ads/config'));
        if (a['test_ads_only'] != true) throw TestFailure('A is on the tester list but test_ads_only=${a['test_ads_only']}');
        final ua = ((a['units'] as Map?) ?? const {}).values.map((e) => '$e');
        if (ua.isEmpty || !ua.every(AdIds.isTestId)) throw TestFailure('tester got non-test units: $ua');
        final b = await f.net(() async => (await f.h.backend(userB: true)).getJson('/ads/config'));
        final ub = ((b['units'] as Map?) ?? const {}).values.map((e) => '$e').toList();
        if (b['test_ads_only'] != false || ub.any(AdIds.isTestId)) {
          throw TestFailure('the normal user should get real units: test_only=${b['test_ads_only']} $ub');
        }
        final cfgB = AdConfig.fromJson(b);
        for (final k in AdKind.values) {
          final u = cfgB.unitFor(k, builtAppId: AdsService.builtAppId);
          if (u != null && !AdIds.isTestId(u)) throw TestFailure('a debug build would load the REAL $k unit $u');
        }
      });
      await f.step('ad load fails ("no fill") -> the page has no ad box and works', () async {
        p.loadMode = 'fail';
        await _bannerPage(f, p, const QuickToolsScreen(), 'quick_tools');
        if (find.byType(AdWidget).evaluate().isNotEmpty) throw TestFailure('ad box after a failed load');
        f.expectVisible(find.byType(QuickToolsScreen), 'the page');
      });
      await f.step('ad load HANGS -> the page is usable meanwhile, Back works at once', () async {
        p.loadMode = 'hang';
        BannerPacer.resetForTest();
        await f.backToHome();
        final mark = p.mark;
        await f.pushScreen(const SavedItemsScreen(), settleSeconds: 1);
        await f.eventually('the hanging request was made', () async => p.loads(mark).isNotEmpty, seconds: 25);
        f.expectVisible(find.byType(SavedItemsScreen), 'the page while the ad hangs');
        final t0 = DateTime.now();
        appNavigatorKey.currentState!.pop();
        await f.pumpFor(const Duration(milliseconds: 800));
        if (find.byType(SavedItemsScreen).evaluate().isNotEmpty) throw TestFailure('Back blocked by a hanging ad');
        f.note('back while the ad hangs: ${DateTime.now().difference(t0).inMilliseconds}ms');
        p.loadMode = 'fail';
      });
      _allTestUnits(p);
    } finally {
      p.remove();
      await f.backToHome();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  realityFlow('ad4_never_on_forbidden_screens', 'Ads and consent',
      'No ad request and no SDK start on SOS, Voice SOS, safety, Safe Journey, incoming call, Kids watch, Quran, blood donor, Family Care, Care Call or the payment (Plans) screen — app ad paths poked while each is open',
      (f) async {
    await f.home();
    final p = _AdsPhone(f.tester)..install();
    final prevRing = incoming.debugRingActive;
    incoming.debugRingActive = (_) async => true; // no in-app ring for the probe call
    try {
      p
        ..consent = 1
        ..privacy = 0
        ..canRequest = true;
      await _freshAdsSession(f);
      await f.step('positive control: a normal page DOES request an ad', () async {
        await _bannerPage(f, p, const SavedItemsScreen(), 'saved_items');
      });
      final screens = <(String, Widget, bool)>[
        ('sos', const EmergencyHubScreen(), true),
        ('voice_sos', const VoiceSosScreen(), true),
        ('safety', const SafetyScreen(), true),
        ('safe_journey', const SafeJourneyHubScreen(), true),
        ('incoming_call', incoming.IncomingCallScreen(
            payload: PushPayload({'type': 'circle_call', 'call_id': 'e2e-ads-probe', 'kind': 'audio',
                'from_name': 'Probe'})), true),
        ('kids_watch', const KidsWatchScreen(), true),
        ('quran', const QuranScreen(), true),
        ('blood_donor', const BloodHubScreen(), true),
        ('family_care', const FamilyV3Screen(), true),
        ('care_call', const CareCallScreen(), true),
        // payment: no ad surface and no app ad path may fire here (passive)
        ('plans_payment', const PlansScreen(), false),
      ];
      final fails = <String>[];
      for (final (key, page, held) in screens) {
        try {
          await f.step('$key: no ad request, no SDK start', () async {
          await f.backToHome();
          final mark = p.mark;
          p.screen = key;
          await f.pushScreen(page, settleSeconds: 3);
          if (held && AdBlockContext.holders.isEmpty) {
            throw TestFailure('$key does not hold the no-ad context (holders empty)');
          }
          if (held) {
            // poke every ad path the app has, while the screen is open
            final ready = await f.net(AdmobSdk.ensureReady);
            if (ready) throw TestFailure('$key: the SDK said ready');
            final b = await f.net(() =>
                AdmobBannerBridge().load(AdIds.testBanner, width: 360, placement: 'e2e_probe'));
            if (b != null) throw TestFailure('$key: a banner loaded');
            await f.net(() => AdsService.instance.maybeInterstitial('e2e_probe'));
            await f.net(() => AdsService.instance
                .maybeShowAppOpen(resumed: true, backgroundFor: const Duration(hours: 4)));
            final r = await f.net(() => AdsService.instance.showRewarded(f.app, screen: 'credits'));
            f.note('$key rewarded=$r held=${AdBlockContext.holders.join('+')}');
          }
          await f.pumpFor(const Duration(seconds: 4));
          final bad = p.since(mark).where((h) =>
              h.method.startsWith('load') || h.method == 'MobileAds#initialize').toList();
          if (bad.isNotEmpty) throw TestFailure('$key: ad traffic on a forbidden screen: $bad');
          if (find.byType(AdWidget).evaluate().isNotEmpty) throw TestFailure('$key: an ad view');
          await f.shot('ad-never-$key');
          p.screen = 'home';
          });
        } catch (e) {
          // every screen gets its verdict; the flow fails at the end
          fails.add('$e'.split('\n').first);
          p.screen = 'home';
        }
      }
      await f.backToHome();
      _allTestUnits(p);
      if (fails.isNotEmpty) throw TestFailure('forbidden screens: ${fails.join(' || ')}');
    } finally {
      incoming.debugRingActive = prevRing;
      p.remove();
      await f.backToHome();
    }
  }, timeout: const Duration(minutes: 8));

  realityFlow('ad5_paid_plan_zero_ads', 'Ads and consent',
      'Premium (trial) -> /ads/config paid, the SDK never starts, normal pages and home request no ad, no Ads-privacy row',
      (f) async {
    await f.home();
    final p = _AdsPhone(f.tester)..install();
    try {
      p
        ..consent = 1
        ..privacy = 0
        ..canRequest = true;
      await f.step('start the Premium trial (the real server path)', () async {
        final api = _apiA(f);
        final r = await f.net(() async {
          try {
            return await api.postJson('/plans/trial/start', {});
          } catch (e) {
            return {'error': '$e'};
          }
        });
        f.note('trial: $r');
        final c = await f.net(() => api.getJson('/ads/config'));
        if (c['paid'] != true || c['ads_enabled'] != false) throw TestFailure('not paid after the trial: $c');
      });
      await f.step('paid -> zero ad requests on normal pages + home, the SDK never starts', () async {
        await _freshAdsSession(f);
        if (AdBlockContext.planAllowsAds != false) throw TestFailure('plan context still allows ads');
        final mark = p.mark;
        for (final (k, w) in <(String, Widget)>[
          ('saved_items', const SavedItemsScreen()),
          ('dictionary', const DictionaryScreen()),
        ]) {
          await _bannerPage(f, p, w, k, expectLoad: false, seconds: 6);
        }
        await f.backToHome();
        await f.pumpFor(const Duration(seconds: 6));
        final bad = p.since(mark).where((h) =>
            h.method.startsWith('load') || h.method == 'MobileAds#initialize').toList();
        if (bad.isNotEmpty) throw TestFailure('ad traffic on a paid plan: $bad');
        await f.shot('ad-paid-home');
      });
      await f.step('Settings: no Ads-privacy row for a paid plan', () async {
        await f.pushScreen(const SettingsScreen(), settleSeconds: 3);
        await f.pumpFor(const Duration(seconds: 2));
        if (find.byKey(const Key('settings-ad-privacy')).evaluate().isNotEmpty ||
            find.byKey(const Key('settings-ad-privacy-info')).evaluate().isNotEmpty) {
          throw TestFailure('ads privacy row on a paid plan');
        }
      });
    } finally {
      p.remove();
      // the next session reads the real plan again
      AdmobSdk.resetForTest();
      AdConsent.instance.resetForTest();
      await f.net(() => AdsService.instance.refreshConfig(force: true));
      await f.backToHome();
    }
  }, timeout: const Duration(minutes: 5));
}
