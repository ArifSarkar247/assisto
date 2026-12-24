// e2e-51-38 (board rows 51 Owner Admin, all pages + 38 home Today feed:
// dollar, gold, sports) — emulator E2E proof. Run by e2e.yml with
// group=start+adminfeed (settings_e2eproof + seed_admin_feed: a CI owner
// already enrolled in 2FA with a public throw-away TOTP seed, a CI victim
// user, fake sports keys whose text must NEVER show; the Today sources are
// the CI fakes in backend/ci_e2e/world_sim.py — no real price / sports API).
// The REAL app + the REAL server. The web Owner Admin panel is driven from
// the phone over plain HTTP like a browser (cookies, CSRF, password + TOTP),
// so every page is fetched and checked, not rendered.
//
//   af1  a normal user: every owner/admin API -> 401/403/404; the web panel
//        refuses the password; Settings shows NO owner entry; each owner
//        screen pushed directly says "owner only" and shows no data
//   af2  the owner signs in (password + 2FA) and EVERY nav page opens in
//        Bangla (200, lang=bn, Bangla text, no server error, no secret key
//        text anywhere); the quality board shows rows 51 + 38
//   af3  a feature switch flipped in the panel persists (the page + the
//        app's /features) and is audited; flipped back
//   af4  suspend WITHOUT the "I am sure" tick changes nothing; with it the
//        user is signed out + blocked; the owner can't suspend himself;
//        audited; unblock -> the user signs in again
//   af5  the app as the owner: Settings shows the owner entries; every owner
//        screen loads with data in Bangla at 200 % text, no layout error
//   af6  owner enters gold + Bangladesh Bank USD in the panel -> the phone's
//        Today: values from the server with source + date in Bangla digits,
//        lakh grouping, live cricket, a 2 h-old football copy labelled stale
//   af7  sources fail: currency/cricket/weather down -> the last values stay
//        (nothing blanks); currency 40 h old -> "not responding — 40 h";
//        cricket 7 h old -> moved to "not connected" with the time; gold
//        unaffected; sources back -> fresh
//   af8  offline: Today keeps the last values with the offline note, no
//        crash, pull to refresh offline is honest; back online -> fresh;
//        Bangla 200 % with no layout error
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/admin/cost_flags_screen.dart';
import 'package:assisto/screens/admin/discover_manager_screen.dart';
import 'package:assisto/screens/admin/owner_pnl_screen.dart';
import 'package:assisto/screens/messenger/admin_moderation_screen.dart';
import 'package:assisto/screens/messenger/admin_users_screen.dart';
import 'package:assisto/screens/owner_analytics_screen.dart';
import 'package:assisto/screens/settings_screen.dart';
import 'package:assisto/screens/world/world_today_screen.dart';
import 'package:assisto/widgets/skeleton.dart';
import 'package:crypto/crypto.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

const _ownerPhone = '01700000077';
const _victimPhone = '01700000088';
const _totpRaw = 'assisto-ci-owner-2fa'; // public CI-only seed (seed_admin_feed)
const _secretMarker = 'ci-fake-sports-key-NEVER-SHOWN-5138';
const _flagKey = 'learning_certificate';
final _tag = 'AF${DateTime.now().millisecondsSinceEpoch % 100000}';

String _bnDigits(Object v) => '$v'
    .split('')
    .map((c) => '0123456789'.contains(c) ? '০১২৩৪৫৬৭৮৯'['0123456789'.indexOf(c)] : c)
    .join();

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)));

String _unescape(String s) => s
    .replaceAll('&quot;', '"')
    .replaceAll('&#x27;', "'")
    .replaceAll('&#39;', "'")
    .replaceAll('&lt;', '<')
    .replaceAll('&gt;', '>')
    .replaceAll('&amp;', '&');

// ------------------------------------------------------------- the browser
/// A tiny browser for the web Owner Admin: cookie jar, Django CSRF (form
/// token + Origin), the panel's own `_ot` token, no auto-redirects.
class _Web {
  final cookies = <String, String>{};
  DateTime? serverNow;

  Future<(int, String, String)> go(String method, String path,
      {List<MapEntry<String, String>>? form}) async {
    final uri = Uri.parse('${AppConfig.apiBase}$path');
    final hc = HttpClient()..connectionTimeout = const Duration(seconds: 10);
    try {
      final rq = await hc.openUrl(method, uri).timeout(const Duration(seconds: 15));
      rq.followRedirects = false;
      if (cookies.isNotEmpty) {
        rq.headers.set('Cookie', cookies.entries.map((e) => '${e.key}=${e.value}').join('; '));
      }
      rq.headers.set('Origin', '${uri.scheme}://${uri.authority}');
      rq.headers.set('Referer', uri.toString());
      if (form != null) {
        rq.headers.contentType =
            ContentType('application', 'x-www-form-urlencoded', charset: 'utf-8');
        // a fixed length, never chunked: Django's runserver drops a chunked
        // body (the CSRF token never arrived -> 403 on run 49723499720)
        final bytes = utf8.encode(form
            .map((e) => '${Uri.encodeQueryComponent(e.key)}=${Uri.encodeQueryComponent(e.value)}')
            .join('&'));
        rq.contentLength = bytes.length;
        rq.add(bytes);
      }
      final rs = await rq.close().timeout(const Duration(seconds: 30));
      for (final sc in rs.headers['set-cookie'] ?? const <String>[]) {
        final first = sc.split(';').first;
        final i = first.indexOf('=');
        if (i <= 0) continue;
        final name = first.substring(0, i).trim();
        final value = first.substring(i + 1).trim();
        final dead = value.isEmpty || value == '""' || sc.toLowerCase().contains('max-age=0');
        if (dead) {
          cookies.remove(name);
        } else {
          cookies[name] = value;
        }
      }
      serverNow = rs.headers.date ?? serverNow;
      final body = await rs.transform(utf8.decoder).join().timeout(const Duration(seconds: 30));
      return (rs.statusCode, body, rs.headers.value('location') ?? '');
    } finally {
      hc.close(force: true);
    }
  }

  static String? hidden(String html, String name) =>
      RegExp('name="$name" value="([^"]*)"').firstMatch(html)?.group(1);

  /// POST a panel form: Django's csrfmiddlewaretoken + the panel's _ot are
  /// taken from [page] (the page the form is on), like a browser.
  Future<(int, String, String)> post(String path, String page, List<MapEntry<String, String>> fields) {
    final f = <MapEntry<String, String>>[
      MapEntry('csrfmiddlewaretoken', hidden(page, 'csrfmiddlewaretoken') ?? ''),
      if (hidden(page, '_ot') != null) MapEntry('_ot', hidden(page, '_ot')!),
      ...fields,
    ];
    return go('POST', path, form: f);
  }
}

/// RFC 6238 TOTP (SHA-1, 6 digits, 30 s) for the CI owner's public seed.
String _totp(int counter) {
  final msg = ByteData(8)..setUint64(0, counter);
  final mac = Hmac(sha1, utf8.encode(_totpRaw)).convert(msg.buffer.asUint8List()).bytes;
  final off = mac[mac.length - 1] & 0x0f;
  final code = ((mac[off] & 0x7f) << 24 | mac[off + 1] << 16 | mac[off + 2] << 8 | mac[off + 3]) % 1000000;
  return code.toString().padLeft(6, '0');
}

_Web? _ownerWeb;

/// The owner's panel session (password -> 2FA), made once per run and reused.
Future<_Web> _owner(RFlow f) async {
  final cached = _ownerWeb;
  if (cached != null) {
    final (st, _, _) = await f.net(() => cached.go('GET', '/owner/?lang=bn'));
    if (st == 200) return cached;
  }
  final w = _Web();
  // runAsync swallows throws: the login returns its error text instead
  final String? err = await f.net(() async {
    var (st, page, loc) = await w.go('GET', '/owner/login?lang=bn');
    if (st != 200) return 'owner login page: HTTP $st';
    (st, page, loc) = await w.post('/owner/login', page, [
      const MapEntry('lang', 'bn'),
      const MapEntry('phone', _ownerPhone),
      const MapEntry('password', Seed.password),
    ]);
    if (st != 302 || loc != '/owner/2fa') return 'password step: HTTP $st -> $loc';
    var last = -1;
    for (var attempt = 0; attempt < 3; attempt++) {
      final (s2, mfa, _) = await w.go('GET', '/owner/2fa?lang=bn');
      if (s2 != 200) return '2FA page: HTTP $s2';
      final now = (w.serverNow ?? DateTime.now()).millisecondsSinceEpoch ~/ 1000;
      var counter = now ~/ 30;
      if (counter <= last) counter = last + 1;
      last = counter;
      final (s3, _, l3) = await w.post('/owner/2fa', mfa, [MapEntry('code', _totp(counter))]);
      if (s3 == 302 && l3 == '/owner/') return null;
      await Future<void>.delayed(const Duration(seconds: 31));
    }
    return 'the owner 2FA code was refused 3 times';
  });
  if (err != null) throw TestFailure(err);
  _ownerWeb = w;
  return w;
}

Future<String> _page(RFlow f, _Web w, String path) async {
  final (st, body, loc) = await f.net(() => w.go('GET', path));
  if (st != 200) throw TestFailure('GET $path -> HTTP $st $loc');
  return body;
}

// ------------------------------------------------------------- the app side
Future<String> _loginToken(RFlow f, String phone) async {
  final String tok = await f.net(() async {
    final c = ApiClient();
    final keep = AppConfig.deviceId;
    AppConfig.deviceId = 'af-harness-$phone';
    try {
      return (await c.login(identifier: phone, password: Seed.password)).token;
    } catch (_) {
      return '';
    } finally {
      AppConfig.deviceId = keep;
    }
  });
  if (tok.isEmpty) throw TestFailure('sign-in as $phone failed');
  return tok;
}

/// (status, json) of a raw API call — never throws on 4xx.
Future<(int, Map<String, dynamic>)> _raw(RFlow f, String method, String path,
    {String? token, Map<String, dynamic>? body}) {
  return f.net(() async {
    final hc = HttpClient()..connectionTimeout = const Duration(seconds: 10);
    try {
      final rq = await hc.openUrl(method, Uri.parse('${AppConfig.apiBase}/api/v1$path'));
      if (token != null) rq.headers.set('Authorization', 'Token $token');
      rq.headers.set('Accept-Language', 'bn');
      if (body != null) {
        rq.headers.contentType = ContentType.json;
        final bytes = utf8.encode(jsonEncode(body));
        rq.contentLength = bytes.length; // never chunked (runserver)
        rq.add(bytes);
      }
      final rs = await rq.close().timeout(const Duration(seconds: 30));
      final txt = await rs.transform(utf8.decoder).join();
      Map<String, dynamic> j = const {};
      try {
        final d = jsonDecode(txt);
        if (d is Map) j = d.cast<String, dynamic>();
      } catch (_) {}
      return (rs.statusCode, j);
    } finally {
      hc.close(force: true);
    }
  });
}

/// CI host blocks / unblocks the test backend (tools/reality/run_flows.sh).
Future<void> _net(RFlow f, String arg) async {
  final file = 'af_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
  final d = await f.tester.runAsync(() => f.h.outDir());
  final ack = File('${d!.path}/acks/$file');
  // ignore: avoid_print
  print('REALITY_NETSPEED $arg $file');
  final end = DateTime.now().add(const Duration(seconds: 40));
  while (DateTime.now().isBefore(end)) {
    await f.tester.pump(const Duration(milliseconds: 250));
    if (await f.tester.runAsync(() => ack.exists()) == true) break;
  }
  final off = arg == 'block';
  await f.eventually(off ? 'the backend is UNREACHABLE' : 'the backend answers again',
      () async => (await _reachable()) != off,
      seconds: off ? 30 : 60);
}

Future<bool> _reachable() async {
  final hc = HttpClient()..connectionTimeout = const Duration(seconds: 3);
  try {
    final req = await hc.getUrl(Uri.parse('${AppConfig.apiBase}/api/v1/features?fv=2'))
        .timeout(const Duration(seconds: 4));
    final res = await req.close().timeout(const Duration(seconds: 4));
    await res.drain<void>().timeout(const Duration(seconds: 4));
    return true;
  } catch (_) {
    return false;
  } finally {
    hc.close(force: true);
  }
}

Future<void> _online(RFlow f) async {
  if (!await f.net(_reachable)) await _net(f, 'unblock');
}

Future<void> _bangla(RFlow f) async {
  if (f.app.locale?.languageCode != 'bn') {
    await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
    await f.pumpFor(const Duration(seconds: 2));
  }
}

Future<void> _english(RFlow f) async {
  f.tester.platformDispatcher.clearTextScaleFactorTestValue();
  await f.backToHome();
  await f.net(() => f.app.setLocale(const Locale('en'), syncServer: false));
  await f.pumpFor(const Duration(seconds: 2));
}

void _noLayoutError(RFlow f, String where) {
  final e = f.tester.takeException();
  if (e != null) throw TestFailure('layout error ($where): ${'$e'.split('\n').first}');
}

Future<Map<String, dynamic>> _sim(RFlow f, Map<String, dynamic> body) async {
  final (st, j) = await _raw(f, 'POST', '/ci-e2e/world-sim', token: f.app.api.token, body: body);
  if (st != 200) throw TestFailure('world-sim $body -> HTTP $st $j');
  return j;
}

/// Every owner-only state / error title an owner screen can show.
List<String> get _refusals => [
      _bn.flagOwnerOnlyTitle, _bn.flagLoadErrorTitle, _bn.pnlOwnerOnlyTitle, _bn.loadFailed,
      _bn.analyticsOwnerOnlyTitle, _bn.analyticsErrorTitle, _bn.msgrModOwnerOnlyTitle,
      _bn.msgrModErrorTitle, _bn.msgrModAdminsOnlyTitle,
    ];

const _ownerOnlyApis = <(String, String)>[
  ('GET', '/admin/flags'), ('GET', '/admin/flags?probe=1'), ('POST', '/admin/flags/flip'),
  ('GET', '/admin/pricing'), ('GET', '/admin/pnl'), ('GET', '/admin/integrations'),
  ('GET', '/admin/moderation/queue'), ('GET', '/admin/users'), ('POST', '/admin/users/1/action'),
  ('GET', '/admin/discover/cards'), ('GET', '/admin/discover/meta'),
  ('GET', '/admin/photo-studio/pnl'), ('GET', '/analytics/dashboard'),
  ('GET', '/owner/buy-origins'), ('GET', '/owner/managed-managers'),
];

final _ownerScreens = <(String, Widget Function())>[
  ('cost-flags', () => const CostFlagsScreen()),
  ('pnl', () => const OwnerPnlScreen()),
  ('discover', () => const DiscoverManagerScreen()),
  ('analytics', () => const OwnerAnalyticsScreen()),
  ('users', () => const AdminUsersScreen()),
  ('moderation', () => const AdminModerationScreen()),
];

Future<void> _openToday(RFlow f) async {
  await f.backToHome();
  try {
    await f.openRoute('daily_today', settleSeconds: 3);
  } catch (e) {
    f.note('route failed ($e); pushed Today');
    await f.pushScreen(const WorldTodayScreen());
  }
  await f.waitFor(find.byType(WorldTodayScreen), seconds: 20, what: 'Today');
}

Future<void> _pullToRefresh(RFlow f) async {
  final list = find.descendant(of: find.byType(WorldTodayScreen), matching: find.byType(Scrollable)).first;
  for (var i = 0; i < 6; i++) {
    await f.tester.drag(list, const Offset(0, 900), warnIfMissed: false);
  }
  await f.tester.fling(list, const Offset(0, 700), 2000, warnIfMissed: false);
  await f.pumpFor(const Duration(seconds: 5));
}

Finder _card(String id) => find.byKey(ValueKey('uw_card_$id'));

/// Back to the top of Today (scrollToBuilt only scrolls DOWN: a card above
/// the current position was never found — run 49726671090).
Future<void> _top(RFlow f) async {
  final list = find.descendant(of: find.byType(WorldTodayScreen), matching: find.byType(Scrollable));
  if (list.evaluate().isEmpty) return;
  for (var i = 0; i < 8; i++) {
    await f.tester.drag(list.first, const Offset(0, 800), warnIfMissed: false);
    await f.tester.pump(const Duration(milliseconds: 200));
  }
  await f.pumpFor(const Duration(milliseconds: 800)); // let a pull-to-refresh finish
}

Future<void> _seeInCard(RFlow f, String id, String text, {double seconds = 20}) async {
  if (_card(id).evaluate().isEmpty) await _top(f);
  await f.scrollToBuilt(_card(id), seconds: seconds, what: 'card $id');
  final inCard = find.descendant(of: _card(id), matching: _sees(text));
  await f.scrollToBuilt(inCard, seconds: 10, what: '"$text" in card $id');
}

String _ownerFlagInfo = '';

void registerAdminFeedProofFlows() {
  // ------------------------------------------------------------ af1
  realityFlow('af1_normal_user_locked_out', 'Owner Admin',
      'A normal user: every owner/admin API refused, the web panel refuses the password, no owner entry in the app',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final tok = f.app.api.token ?? '';
    await f.step('every owner/admin API -> 401/403/404 for a normal user and for nobody', () async {
      final bad = <String>[];
      for (final (m, p) in _ownerOnlyApis) {
        for (final who in ['user', 'anon']) {
          final (st, j) = await _raw(f, m, p, token: who == 'user' ? tok : null, body: m == 'POST' ? {} : null);
          if (st < 400 || st >= 500) bad.add('$who $m $p -> $st');
          if (st == 200 && j.isNotEmpty) bad.add('$who $m $p returned data');
        }
      }
      f.note('${_ownerOnlyApis.length} owner APIs x 2 callers refused');
      if (bad.isNotEmpty) throw TestFailure('SECURITY: ${bad.join('; ')}');
    });
    await f.step('the web panel: the user\'s right password is refused; pages need a session', () async {
      final w = _Web();
      final (_, page, _) = await f.net(() => w.go('GET', '/owner/login?lang=bn'));
      final (st, body, loc) = await f.net(() => w.post('/owner/login', page, [
            const MapEntry('lang', 'bn'),
            const MapEntry('phone', Seed.phoneA),
            const MapEntry('password', Seed.password),
          ]));
      if (st == 302 || loc.isNotEmpty) throw TestFailure('SECURITY: a normal user passed the panel password step -> $loc');
      if (!RegExp(r'[ঀ-৿]').hasMatch(body)) throw TestFailure('the refusal is not in Bangla');
      for (final p in ['/owner/', '/owner/users', '/owner/features', '/owner/integrations', '/owner/quality']) {
        final (s2, _, l2) = await f.net(() => w.go('GET', p));
        if (s2 != 302 || l2 != '/owner/login') throw TestFailure('SECURITY: $p without a session -> $s2 $l2');
      }
    });
    await f.step('Settings shows NO owner entry to a normal user', () async {
      await f.pushScreen(const SettingsScreen(), settleSeconds: 5);
      await f.pumpFor(const Duration(seconds: 4));
      for (final s in [_bn.costFlagsTile, _bn.pnlTile, _bn.discoverMgrTile, _bn.settingsMsgrUsers]) {
        expect(find.text(s), findsNothing, reason: 'owner entry "$s" visible to a normal user');
      }
      expect(find.byKey(const ValueKey('settings_owner_analytics')), findsNothing);
      // scroll the whole page: never built anywhere
      final sc = find.byType(Scrollable).first;
      for (var i = 0; i < 12; i++) {
        await f.tester.drag(sc, const Offset(0, -600), warnIfMissed: false);
        await f.pumpFor(const Duration(milliseconds: 400));
        expect(find.text(_bn.costFlagsTile), findsNothing);
        expect(find.text(_bn.analyticsTitle), findsNothing);
      }
      await f.shot('af1-settings-no-owner-entry');
    });
    await f.step('an owner screen reached anyway says "owner only" and shows no data', () async {
      for (final (name, mk) in _ownerScreens) {
        await f.backToHome();
        await f.pushScreen(mk(), settleSeconds: 4);
        await f.pumpFor(const Duration(seconds: 3));
        final refused = _refusals.any((s) => find.text(s).evaluate().isNotEmpty);
        if (!refused) throw TestFailure('owner screen $name opened for a normal user without "owner only"');
        _noLayoutError(f, name);
      }
      await f.shot('af1-owner-only-state');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ af2
  realityFlow('af2_owner_every_page_bn', 'Owner Admin',
      'The owner signs in (password + 2FA); every nav page opens in Bangla, no error, no secret shown; quality board',
      (f) async {
    await f.home();
    await _online(f);
    late _Web w;
    await f.step('owner: password -> 2FA code -> the panel', () async {
      w = await _owner(f);
      final home = await _page(f, w, '/owner/?lang=bn');
      if (!home.contains('lang="bn"')) throw TestFailure('panel home is not Bangla');
    });
    await f.step('EVERY page of the nav: 200, Bangla, no error, no secret', () async {
      final home = await _page(f, w, '/owner/?lang=bn');
      final links = RegExp(r'href="(/owner/[^"#?]*)"')
          .allMatches(home)
          .map((m) => m.group(1)!)
          .where((h) => !h.startsWith('/owner/assets/') && h != '/owner/logout')
          .toSet()
          .toList()
        ..sort();
      if (links.length < 45) throw TestFailure('only ${links.length} nav pages found');
      final bad = <String>[];
      final slow = <String>[];
      for (final h in links) {
        final sw = Stopwatch()..start();
        final (st, body, loc) = await f.net(() => w.go('GET', '$h?lang=bn'));
        sw.stop();
        if (sw.elapsedMilliseconds > 3000) slow.add('$h ${sw.elapsedMilliseconds} ms');
        // speed-slow3 (row 51): the page that took 4.4 s, always on record
        if (h == '/owner/train-schedule') f.note('$h opened in ${sw.elapsedMilliseconds} ms');
        if (st != 200) {
          bad.add('$h -> HTTP $st $loc');
          continue;
        }
        if (!body.contains('lang="bn"') || !RegExp(r'[ঀ-৿]').hasMatch(body)) bad.add('$h not Bangla');
        if (body.contains('Server Error') || body.contains('Traceback')) bad.add('$h server error');
        if (body.contains(_secretMarker) || body.contains(_totpRaw)) bad.add('SECURITY: $h SHOWS A SECRET');
      }
      f.note('${links.length} Owner Admin pages opened in Bangla'
          '${slow.isEmpty ? '' : '; slow: ${slow.join(', ')}'}');
      if (bad.isNotEmpty) throw TestFailure(bad.join('; '));
    });
    await f.step('integrations: the sports keys are "working" but the key text never shows', () async {
      final html = await _page(f, w, '/owner/integrations?lang=bn');
      if (html.contains(_secretMarker)) throw TestFailure('SECURITY: the integrations page shows the key');
      if (!html.contains('sports_cricket') && !html.contains('CricketData')) {
        throw TestFailure('cricket integration missing from the page');
      }
    });
    await f.step('the quality board page shows rows 51 + 38', () async {
      final html = await _page(f, w, '/owner/quality?lang=bn');
      for (final s in ['Owner Admin', 'হোম লাইভ ফিড']) {
        if (!html.contains(s)) throw TestFailure('quality board lacks "$s"');
      }
    });
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ af3
  realityFlow('af3_flag_toggle_persist_audit', 'Owner Admin',
      'A feature switch flipped in the panel persists (page + app /features), is audited, flipped back',
      (f) async {
    await f.home();
    await _online(f);
    final w = await _owner(f);
    Future<(String, List<MapEntry<String, String>>, bool)> form() async {
      final page = await _page(f, w, '/owner/features?lang=bn');
      final m = RegExp('<form method="post" action="/owner/features/$_flagKey">(.*?)</form>', dotAll: true)
          .firstMatch(page);
      if (m == null) throw TestFailure('no form for $_flagKey');
      final html = m.group(1)!;
      final fields = <MapEntry<String, String>>[];
      var on = false;
      for (final i in RegExp(r'<input([^>]*)>').allMatches(html)) {
        final a = i.group(1)!;
        final name = RegExp(r'name="([^"]*)"').firstMatch(a)?.group(1);
        if (name == null || name == 'csrfmiddlewaretoken' || name == '_ot') continue;
        final value = _unescape(RegExp(r'value="([^"]*)"').firstMatch(a)?.group(1) ?? '');
        if (a.contains('type="checkbox"')) {
          final checked = RegExp(r'\schecked').hasMatch(a);
          if (name == 'enabled_all') on = checked;
          if (checked) fields.add(MapEntry(name, value));
        } else {
          fields.add(MapEntry(name, value));
        }
      }
      for (final s in RegExp(r'<select name="([^"]*)">(.*?)</select>', dotAll: true).allMatches(html)) {
        final sel = RegExp(r'<option value="([^"]*)"\s*selected').firstMatch(s.group(2)!)?.group(1);
        if (sel != null) fields.add(MapEntry(s.group(1)!, sel));
      }
      for (final t in RegExp(r'<textarea name="([^"]*)"[^>]*>(.*?)</textarea>', dotAll: true).allMatches(html)) {
        fields.add(MapEntry(t.group(1)!, _unescape(t.group(2)!)));
      }
      return (page, fields, on);
    }

    Future<bool?> appSees() async {
      final (st, j) = await _raw(f, 'GET', '/features?fv=2');
      if (st != 200) throw TestFailure('/features -> $st');
      final v = (j['features'] as Map?)?[_flagKey];
      return v is bool ? v : null;
    }

    Future<void> flip(bool to) async {
      final (page, fields, _) = await form();
      final next = [
        for (final e in fields)
          if (e.key != 'enabled_all') e,
        if (to) const MapEntry('enabled_all', '1'),
      ];
      final (st, _, loc) = await f.net(() => w.post('/owner/features/$_flagKey', page, next));
      if (st != 302) throw TestFailure('flag save -> HTTP $st $loc');
      final (_, _, nowOn) = await form();
      if (nowOn != to) throw TestFailure('the switch did not persist (page says $nowOn)');
      final seen = await appSees();
      if (seen != to) throw TestFailure('the app /features says $seen, expected $to');
    }

    late bool before;
    await f.step('read the switch + what the app sees', () async {
      final (_, fields, on) = await form();
      before = on;
      _ownerFlagInfo = 'before=$on fields=${fields.length}';
      f.note('$_flagKey "on for everyone" before: $on; app sees ${await appSees()}');
    });
    await f.step('flip it -> persists on the page and in the app\'s /features', () => flip(!before));
    await f.step('the audit log has the change (who + what)', () async {
      final html = await _page(f, w, '/owner/audit?lang=bn');
      if (!html.contains(_flagKey)) throw TestFailure('audit log has no $_flagKey entry');
    });
    await f.step('flip back -> as it was', () => flip(before));
    f.note(_ownerFlagInfo);
  }, timeout: const Duration(minutes: 5));

  // ------------------------------------------------------------ af4
  realityFlow('af4_suspend_needs_confirm_audited', 'Owner Admin',
      'Suspend without the "I am sure" tick changes nothing; with it the user is blocked; audited; unblock',
      (f) async {
    await f.home();
    await _online(f);
    final w = await _owner(f);
    late String victimTok;
    late int pk;
    late String detail;
    await f.step('the victim is signed in; the owner finds them by phone', () async {
      victimTok = await _loginToken(f, _victimPhone);
      final (st, _) = await _raw(f, 'GET', '/me', token: victimTok);
      if (st != 200) throw TestFailure('victim /me -> $st');
      final list = await _page(f, w, '/owner/users?lang=bn&q=$_victimPhone');
      final m = RegExp(r'href="/owner/users/(\d+)"').firstMatch(list);
      if (m == null) throw TestFailure('victim not found in Users');
      pk = int.parse(m.group(1)!);
      detail = await _page(f, w, '/owner/users/$pk?lang=bn');
      if (!detail.contains('name="confirm" value="1" required')) {
        throw TestFailure('the suspend form has no "I am sure" tick');
      }
    });
    await f.step('suspend WITHOUT the tick -> refused, nothing changed', () async {
      final (st, body, _) = await f.net(() => w.post('/owner/users/$pk/act', detail, [
            const MapEntry('kind', 'suspend'),
            const MapEntry('days', '3'),
            const MapEntry('reason', 'CI proof: no tick'),
          ]));
      if (st != 400 || !body.contains('নিশ্চিত')) throw TestFailure('no-tick suspend -> HTTP $st');
      final (s2, _) = await _raw(f, 'GET', '/me', token: victimTok);
      if (s2 != 200) throw TestFailure('the victim was signed out without a confirmation ($s2)');
    });
    await f.step('the owner cannot suspend himself', () async {
      final list = await _page(f, w, '/owner/users?lang=bn&q=$_ownerPhone');
      final m = RegExp(r'href="/owner/users/(\d+)"').firstMatch(list);
      if (m == null) throw TestFailure('owner not in Users');
      final page = await _page(f, w, '/owner/users/${m.group(1)}?lang=bn');
      final (st, _, _) = await f.net(() => w.post('/owner/users/${m.group(1)}/act', page, [
            const MapEntry('kind', 'suspend'),
            const MapEntry('days', '1'),
            const MapEntry('reason', 'CI proof'),
            const MapEntry('confirm', '1'),
          ]));
      if (st == 302) throw TestFailure('SECURITY: the owner suspended his own account');
    });
    await f.step('suspend WITH the tick -> signed out, sign-in refused with the reason', () async {
      final (st, _, loc) = await f.net(() => w.post('/owner/users/$pk/act', detail, [
            const MapEntry('kind', 'suspend'),
            const MapEntry('days', '3'),
            const MapEntry('reason', 'CI proof: suspended'),
            const MapEntry('confirm', '1'),
          ]));
      if (st != 302) throw TestFailure('suspend -> HTTP $st $loc');
      final (s2, _) = await _raw(f, 'GET', '/me', token: victimTok);
      if (s2 != 401) throw TestFailure('the suspended user\'s session still works ($s2)');
      final (s3, j3) = await _raw(f, 'POST', '/auth/login',
          body: {'identifier': _victimPhone, 'password': Seed.password});
      if (s3 != 403 || j3['reason'] != 'account_blocked') throw TestFailure('suspended sign-in -> $s3 $j3');
    });
    await f.step('the audit log has the refused try AND the suspension', () async {
      final html = await _page(f, w, '/owner/audit?lang=bn');
      if (!html.contains('user.suspend') || !html.contains('user:$pk')) {
        throw TestFailure('suspension not in the audit log');
      }
    });
    await f.step('unblock -> the user signs in again', () async {
      final page = await _page(f, w, '/owner/users/$pk?lang=bn');
      final (st, _, _) = await f.net(() => w.post('/owner/users/$pk/act', page, [
            const MapEntry('kind', 'unblock'),
            const MapEntry('reason', 'CI proof: done'),
          ]));
      if (st != 302) throw TestFailure('unblock -> HTTP $st');
      await _loginToken(f, _victimPhone);
    });
  }, timeout: const Duration(minutes: 5));

  // ------------------------------------------------------------ af5
  realityFlow('af5_owner_app_screens_bn200', 'Owner Admin',
      'The app as the owner: Settings shows the owner entries; every owner screen loads in Bangla at 200 %',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final mine = f.app.api.token;
    final ownerTok = await _loginToken(f, _ownerPhone);
    f.app.api.token = ownerTok; // the app talks as the owner (restored below)
    try {
      await f.step('Settings shows the owner entries', () async {
        await f.backToHome();
        await f.pushScreen(const SettingsScreen(), settleSeconds: 5);
        await f.scrollToBuilt(find.text(_bn.costFlagsTile), seconds: 25, what: 'cost & flags entry');
        await f.scrollToBuilt(find.text(_bn.pnlTile), what: 'P&L entry');
        await f.backToHome();
        await f.pushScreen(const SettingsScreen(), settleSeconds: 5);
        await f.scrollToBuilt(find.byKey(const ValueKey('settings_owner_analytics')), seconds: 25,
            what: 'owner analytics entry');
        await f.shot('af5-settings-owner');
      });
      await f.step('every owner screen loads with data, Bangla, 200 % text, no layout error', () async {
        f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
        for (final (name, mk) in _ownerScreens) {
          await f.backToHome();
          await f.pushScreen(mk(), settleSeconds: 4);
          await f.eventually('$name loaded', () async => find.byType(SkeletonList).evaluate().isEmpty,
              seconds: 25);
          await f.pumpFor(const Duration(seconds: 1));
          final shown = _refusals.where((s) => find.text(s).evaluate().isNotEmpty).toList();
          if (shown.isNotEmpty) throw TestFailure('owner screen $name shows "${shown.first}"');
          _noLayoutError(f, name);
          await f.shot('af5-$name-200');
        }
      });
    } finally {
      f.app.api.token = mine;
      f.tester.platformDispatcher.clearTextScaleFactorTestValue();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

  // ------------------------------------------------------------ af6
  realityFlow('af6_today_server_values_bn', 'Home Today feed',
      'Owner enters gold + BB dollar; Today shows server values with source + time in Bangla digits; live cricket; stale football labelled',
      (f) async {
    await f.home();
    await _online(f);
    await _sim(f, {'op': 'up'});
    final w = await _owner(f);
    await f.step('Today first: gold "not entered yet" (nothing invented)', () async {
      await _bangla(f);
      await _openToday(f);
      await f.scrollToBuilt(_sees(_bn.uwNotConnectedTitle), what: 'not connected list');
      await f.scrollToBuilt(_sees('${_bn.uwCardGold} — ${_bn.uwOfficialNotEntered}'), what: 'gold not entered');
      await f.shot('af6-gold-not-entered');
    });
    await f.step('the owner types gold 22K 152500 + Bangladesh Bank USD 122.35 (audited)', () async {
      for (final (k, v) in [('gold_22k', '152500'), ('fx_usd_bb', '122.35')]) {
        final page = await _page(f, w, '/owner/world?lang=bn');
        final (st, _, loc) = await f.net(() => w.post('/owner/world', page,
            [const MapEntry('action', 'value'), MapEntry('key', k), MapEntry('value', v)]));
        if (st != 302) throw TestFailure('$k save -> HTTP $st $loc');
      }
      final audit = await _page(f, w, '/owner/audit?lang=bn');
      if (!audit.contains('world:value:gold_22k')) throw TestFailure('gold edit not audited');
    });
    late Map<String, dynamic> cards;
    await f.step('the server: every value has a source and a time', () async {
      final (st, j) = await _raw(f, 'GET', '/world/today', token: f.app.api.token);
      if (st != 200) throw TestFailure('/world/today -> $st');
      cards = (j['cards'] as Map).cast<String, dynamic>();
      for (final id in ['currency', 'gold', 'cricket', 'football', 'weather']) {
        final c = (cards[id] as Map?)?.cast<String, dynamic>();
        if (c == null) throw TestFailure('no $id card: ${j['hidden']}');
        if ('${c['source'] ?? ''}'.isEmpty) throw TestFailure('$id has no source');
        if ('${c['fetched_at'] ?? c['updated'] ?? ''}'.isEmpty) throw TestFailure('$id has no time');
      }
      final g = (cards['gold'] as Map)['rows'] as List;
      if ((g.first as Map)['bdt'] != 152500) throw TestFailure('gold on the server: $g');
      if ((cards['football'] as Map)['stale'] != true) throw TestFailure('2 h-old football not stale');
    });
    await f.step('the phone: gold ৳১,৫২,৫০০ with BAJUS + today\'s date in Bangla digits', () async {
      await f.backToHome();
      await _openToday(f);
      await _pullToRefresh(f);
      await _seeInCard(f, 'gold', '৳১,৫২,৫০০');
      await _seeInCard(f, 'gold', 'বাজুস');
      final d = DateTime.now().toUtc().add(const Duration(hours: 6));
      await _seeInCard(f, 'gold', _bnDigits(d.day));
      await f.shot('af6-gold');
    });
    await f.step('currency: Bangladesh Bank ৳১২২.৩৫ (official) + market rate with source', () async {
      await _seeInCard(f, 'currency', _bn.uwFxOfficialUsd);
      await _seeInCard(f, 'currency', '৳১২২.৩৫');
      await _seeInCard(f, 'currency', '৳১২৩.৭১');
      await _seeInCard(f, 'currency', 'ExchangeRate-API');
      await f.shot('af6-currency');
    });
    await f.step('cricket live (Bangla-digit score) + football 2 h old labelled stale', () async {
      await _seeInCard(f, 'cricket', 'Bangladesh vs Sri Lanka');
      await _seeInCard(f, 'cricket', '২০৫/৪');
      await _seeInCard(f, 'cricket', 'CricketData.org');
      await _seeInCard(f, 'football', 'Abahani');
      await _seeInCard(f, 'football', '২-১');
      await _top(f);
      await f.scrollToBuilt(find.byKey(const ValueKey('uw_stale_football')), what: 'football stale line');
      final line = f.tester.widget<Text>(find.descendant(
          of: find.byKey(const ValueKey('uw_stale_football')), matching: find.byType(Text)));
      f.note('football: ${line.data}');
      expect(line.data, contains(_bn.uwAgoHours('২')));
      await f.shot('af6-sports');
    });
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ af7
  realityFlow('af7_failing_source_keeps_others', 'Home Today feed',
      'Sources fail: last values stay (nothing blanks), old ones labelled with the time; gold unaffected; back -> fresh',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    try {
      await f.step('currency, cricket and weather sources DOWN -> refresh fails, nothing blanks', () async {
        await _sim(f, {'op': 'down', 'sources': ['fx', 'cricket', 'weather']});
        final r = await _sim(f, {'op': 'refresh'});
        if (r['fx'] != false || r['cricket'] != false) throw TestFailure('the fake sources did not fail: $r');
        await _openToday(f);
        await _pullToRefresh(f);
        await _top(f);
        for (final id in ['weather', 'currency', 'gold', 'cricket', 'football']) { // screen order
          await f.scrollToBuilt(_card(id), what: 'card $id still there');
        }
        await _seeInCard(f, 'currency', '৳১২৩.৭১');
        await _seeInCard(f, 'gold', '৳১,৫২,৫০০');
        await f.shot('af7-sources-down-values-kept');
      });
      await f.step('currency last good 40 h ago -> "not responding — 40 h ago" on the card', () async {
        await _sim(f, {'op': 'age', 'slug': 'fx_usd', 'minutes': 40 * 60});
        await _pullToRefresh(f);
        await _top(f);
        await f.scrollToBuilt(find.byKey(const ValueKey('uw_stale_currency')), what: 'currency stale line');
        final line = f.tester.widget<Text>(find.descendant(
            of: find.byKey(const ValueKey('uw_stale_currency')), matching: find.byType(Text)));
        expect(line.data, _bn.uwSourceStaleAgo(_bn.uwAgoHours('৪০')));
        await _seeInCard(f, 'currency', '৳১২৩.৭১');
        await f.shot('af7-currency-40h');
      });
      await f.step('cricket last good 7 h ago -> not shown as live; "not connected" says since when', () async {
        await _sim(f, {'op': 'age', 'slug': 'sports_cricket', 'minutes': 7 * 60});
        await _pullToRefresh(f);
        await _top(f);
        expect(_card('cricket'), findsNothing);
        await f.scrollToBuilt(
            _sees('${_bn.uwCardCricket} — ${_bn.uwSourceDownSince(_bn.uwAgoHours('৭'))}'),
            what: 'cricket down since 7 h');
        await _seeInCard(f, 'gold', '৳১,৫২,৫০০');
        await f.shot('af7-cricket-7h');
      });
    } finally {
      await _sim(f, {'op': 'up'});
    }
    await f.step('sources back -> fresh values, no stale line', () async {
      final r = await _sim(f, {'op': 'refresh'});
      if (r['fx'] != true || r['cricket'] != true) throw TestFailure('refresh after up: $r');
      await _pullToRefresh(f);
      await _top(f);
      await f.scrollToBuilt(_card('cricket'), what: 'cricket back');
      expect(find.byKey(const ValueKey('uw_stale_currency')), findsNothing);
      await f.shot('af7-back');
    });
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ af8
  realityFlow('af8_offline_last_values_bn200', 'Home Today feed',
      'Offline: Today keeps the last values with the offline note, no crash; back online fresh; Bangla 200 %',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    await f.step('online copy saved', () async {
      await _openToday(f);
      await _pullToRefresh(f);
      await _seeInCard(f, 'gold', '৳১,৫২,৫০০');
    });
    try {
      await f.step('NO network: reopen Today -> the last values + the offline note, no crash', () async {
        await _net(f, 'block');
        await f.backToHome();
        await f.pushScreen(const WorldTodayScreen(), settleSeconds: 2);
        await f.waitFor(find.byKey(const ValueKey('uw_offline_copy')), seconds: 40, what: 'offline note');
        await _seeInCard(f, 'gold', '৳১,৫২,৫০০');
        await _seeInCard(f, 'currency', '৳১২৩.৭১');
        await _top(f);
        await f.scrollToBuilt(_card('cricket'), what: 'cricket kept');
        _noLayoutError(f, 'offline');
        await f.shot('af8-offline-copy');
      });
      await f.step('pull to refresh offline -> honest note, still no blank', () async {
        await _pullToRefresh(f);
        expect(find.byKey(const ValueKey('uw_offline_copy')), findsOneWidget);
        await _seeInCard(f, 'gold', '৳১,৫২,৫০০');
      });
    } finally {
      await _net(f, 'unblock');
    }
    await f.step('back online -> pull to refresh -> the offline note is gone', () async {
      for (var i = 0; i < 4 && find.byKey(const ValueKey('uw_offline_copy')).evaluate().isNotEmpty; i++) {
        await _pullToRefresh(f);
      }
      expect(find.byKey(const ValueKey('uw_offline_copy')), findsNothing);
    });
    await f.step('Bangla 200 %: every card, no layout error', () async {
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      await f.pumpFor(const Duration(seconds: 2));
      await _top(f);
      for (final id in ['prayer', 'weather', 'currency', 'gold', 'fuel', 'cricket', 'football']) {
        await f.scrollToBuilt(_card(id), what: 'card $id at 200 %');
        _noLayoutError(f, id);
      }
      await f.shot('af8-today-200');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));
}
