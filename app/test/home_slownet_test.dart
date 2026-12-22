// home-slownet (REMAINING_WORK P1 #10, quality board row 5): Home on a slow,
// flaky or dead network and on a start with no network at all.
//
// Every test runs the REAL ApiClient (its own NetWatchClient wrapper, the
// real JSON parsing) over a scripted transport (`_Net`), so what is proven is
// the app's own behaviour when the bytes do not come:
//   * transport: a request whose answer never comes fails (bounded wait) as a
//     network error instead of hanging for ever; uploads are not cut;
//   * Home v2: opens from the phone's copy with no network (last badge counts,
//     Discover, shortcuts), no spinner, no raw error text; refreshes by itself
//     when the network comes back; a hung badge request never blocks the
//     next refresh;
//   * home chat: offline send = honest line + text kept + Send again (same
//     client id, answered once); a dropped stream while the server is still
//     answering waits for that answer (no "not sent", no second turn); a hung
//     stream ends in "not sent" instead of spinning for ever; text typed (or
//     not sent) survives leaving the chat.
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
import 'package:assisto/models.dart';
import 'package:assisto/offline/net_status.dart';
import 'package:assisto/screens/agent_thread_screen.dart';
import 'package:assisto/screens/home_v2/home_v2_header.dart';
import 'package:assisto/screens/home_v2/home_v2_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/updater.dart';
import 'package:assisto/widgets/circle_badges.dart';
import 'package:assisto/widgets/home_hero.dart';

enum NetMode { online, offline, hang }

/// The scripted network: online answers like the server, offline fails at
/// once like airplane mode (no route), hang never answers (black-holed
/// packets: a weak 2G cell, a captive Wi-Fi).
class _Net {
  NetMode mode = NetMode.online;
  int notif = 3;
  int circle = 2;
  final hits = <String>[];
  final agentCids = <String?>[];

  /// /agent/stream: 'ok' answers; 'drop' sends the headers then the
  /// connection dies before the answer; 'hang' never answers.
  String stream = 'ok';

  /// POST /agent answers 409 in_progress this many times first (the server
  /// is still answering the dropped stream's turn).
  int inProgress = 0;

  static http.StreamedResponse _json(Object body, [int status = 200]) =>
      http.StreamedResponse(
          Stream.value(utf8.encode(jsonEncode(body))), status,
          headers: {'content-type': 'application/json'});

  Future<http.StreamedResponse> send(http.BaseRequest r) async {
    final p = r.url.path.replaceFirst(RegExp(r'^.*/api/v\d+'), '');
    hits.add('${r.method} $p');
    if (mode == NetMode.offline) {
      throw http.ClientException('Failed host lookup: no network', r.url);
    }
    if (mode == NetMode.hang) return Completer<http.StreamedResponse>().future;
    if (p == '/health') return _json({'ok': true});
    if (p == '/home/badges') {
      return _json({'my_circle_unread': circle, 'notif_unseen': notif});
    }
    if (p == '/alerts' || p.startsWith('/alerts/')) return _json([]);
    if (p == '/circle/calls') return _json({'calls': []});
    if (p == '/agent/stream' || p == '/agent') {
      final body = jsonDecode((r as http.Request).body) as Map;
      agentCids.add(body['client_id']?.toString());
      final answer = {
        'reply': 'Bus fares in Dhaka start at 10 taka.',
        'text': 'Bus fares in Dhaka start at 10 taka.',
        'cards': [],
        'session_id': '7',
        'message_id': 70,
      };
      if (p == '/agent/stream') {
        if (stream == 'hang') return Completer<http.StreamedResponse>().future;
        if (stream == 'drop') {
          final c = StreamController<List<int>>();
          scheduleMicrotask(() {
            c.addError(http.ClientException('Connection reset by peer', r.url));
            c.close();
          });
          return http.StreamedResponse(c.stream, 200,
              headers: {'content-type': 'text/event-stream'});
        }
        final sse = 'event: token\ndata: ${jsonEncode({'chunk': answer['reply']})}\n\n'
            'event: done\ndata: ${jsonEncode(answer)}\n\n';
        return http.StreamedResponse(Stream.value(utf8.encode(sse)), 200,
            headers: {'content-type': 'text/event-stream'});
      }
      if (inProgress > 0) {
        inProgress--;
        return _json({
          'ok': false,
          'code': 'in_progress',
          'reason': 'in_progress',
          'detail': 'Your earlier send is still being answered — one moment.'
        }, 409);
      }
      return _json(answer);
    }
    if (r.method == 'GET') return _json({});
    return _json({'ok': true});
  }
}

class _Client extends http.BaseClient {
  _Client(this.net);
  final _Net net;
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) =>
      net.send(request);
}

/// The REAL ApiClient, its inner transport = the scripted network.
ApiClient _api(_Net net) =>
    http.runWithClient(() => ApiClient(token: 'tok-test'), () => _Client(net));

AppState _state(ApiClient api) {
  final s = AppState();
  s.api = api;
  s.user = AppUser(
      id: 41,
      name: 'Rahim Uddin',
      phone: '+8801700000000',
      email: '',
      autonomyLevel: 2,
      language: 'en');
  s.locale = const Locale('en');
  s.loading = false;
  return s;
}

Widget _app(AppState s, Widget home) => MultiProvider(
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
        home: home,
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

/// No raw exception / stack text anywhere on screen.
void _noRawErrors() {
  for (final s in const [
    'Exception',
    'SocketException',
    'ClientException',
    'Failed host lookup',
    'Connection reset',
    'TimeoutException',
    'Stack',
  ]) {
    expect(find.textContaining(s), findsNothing, reason: 'raw error "$s" on screen');
  }
}

AppLocalizations get _t => lookupAppLocalizations(const Locale('en'));

void main() {
  setUpAll(() {
    PackageInfo.setMockInitialValues(
        appName: 'Assisto',
        packageName: 'com.assisto.assisto',
        version: '1.0.0',
        buildNumber: '248',
        buildSignature: '');
  });
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    Settings.resetForTest();
    CircleBadges.instance.reset();
    FeatureFlags.instance.resetForTest();
  });
  tearDown(() {
    FeatureFlags.instance.resetForTest();
    HomeHero.debugReset();
  });

  group('transport: no request waits for ever', () {
    testWidgets('a GET whose answer never comes fails as a network error (<= 30 s)',
        (tester) async {
      final net = _Net()..mode = NetMode.hang;
      final api = _api(net);
      Object? err;
      unawaited(api.getJson('/home/badges').then((_) {}, onError: (Object e) => err = e));
      await tester.pump(const Duration(seconds: 29));
      expect(err, isNull);
      await tester.pump(const Duration(seconds: 2));
      expect(err, isNotNull, reason: 'a hung GET must not wait for ever');
      expect(NetStatus.isNetworkError(err!), isTrue);
      expect(NetStatus.instance.online.value, isFalse);
    });

    testWidgets('an answer that stops half-way fails instead of hanging', (tester) async {
      final c = StreamController<List<int>>();
      c.add(utf8.encode('{"my_circle_un'));
      final client = NetWatchClient(_Fixed(http.StreamedResponse(c.stream, 200)));
      Object? err;
      unawaited(client
          .get(Uri.parse('https://x.test/api/v1/home/badges'))
          .then((_) {}, onError: (Object e) => err = e));
      await tester.pump(const Duration(seconds: 31));
      expect(err, isNotNull, reason: 'a stalled body must not wait for ever');
      expect(NetStatus.isNetworkError(err!), isTrue);
      unawaited(c.close());
    });

    testWidgets('a POST (an AI answer) gets longer, but not for ever', (tester) async {
      final net = _Net()..mode = NetMode.hang;
      final api = _api(net);
      Object? err;
      unawaited(api
          .agent('hi', clientId: 'c0123456789')
          .then((_) {}, onError: (Object e) => err = e));
      await tester.pump(const Duration(seconds: 60));
      expect(err, isNull, reason: 'the server may take up to its 60 s limit');
      await tester.pump(const Duration(seconds: 20));
      expect(err, isNotNull);
      expect(NetStatus.isNetworkError(err!), isTrue);
    });

    testWidgets('a big upload on 2G is never cut by the answer timer', (tester) async {
      final slow = Completer<http.StreamedResponse>();
      final client = NetWatchClient(_Fixed.future(slow.future));
      final req = http.MultipartRequest('POST', Uri.parse('https://x.test/api/v1/upload'))
        ..files.add(http.MultipartFile.fromBytes('photo', List.filled(300 * 1024, 7),
            filename: 'p.jpg'));
      Object? err;
      http.StreamedResponse? got;
      unawaited(client.send(req).then((r) => got = r, onError: (Object e) => err = e));
      await tester.pump(const Duration(minutes: 5)); // 300 KB at 8 KB/s + server
      expect(err, isNull);
      slow.complete(http.StreamedResponse(Stream.value(utf8.encode('{}')), 200));
      await tester.pump();
      expect(got?.statusCode, 200);
    });
  });

  group('Home v2 with no / slow network', () {
    testWidgets('cold start offline: last counts, Discover, shortcuts; no spinner, no raw error',
        (tester) async {
      await tester.binding.setSurfaceSize(const Size(390, 844));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      final net = _Net();
      // 1) an earlier ONLINE session saw 3 notifications + 2 My Circle
      await tester.pumpWidget(_app(_state(_api(net)), const HomeV2Screen()));
      await _pumpFor(tester, const Duration(seconds: 2));
      expect(_header(tester).notifUnseen, 3);
      expect(_header(tester).circleUnread, 2);
      await tester.pumpWidget(const SizedBox());
      await tester.pump(const Duration(seconds: 1));

      // 2) the app is opened again with NO network
      net.mode = NetMode.offline;
      await tester.pumpWidget(_app(_state(_api(net)), const HomeV2Screen()));
      await _pumpFor(tester, const Duration(seconds: 2));
      expect(_header(tester).notifUnseen, 3, reason: 'last known count, not 0');
      expect(_header(tester).circleUnread, 2);
      expect(find.text(_t.discoverTitle), findsOneWidget);
      expect(find.byKey(const ValueKey('hv2_ask')), findsOneWidget);
      expect(find.byType(CircularProgressIndicator), findsNothing);
      expect(find.byType(LinearProgressIndicator), findsNothing);
      _noRawErrors();
      await tester.pumpWidget(const SizedBox());
      await tester.pump(const Duration(seconds: 1));
    });

    testWidgets('network back -> Home refreshes by itself (no app resume needed)',
        (tester) async {
      await tester.binding.setSurfaceSize(const Size(390, 844));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      final net = _Net()..mode = NetMode.offline;
      final api = _api(net);
      NetStatus.instance.probe = api.health;
      await tester.pumpWidget(_app(_state(api), const HomeV2Screen()));
      await _pumpFor(tester, const Duration(seconds: 2));
      expect(NetStatus.instance.online.value, isFalse);
      expect(_header(tester).notifUnseen, 0);

      net
        ..mode = NetMode.online
        ..notif = 5
        ..circle = 1;
      await _pumpFor(tester, const Duration(seconds: 8)); // probe cadence 3 s
      expect(NetStatus.instance.online.value, isTrue);
      expect(_header(tester).notifUnseen, 5, reason: 'badges reload on reconnect');
      expect(_header(tester).circleUnread, 1);
      expect(net.hits.where((h) => h.startsWith('GET /discover/cards')).length,
          greaterThanOrEqualTo(2),
          reason: 'Discover refreshes on reconnect');
      _noRawErrors();
      await tester.pumpWidget(const SizedBox());
      await tester.pump(const Duration(seconds: 1));
    });

    testWidgets('a badge request that never answers does not block the next refresh',
        (tester) async {
      await tester.binding.setSurfaceSize(const Size(390, 844));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      final net = _Net()..mode = NetMode.hang;
      final api = _api(net);
      await tester.pumpWidget(_app(_state(api), const HomeV2Screen()));
      await _pumpFor(tester, const Duration(seconds: 2));
      expect(find.byType(CircularProgressIndicator), findsNothing);
      expect(find.byKey(const ValueKey('hv2_ask')), findsOneWidget);

      // the cell recovers; the next refresh (resume / a chat opened) must
      // reach the server even though the first request is still "open"
      net.mode = NetMode.online;
      await _pumpFor(tester, const Duration(seconds: 35));
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await _pumpFor(tester, const Duration(seconds: 2));
      expect(_header(tester).notifUnseen, 3);
      expect(_header(tester).circleUnread, 2);
      _noRawErrors();
      await tester.pumpWidget(const SizedBox());
      await tester.pump(const Duration(seconds: 1));
    });
  });

  group('home chat on a bad network', () {
    Future<void> type(WidgetTester tester, String text) async {
      await tester.enterText(find.byType(TextField), text);
      await tester.pump();
      await tester.tap(find.byTooltip(_t.send));
      await tester.pump();
    }

    Widget chat() => const Scaffold(body: AgentThreadScreen(fresh: true));

    testWidgets('offline send: honest line, text kept; Send again online = ONE answer, same id',
        (tester) async {
      final net = _Net()..mode = NetMode.offline;
      await tester.pumpWidget(_app(_state(_api(net)), chat()));
      await _pumpFor(tester, const Duration(seconds: 1));
      await type(tester, 'bus fare Dhaka');
      await _pumpFor(tester, const Duration(seconds: 2));
      expect(find.text('bus fare Dhaka'), findsOneWidget);
      expect(find.text(_t.aibarNotSentOffline), findsOneWidget);
      expect(find.byType(CircularProgressIndicator), findsNothing);
      _noRawErrors();

      net.mode = NetMode.online;
      await tester.tap(find.byKey(const ValueKey('aibar_send_again')));
      await _pumpFor(tester, const Duration(seconds: 3));
      expect(find.textContaining('Bus fares in Dhaka start at 10 taka.'), findsOneWidget);
      expect(find.text(_t.aibarNotSentOffline), findsNothing);
      expect(net.agentCids.toSet().length, 1, reason: 'every try carries one client id');
      await tester.pumpWidget(const SizedBox());
      await tester.pump(const Duration(seconds: 1));
    });

    testWidgets('stream drops while the server is still answering -> waits for THAT answer',
        (tester) async {
      final net = _Net()
        ..stream = 'drop'
        ..inProgress = 2;
      await tester.pumpWidget(_app(_state(_api(net)), chat()));
      await _pumpFor(tester, const Duration(seconds: 1));
      await type(tester, 'bus fare Dhaka');
      await _pumpFor(tester, const Duration(seconds: 8));
      expect(find.textContaining('Bus fares in Dhaka start at 10 taka.'), findsOneWidget);
      expect(find.text(_t.aibarNotSent), findsNothing, reason: 'it WAS answered');
      expect(find.byKey(const ValueKey('aibar_send_again')), findsNothing);
      expect(net.agentCids.toSet().length, 1);
      _noRawErrors();
      await tester.pumpWidget(const SizedBox());
      await tester.pump(const Duration(seconds: 1));
    });

    testWidgets('a stream that never answers ends in "not sent", never spins for ever',
        (tester) async {
      final net = _Net()..stream = 'hang';
      await tester.pumpWidget(_app(_state(_api(net)), chat()));
      await _pumpFor(tester, const Duration(seconds: 1));
      await type(tester, 'bus fare Dhaka');
      await _pumpFor(tester, const Duration(seconds: 90));
      expect(find.text(_t.aibarNotSentOffline), findsOneWidget);
      expect(find.text('bus fare Dhaka'), findsOneWidget);
      expect(find.byTooltip(_t.send), findsOneWidget, reason: 'Send is back');
      _noRawErrors();
      await tester.pumpWidget(const SizedBox());
      await tester.pump(const Duration(seconds: 1));
    });

    testWidgets('typed text survives leaving the chat', (tester) async {
      final net = _Net();
      final s = _state(_api(net));
      await tester.pumpWidget(_app(s, chat()));
      await _pumpFor(tester, const Duration(seconds: 1));
      await tester.enterText(find.byType(TextField), 'half written question');
      await tester.pump();
      await tester.pumpWidget(_app(s, const SizedBox()));
      await tester.pump(const Duration(seconds: 1));
      await tester.pumpWidget(_app(s, chat()));
      await _pumpFor(tester, const Duration(seconds: 1));
      final field = tester.widget<TextField>(find.byType(TextField));
      expect(field.controller?.text, 'half written question');
      await tester.pumpWidget(const SizedBox());
      await tester.pump(const Duration(seconds: 1));
    });

    testWidgets('a message that did not go out survives leaving the chat', (tester) async {
      final net = _Net()..mode = NetMode.offline;
      final s = _state(_api(net));
      await tester.pumpWidget(_app(s, chat()));
      await _pumpFor(tester, const Duration(seconds: 1));
      await type(tester, 'remind me to pay rent');
      await _pumpFor(tester, const Duration(seconds: 2));
      expect(find.text(_t.aibarNotSentOffline), findsOneWidget);
      await tester.pumpWidget(_app(s, const SizedBox()));
      await tester.pump(const Duration(seconds: 1));
      await tester.pumpWidget(_app(s, chat()));
      await _pumpFor(tester, const Duration(seconds: 1));
      final field = tester.widget<TextField>(find.byType(TextField));
      expect(field.controller?.text, 'remind me to pay rent');
      await tester.pumpWidget(const SizedBox());
      await tester.pump(const Duration(seconds: 1));
    });
  });
}

/// A client that always gives the same (possibly never-ending) answer.
class _Fixed extends http.BaseClient {
  _Fixed(http.StreamedResponse r) : _f = Future.value(r);
  _Fixed.future(this._f);
  final Future<http.StreamedResponse> _f;
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    if (request is http.MultipartRequest) await request.finalize().drain<void>();
    return _f;
  }
}
