// Owner decision 017 (mockup 56 yes with conditions): one test per ads rule.
//  1. AdMob for FREE users only — never Premium / Plus / Business.
//  2. Never on SOS, safety, calls, child, Quran, blood donor, Family Care and
//     payment screens — not even when the server says on.
//  3. The rewarded gate always offers "Not now" (and it runs nothing).
//  4. A safety-related feature always has a path without the ad.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/ads/ad_control.dart';
import 'package:assisto/ads/ad_reward_gate.dart';
import 'package:assisto/ads/ad_rules.dart';
import 'package:assisto/ads/ads_bridge.dart' show RewardOutcome;
import 'package:assisto/l10n/app_localizations.dart';

Map<String, dynamic> _allOn() => {
      'placements': {
        for (final s in AdControl.spots)
          s.key: {'on': true, 'type': s.allowed.contains(AdKind.rewarded) ? 'rewarded' : s.defaultTypeId}
      },
    };

AdConfig _cfg(String plan) => AdConfig.fromJson({
      'plan': plan,
      'paid': plan != 'free',
      'ads_enabled': plan == 'free',
      'placements': {'banner': true, 'interstitial': true},
      'rewarded_enabled': true,
      'control': _allOn(),
    });

const _never = [
  'sos', 'safe_journey_active', 'family_care', 'blood_donor', 'care_call',
  'quran', 'child_accounts', 'chats_calls', 'payment',
];

Widget _host(Widget Function(BuildContext) b) => MaterialApp(
      locale: const Locale('bn'),
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      supportedLocales: AppLocalizations.supportedLocales,
      home: Scaffold(body: Builder(builder: b)),
    );

void main() {
  test('1. free users only: Premium, Plus and Business never get an ad', () {
    for (final plan in ['premium', 'plus', 'business']) {
      final c = _cfg(plan);
      expect(c.paid, isTrue, reason: plan);
      for (final s in AdControl.spots) {
        expect(AdControl.kindFor(s.key, c, loggedIn: true), isNull, reason: '$plan ${s.key}');
      }
    }
    // a free user does get the ordinary (non-safety) spots
    expect(AdControl.kindFor('notes_home', _cfg('free'), loggedIn: true), isNotNull);
  });

  test('2. never on SOS / safety / calls / child / Quran / blood / Family Care / payment', () {
    final free = _cfg('free');
    for (final k in _never) {
      final s = AdControl.spot(k);
      expect(s, isNotNull, reason: k);
      expect(s!.safety, isTrue, reason: k);
      expect(s.defaultOn, isFalse, reason: k);
      expect(AdControl.neverAds, contains(k));
      // the server says ON for every spot: still no ad here
      expect(AdControl.kindFor(k, free, loggedIn: true), isNull, reason: k);
    }
  });

  group('rewarded gate', () {
    setUp(() {
      SharedPreferences.setMockInitialValues({});
      AdRewardGate.debugTrainMinutes = () => 15;
      AdRewardGate.debugAvailable = (_) async => true;
    });
    tearDown(() {
      AdRewardGate.debugAvailable = null;
      AdRewardGate.debugShow = null;
      AdRewardGate.debugTrainMinutes = null;
    });

    for (final (placement, grant) in [
      ('security_scan', AdGateGrant.perUse),
      ('security_unlock', AdGateGrant.once),
      ('train_live_unlock', AdGateGrant.window),
      ('city_more_routes', AdGateGrant.perUse),
    ]) {
      testWidgets('3. "এখন না" is always offered and runs nothing ($placement)', (t) async {
        var ran = 0, shown = 0;
        AdRewardGate.debugShow = (_) async {
          shown++;
          return RewardOutcome.earned;
        };
        await t.pumpWidget(_host((ctx) => TextButton(
            onPressed: () => AdRewardGate.run(ctx,
                placement: placement, grant: grant, what: 'x', action: () => ran++),
            child: const Text('go'))));
        await t.tap(find.text('go'));
        await t.pumpAndSettle();
        expect(find.byKey(const ValueKey('ad-gate-cancel')), findsOneWidget);
        expect(find.text('এখন না'), findsOneWidget);
        await t.tap(find.byKey(const ValueKey('ad-gate-cancel')));
        await t.pumpAndSettle();
        expect(ran, 0);
        expect(shown, 0);
      });
    }

    for (final placement in ['security_scan', 'security_unlock']) {
      testWidgets('4. safety-related feature works without the ad ($placement)', (t) async {
        var ran = 0, shown = 0;
        AdRewardGate.debugShow = (_) async {
          shown++;
          return RewardOutcome.earned;
        };
        expect(AdRewardGate.noAdPath(placement), isTrue);
        await t.pumpWidget(_host((ctx) => TextButton(
            onPressed: () => AdRewardGate.run(ctx,
                placement: placement, grant: AdGateGrant.perUse, what: 'x', action: () => ran++),
            child: const Text('go'))));
        await t.tap(find.text('go'));
        await t.pumpAndSettle();
        await t.tap(find.byKey(const ValueKey('ad-gate-noad')));
        await t.pumpAndSettle();
        expect(ran, 1);
        expect(shown, 0, reason: 'no ad was played');
      });
    }

    test('4. every safety spot has the no-ad path; ordinary rewarded spots do not need it', () {
      for (final s in AdControl.spots.where((s) => s.safety || s.group == 'security')) {
        expect(AdRewardGate.noAdPath(s.key), isTrue, reason: s.key);
      }
      expect(AdRewardGate.noAdPath('city_more_routes'), isFalse);
      expect(AdRewardGate.noAdPath('train_live_unlock'), isFalse);
    });
  });
}
