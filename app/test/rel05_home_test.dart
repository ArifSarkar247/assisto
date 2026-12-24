// rel-05 (quality board row 5, home screen reliability): what the home does
// when answers are slow, late, odd or come in bursts. Every test runs the
// REAL ApiClient (its NetWatchClient wrapper, the real JSON parsing) over a
// scripted transport, on the real Home v2 screen. Each one FAILED before the
// rel-05 fix:
//   * a burst of triggers (resume twice + "back online") sent one Discover
//     request per trigger -> now one request for the burst;
//   * a slow, OLDER Discover / badge answer that landed after a newer one
//     was painted over it -> now dropped;
//   * a badge request still open on a black-holed network was shared by the
//     next refresh (the counts waited up to 30 s) -> a fresh request after 8 s;
//   * a badges push while a refresh was on the way joined that refresh and
//     kept the OLD count -> one follow-up fetch gets the new count;
//   * an answer with no counts (`{}` from a proxy) showed 0 and wiped the
//     phone's copy; a negative count was shown -> last counts kept, 0 floor;
//   * a Discover answer with only broken entries blanked Discover and wiped
//     its cache -> the cards on screen and the cache are kept;
//   * after an offline start the missed-call check stayed throttled for
//     20 s once the network was back -> it runs at once.
import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:package_info_plus/package_info_plus.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/api.dart';
import 'package:assisto/feature_flags.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/messaging/badges_bus.dart';
import 'package:assisto/models.dart';
import 'package:assisto/offline/net_status.dart';
import 'package:assisto/offline/offline_store.dart';
import 'package:assisto/screens/home_v2/home_v2_header.dart';
import 'package:assisto/screens/home_v2/home_v2_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/updater.dart';
import 'package:assisto/widgets/circle_badges.dart';
import 'package:assisto/widgets/home_hero.dart';

Map<String, dynamic> _card(String title) => {
  'id': 901,
  'key': 'rel05-offer',
  'type': 'OUR_PRODUCT',
  'label': 'our_product',
  'title': {'bn': title, 'en': title},
  'description': {'bn': 'Shop today', 'en': 'Shop today'},
  'icon': 'storefront',
  'image_url': '',
  'route': '',
  'url': 'https://shop.example.com',
};

/// The scripted network. [hold] = paths whose NEXT request is held (its
/// answer is made at send time, released later by [release]).
class _Net {
  bool offline = false;
  int notif = 3;
  int circle = 2;
  Object? badgesBody; // null = the normal counts
  Object? cardsBody; // null = one card titled [cardTitle]
  String cardTitle = 'Old offer';
  List<Map<String, dynamic>> calls = const [];
  final hits = <String>[];
  final hold = <String>{};
  final _held =
      <
        String,
        List<(Completer<http.StreamedResponse>, http.StreamedResponse)>
      >{};

  static http.StreamedResponse _json(Object? body, [int status = 200]) =>
      http.StreamedResponse(
        Stream.value(utf8.encode(jsonEncode(body))),
        status,
        headers: {'content-type': 'application/json'},
      );

  int count(String p) => hits.where((h) => h == 'GET $p').length;

  /// Release the oldest held request of [path].
  void release(String path) {
    final l = _held[path];
    if (l == null || l.isEmpty) return;
    final (c, r) = l.removeAt(0);
    c.complete(r);
  }

  http.StreamedResponse _answer(String p) {
    if (p == '/health') return _json({'ok': true});
    if (p == '/home/badges') {
      return _json(
        badgesBody ?? {'my_circle_unread': circle, 'notif_unseen': notif},
      );
    }
    if (p == '/discover/cards') {
      return _json({
        'segment': 'free',
        'cards': cardsBody ?? [_card(cardTitle)],
      });
    }
    if (p == '/circle/calls') return _json({'calls': calls});
    if (p == '/alerts' || p.startsWith('/alerts/')) return _json([]);
    return _json({'ok': true});
  }

  Future<http.StreamedResponse> send(http.BaseRequest r) async {
    final p = r.url.path.replaceFirst(RegExp(r'^.*/api/v\d+'), '');
    hits.add('${r.method} $p');
    if (offline)
      throw http.ClientException('Failed host lookup: no network', r.url);
    final a = _answer(p);
    if (hold.remove(p)) {
      final c = Completer<http.StreamedResponse>();
      (_held[p] ??= []).add((c, a));
      return c.future;
    }
    return a;
  }
}

class _Client extends http.BaseClient {
  _Client(this.net);
  final _Net net;
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) =>
      net.send(request);
}

ApiClient _api(_Net net) =>
    http.runWithClient(() => ApiClient(token: 'tok-test'), () => _Client(net));

AppState _state(ApiClient api) {
  final s = AppState();
  s.api = api;
  s.user = AppUser(
    id: 55,
    name: 'Karim Ahmed',
    phone: '+8801700000055',
    email: '',
    autonomyLevel: 2,
    language: 'en',
  );
  s.locale = const Locale('en');
  s.loading = false;
  return s;
}

Widget _app(AppState s) => MultiProvider(
  providers: [
    ChangeNotifierProvider<AppState>.value(value: s),
    ChangeNotifierProvider<Updater>(create: (_) => Updater()),
  ],
  child: MaterialApp(
    locale: const Locale('en'),
    supportedLocales: AppLocalizations.supportedLocales,
    localizationsDelegates: const [
      AppLocalizations.delegate,
      GlobalMaterialLocalizations.delegate,
      GlobalWidgetsLocalizations.delegate,
      GlobalCupertinoLocalizations.delegate,
    ],
    theme: AssistoTheme.light,
    home: const HomeV2Screen(),
  ),
);

Future<void> _pumpFor(WidgetTester tester, Duration d) async {
  final steps = d.inMilliseconds ~/ 100;
  for (var i = 0; i < steps; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

HomeV2Header _header(WidgetTester tester) =>
    tester.widget<HomeV2Header>(find.byType(HomeV2Header));

AppLocalizations get _t => lookupAppLocalizations(const Locale('en'));

void _resume(WidgetTester tester) {
  tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
  tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
}

/// Fire the "back online" listeners the way NetStatus does after an
/// offline spell.
void _backOnline() {
  NetStatus.instance.online.value = false;
  NetStatus.instance.reportAnswer();
}

Future<void> _open(WidgetTester tester, _Net net) async {
  await tester.binding.setSurfaceSize(const Size(390, 844));
  addTearDown(() => tester.binding.setSurfaceSize(null));
  await tester.pumpWidget(_app(_state(_api(net))));
  await _pumpFor(tester, const Duration(seconds: 2));
}

Future<void> _close(WidgetTester tester) async {
  await tester.pumpWidget(const SizedBox());
  await tester.pump(const Duration(seconds: 1));
}

void main() {
  setUpAll(() {
    PackageInfo.setMockInitialValues(
      appName: 'Assisto',
      packageName: 'com.assisto.assisto',
      version: '1.0.0',
      buildNumber: '248',
      buildSignature: '',
    );
  });
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    Settings.resetForTest();
    CircleBadges.instance.reset();
    FeatureFlags.instance.resetForTest();
    NetStatus.instance.resetForTest();
    // the phone's copy of the badge counts: fresh per test
    OfflineStore.instance = OfflineStore.memoryOnly();
  });
  tearDown(() {
    FeatureFlags.instance.resetForTest();
    NetStatus.instance.resetForTest();
    HomeHero.debugReset();
  });

  testWidgets(
    'a burst of resume / back-online triggers = ONE Discover request',
    (tester) async {
      final net = _Net();
      await _open(tester, net);
      expect(find.text('Old offer'), findsWidgets);
      final cards0 = net.count('/discover/cards');
      final badges0 = net.count('/home/badges');

      net.hold.addAll({'/discover/cards', '/home/badges'});
      _resume(tester);
      await tester.pump(const Duration(milliseconds: 200));
      _backOnline();
      await tester.pump(const Duration(milliseconds: 200));
      _resume(tester);
      await _pumpFor(tester, const Duration(seconds: 1));
      expect(
        net.count('/discover/cards') - cards0,
        1,
        reason: 'resume + back online + resume must not send 3 card requests',
      );
      expect(net.count('/home/badges') - badges0, 1);

      net
        ..release('/discover/cards')
        ..release('/home/badges');
      await _pumpFor(tester, const Duration(seconds: 2));
      expect(
        net.count('/discover/cards') - cards0,
        1,
        reason: 'no retry after a good answer',
      );
      expect(net.count('/home/badges') - badges0, 1);
      await _close(tester);
    },
  );

  testWidgets('a slow OLDER Discover answer never paints over a newer one', (
    tester,
  ) async {
    final net = _Net()..hold.add('/discover/cards'); // the first answer is slow
    await _open(tester, net);
    net.cardTitle = 'New offer';
    await _pumpFor(tester, const Duration(seconds: 8)); // the old one hangs on
    _resume(tester);
    await _pumpFor(tester, const Duration(seconds: 1));
    expect(find.text('New offer'), findsWidgets);

    net.release('/discover/cards'); // the old "Old offer" answer lands now
    await _pumpFor(tester, const Duration(seconds: 1));
    expect(find.text('New offer'), findsWidgets);
    expect(
      find.text('Old offer'),
      findsNothing,
      reason: 'older answer painted over newer',
    );
    await _close(tester);
  });

  testWidgets(
    'a hung badge request does not hold the next refresh; its late answer is dropped',
    (tester) async {
      final net = _Net()
        ..hold.add('/home/badges'); // black-holed: 3 / 2 never come
      await _open(tester, net);
      expect(_header(tester).notifUnseen, 0);
      net
        ..notif = 5
        ..circle = 4;
      await _pumpFor(tester, const Duration(seconds: 8));
      _resume(tester);
      await _pumpFor(tester, const Duration(seconds: 1));
      expect(
        _header(tester).notifUnseen,
        5,
        reason: 'the refresh must not wait on the request that never answered',
      );
      expect(_header(tester).circleUnread, 4);

      net.release('/home/badges'); // the old 3 / 2 arrive late
      await _pumpFor(tester, const Duration(seconds: 1));
      expect(
        _header(tester).notifUnseen,
        5,
        reason: 'older answer painted over newer',
      );
      expect(_header(tester).circleUnread, 4);
      await _close(tester);
    },
  );

  testWidgets(
    'a badges push while a refresh is on the way gets the NEW count (one follow-up)',
    (tester) async {
      final net = _Net();
      await _open(tester, net);
      expect(_header(tester).notifUnseen, 3);
      final badges0 = net.count('/home/badges');

      net.hold.add('/home/badges');
      _resume(tester); // sent now, answers the old 3
      await tester.pump(const Duration(milliseconds: 200));
      net.notif = 7; // a new notification arrives...
      BadgesBus.instance.poke(); // ...and the server pushes badges.update
      await tester.pump(const Duration(milliseconds: 200));
      BadgesBus.instance.poke(); // and one more
      await tester.pump(const Duration(milliseconds: 200));
      net.release('/home/badges');
      await _pumpFor(tester, const Duration(seconds: 2));
      expect(
        _header(tester).notifUnseen,
        7,
        reason: 'the push was answered with the old count',
      );
      expect(
        net.count('/home/badges') - badges0,
        2,
        reason: 'one held request + ONE follow-up for both pushes',
      );
      await _close(tester);
    },
  );

  testWidgets(
    'an answer with no counts keeps the last badges + phone copy; below 0 shows 0',
    (tester) async {
      final net = _Net();
      await _open(tester, net);
      expect(_header(tester).notifUnseen, 3);
      expect(_header(tester).circleUnread, 2);

      net.badgesBody = <String, dynamic>{}; // a proxy / half-built answer
      _resume(tester);
      await _pumpFor(tester, const Duration(seconds: 2));
      expect(
        _header(tester).notifUnseen,
        3,
        reason: '{} is not "0 notifications"',
      );
      expect(_header(tester).circleUnread, 2);
      await _close(tester);

      // the phone's copy was not wiped either: an offline start shows 3 / 2
      net.offline = true;
      await _open(tester, net);
      expect(_header(tester).notifUnseen, 3);
      expect(_header(tester).circleUnread, 2);
      await _close(tester);

      net
        ..offline = false
        ..badgesBody = {'my_circle_unread': -2, 'notif_unseen': -5};
      await _open(tester, net);
      expect(_header(tester).notifUnseen, 0);
      expect(_header(tester).circleUnread, 0);
      await _close(tester);
    },
  );

  testWidgets(
    'a broken Discover answer keeps the cards on screen and the phone copy',
    (tester) async {
      final net = _Net();
      await _open(tester, net);
      expect(find.text('Old offer'), findsWidgets);

      net.cardsBody = ['x', 5, null, <String, dynamic>{}];
      _resume(tester);
      await _pumpFor(tester, const Duration(seconds: 2));
      expect(
        find.text(_t.discoverTitle),
        findsOneWidget,
        reason: 'Discover blanked',
      );
      expect(find.text('Old offer'), findsWidgets);
      await _close(tester);

      net.offline = true;
      await _open(tester, net);
      expect(
        find.text('Old offer'),
        findsWidgets,
        reason: 'the cache was wiped',
      );
      await _close(tester);
    },
  );

  testWidgets(
    'after an offline start the missed-call dot is checked as soon as the network is back',
    (tester) async {
      await Settings.setString(
        CircleBadges.seenKey,
        '2026-12-01T00:00:00.000Z',
      );
      final net = _Net()
        ..offline = true
        ..calls = [
          {
            'state': 'missed',
            'outgoing': false,
            'started_at': '2026-12-20T10:00:00.000Z',
          },
        ];
      await tester.binding.setSurfaceSize(const Size(390, 844));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      final api = _api(net);
      NetStatus.instance.probe = api.health;
      await tester.pumpWidget(_app(_state(api)));
      await _pumpFor(tester, const Duration(seconds: 2));
      expect(NetStatus.instance.online.value, isFalse);
      expect(CircleBadges.instance.state.value.missed, isFalse);

      net.offline = false;
      await _pumpFor(tester, const Duration(seconds: 6)); // probe after 3 s
      expect(NetStatus.instance.online.value, isTrue);
      expect(
        CircleBadges.instance.state.value.missed,
        isTrue,
        reason: 'the missed call waited for the 20 s throttle',
      );
      await _close(tester);
    },
  );
}
