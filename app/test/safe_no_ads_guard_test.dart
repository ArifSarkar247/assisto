// Owner decision inbox 020 (25 Dec): NO ads on SOS, safety, child or Family
// Care. A parent can never watch an ad to unlock a location request or the
// Child Plan — the free plan's small monthly allowance and the paid plans
// only. The old "watch ads to unlock" page and its code path are removed
// (app + server). This guard fails if any of it comes back:
//   1. static: lib/safe_plans/ reaches no ad API, the unlock page is gone,
//      no app or server code talks to /safe-plans/ad/...;
//   2. static: every Safety-plans screen holds AdBlockContext (AdBlockedState),
//      which stops every ad kind while it is open;
//   3. rules: with every server switch on for a Free user, no ad of any kind
//      (app-open, rewarded, banner, inline, interstitial) is allowed on a
//      safety / child / Family Care screen key.
import 'dart:io';

import 'package:assisto/ads/ad_placements.dart';
import 'package:assisto/ads/ad_rules.dart';
import 'package:flutter_test/flutter_test.dart';

/// Screen keys of the safety / child / Family Care pages (incl. the plans
/// pages for them).
const _keys = [
  'safe_plans', 'safety_plans', 'safe_credits', 'safe_ad_unlock', 'safe_family',
  'safety', 'sos', 'safe_journey', 'journey_live',
  'child', 'child_plan', 'child_accounts', 'kids_watch', 'kid_audio',
  'school_mode_child', 'circle_guardians', 'guardian_request', 'guardian_journey',
  'family_care', 'family_alerts', 'elder_watch', 'are_you_ok',
];

/// Anything that loads / shows / places an ad (same net as the never-list guard).
final _adApi = RegExp(r"import\s+'[^']*\bads/[^']*'|package:google_mobile_ads|"
    r'AdBannerSlot\(|AdSpotCard\(|AdMomentOnShow\(|AdExit\.|RewardedAdSheet|showRewarded|'
    r'showInterstitial|HeroAd\b|SponsorCard|AdsService\.instance|AdmobSdk\.|RewardOutcome');

AdConfig _everythingOn() => AdConfig.fromJson({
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
      // a careless (or hostile) server lists every safety key everywhere
      'banner_screens': _keys,
      'interstitial_moments': _keys,
    });

List<File> _dart(String dir) => Directory(dir)
    .listSync(recursive: true)
    .whereType<File>()
    .where((f) => f.path.endsWith('.dart'))
    .toList();

String _p(File f) => f.path.replaceAll('\\', '/');

void main() {
  group('1. static: no ad code path for Safety plans', () {
    test('the ad-unlock page is gone', () {
      expect(File('lib/safe_plans/safe_ad_unlock_screen.dart').existsSync(), isFalse);
      final files = _dart('lib/safe_plans');
      expect(files, isNotEmpty); // the scan is real
      for (final f in files) {
        final src = f.readAsStringSync();
        expect(src, isNot(contains('SafeAdUnlockScreen')), reason: _p(f));
        final hits = _adApi.allMatches(src).map((m) => m.group(0)!).toSet();
        expect(hits, isEmpty, reason: '${_p(f)} reaches an ad API: $hits');
      }
    });

    test('no app or server code talks to the old /safe-plans/ad endpoints', () {
      final bad = [
        for (final f in _dart('lib'))
          if (f.readAsStringSync().contains('/safe-plans/ad')) _p(f),
      ];
      expect(bad, isEmpty);
      final urls = File('../backend/core/urls.py').readAsStringSync();
      expect(urls, isNot(contains('safe-plans/ad')));
      final views = File('../backend/core/safe_plans_views.py').readAsStringSync();
      expect(views, isNot(contains('SafeAdTicket')));
      final svc = File('../backend/core/safe_plans.py').readAsStringSync();
      for (final gone in ['def ad_ticket(', 'def on_ad_verified(', 'def ads_eligible(']) {
        expect(svc, isNot(contains(gone)), reason: gone);
      }
    });
  });

  group('2. static: every Safety-plans screen holds AdBlockContext', () {
    test('lib/safe_plans/*Screen', () {
      final missing = <String>[];
      var screens = 0;
      for (final f in _dart('lib/safe_plans')) {
        final src = f.readAsStringSync();
        for (final m in RegExp(r'class (\w+Screen) extends StatefulWidget').allMatches(src)) {
          screens++;
          final c = m.group(1)!;
          if (!RegExp('AdBlockedState<$c>').hasMatch(src)) missing.add('${_p(f)}: $c');
        }
      }
      expect(screens, greaterThan(0));
      expect(missing, isEmpty, reason: missing.join('\n'));
    });
  });

  group('3. rules: no ad unit can load on a safety / child route', () {
    final now = DateTime(2026, 12, 25, 12);
    final cfg = _everythingOn();
    for (final k in _keys) {
      test(k, () {
        expect(AdRules.isBlockedScreen(k), isTrue, reason: k);
        for (final kind in [AdKind.appOpen, AdKind.rewarded]) {
          expect(
              AdRules.decide(kind: kind, screen: k, config: cfg, now: now, loggedIn: true,
                      userOptedIn: true)
                  .allowed,
              isFalse,
              reason: '$k $kind');
        }
        for (final s in AdSurface.values) {
          expect(AdPlacements.screenAllowed(s, k), isFalse, reason: '$k $s');
        }
        expect(AdPlacements.banner(k, cfg, loggedIn: true).allowed, isFalse, reason: k);
        expect(AdPlacements.inline(k, cfg, loggedIn: true), isNull, reason: k);
        expect(
            AdPlacements.interstitial(k, cfg,
                    loggedIn: true, now: now, firstUseDay: DateTime(2026, 1, 1))
                .allowed,
            isFalse,
            reason: k);
      });
    }
  });
}
