// home-slownet (REMAINING_WORK P1 #10, quality board row 5): Home on a REAL
// slow / dead / missing network, on the emulator, against the throw-away
// backend. The host shapes the network (tools/reality/run_flows.sh):
//   REALITY_NETSPEED gprs     64 kbit/s + 300 ms each way (netem on :8700)
//   REALITY_NETSPEED flaky    200 kbit/s, 300±100 ms, 10 % packets lost
//   REALITY_NETSPEED blackhole packets to :8700 silently DROPPED: the
//                              emulator's NAT still accepts the connection,
//                              then no byte ever comes back (weak cell,
//                              captive Wi-Fi) — the case that used to hang
//   REALITY_NETSPEED full     everything back to normal
//   REALITY_NET off|on        real airplane mode
//
// What is proven, by the UI and by the server's own rows:
//   * cold start on 2G and with NO network: Home (header, Discover, Ask card)
//     opens, the badge counts are the last ones seen (not 0), no spinner, no
//     raw error text; the Offline strip goes away BY ITSELF when the network
//     is back and the badges are fetched again;
//   * the home chat on 2G + packet loss: one question = one answer = one
//     saved turn on the server;
//   * black-holed network: the chat never spins for ever — "not sent", the
//     text kept, Send is back; text typed and the unsent message survive
//     leaving the chat; back online, Send again = exactly ONE saved turn.
//
// e2e.yml group "start+homenet". Test accounts only — never the live server.
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/push/push_service.dart' show appNavigatorKey;
import 'package:assisto/screens/home_v2/home_v2_header.dart';
import 'package:assisto/state.dart' show Settings;

import '../support/harness.dart';

final _tag = DateTime.now().millisecondsSinceEpoch % 100000;

/// Ask the CI host for a network change and wait for its ack.
Future<void> _host(RFlow f, String cmd, String arg) async {
  final file = '${cmd.toLowerCase()}_${arg}_$_tag';
  final d = await f.tester.runAsync(() => f.h.outDir());
  final ack = File('${d!.path}/acks/$file');
  // ignore: avoid_print
  print('REALITY_$cmd $arg $file');
  final end = DateTime.now().add(const Duration(seconds: 40));
  while (DateTime.now().isBefore(end)) {
    await f.tester.pump(const Duration(milliseconds: 250));
    if (await f.tester.runAsync(() => ack.exists()) == true) return;
  }
  throw TestFailure('host never acked $cmd $arg');
}

/// Does the backend answer an HTTP request within [s] seconds right now?
Future<bool> _answers({int s = 4}) async {
  final hc = HttpClient()..connectionTimeout = Duration(seconds: s);
  try {
    final rq = await hc.getUrl(Uri.parse('${AppConfig.apiBase}${AppConfig.apiPrefix}/health'))
        .timeout(Duration(seconds: s));
    final rs = await rq.close().timeout(Duration(seconds: s));
    await rs.drain<void>().timeout(Duration(seconds: s));
    return true;
  } catch (_) {
    return false;
  } finally {
    hc.close(force: true);
  }
}

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'en';
  return c;
}

/// The server's saved home turns whose user text is exactly [text].
Future<int> _savedTurns(ApiClient api, String text) async {
  var n = 0;
  for (final s in await api.chatSessions()) {
    final id = '${s['id']}';
    for (final m in await api.chatMessages(id)) {
      if (m['role'] == 'user' && '${m['text']}'.trim() == text) n++;
    }
  }
  return n;
}

Finder _rawErrors() => find.byWidgetPredicate((w) {
      final s = w is Text
          ? (w.data ?? w.textSpan?.toPlainText() ?? '')
          : (w is RichText ? w.text.toPlainText() : '');
      return s.contains('Exception') ||
          s.contains('Failed host lookup') ||
          s.contains('Connection reset') ||
          s.contains('Connection refused') ||
          s.contains('Connection closed');
    });

void _expectCalmHome(RFlow f, String when) {
  if (_rawErrors().evaluate().isNotEmpty) {
    throw TestFailure('$when: raw error text on screen');
  }
  if (find.byType(CircularProgressIndicator).hitTestable().evaluate().isNotEmpty) {
    throw TestFailure('$when: a spinner is still turning on Home');
  }
  f.expectVisible(find.byKey(const ValueKey('hv2_ask')), '$when: Ask Assisto card');
  f.expectVisible(find.text(f.t.discoverTitle), '$when: Discover');
}

HomeV2Header? _header() {
  final e = find.byType(HomeV2Header).evaluate();
  return e.isEmpty ? null : e.first.widget as HomeV2Header;
}

/// Close every screen and start the app again (a fresh AppState that
/// re-reads the phone's storage), timing first Home.
Future<int> _coldStart(RFlow f) async {
  appNavigatorKey.currentState?.popUntil((r) => r.isFirst);
  await f.pumpFor(const Duration(seconds: 1));
  final sw = Stopwatch()..start();
  await f.h.boot(f.tester, settleSeconds: 0);
  await f.home();
  return sw.elapsedMilliseconds;
}

Future<void> _ask(RFlow f, String q) async {
  await f.enter(q, label: f.t.inputHint);
  await f.tapSend(settleSeconds: 0.5);
}

/// Pump real frames until [cond] holds on screen (UI only; never a backend
/// call inside), else fail with [what].
Future<void> _until(RFlow f, String what, bool Function() cond, {double seconds = 30}) async {
  final end = DateTime.now().add(Duration(milliseconds: (seconds * 1000).round()));
  while (DateTime.now().isBefore(end)) {
    if (cond()) return;
    await f.pumpFor(const Duration(milliseconds: 400));
  }
  if (!cond()) throw TestFailure('never happened: $what');
}

/// The chat is done with the turn: Send is back (no Stop, no spinner).
Future<void> _turnSettles(RFlow f, String what, {double seconds = 120}) async {
  await f.pumpFor(const Duration(seconds: 1));
  await _until(f, what, () =>
      find.byTooltip(f.t.send).evaluate().isNotEmpty &&
      find.byKey(const ValueKey('home-stop')).evaluate().isEmpty,
      seconds: seconds);
}

void registerHomeSlownetFlows() {
  realityFlow('homenet_slow_dead_offline', 'Home',
      'Home on 2G / packet loss / black-holed / no network: cold start from the phone, no endless spinner, honest offline, auto-recovery, chat never double-sends or loses text',
      (f) async {
    if (const String.fromEnvironment('REALITY_SHOT_MODE') == 'inapp') {
      f.skip('real phones (Test Lab): no host to shape the network');
    }
    for (var i = 0; i < 40 && f.app.loading; i++) {
      await f.pumpFor(const Duration(milliseconds: 250));
    }
    if (!f.app.loggedIn || !f.app.onboarded) {
      await f.step('A signs in (test account)', () async {
        if (f.app.locale?.languageCode != 'en') {
          await f.net(() => f.app.setLocale(const Locale('en')));
        }
        if (!f.app.loggedIn) {
          await f.net(() => f.app.login(identifier: Seed.phoneA, password: Seed.password));
        }
        await f.net(() => Settings.setBool('onboarded', true));
        f.app.markOnboarded();
        await f.pumpFor(const Duration(seconds: 3));
      });
    }
    await f.home();
    if (!f.isHomeV2) f.skip('home_v2 is off on this build');
    final api = _apiA(f);
    int? notifOnline;
    int? circleOnline;

    await f.step('online: Home loads its badge counts (the phone keeps a copy)', () async {
      final mark = f.httpMark;
      await _until(f, 'GET /home/badges answered', () =>
          f.h.recorder.hits.skip(mark).any((h) => h.path == '/home/badges' && h.status == 200) ||
          f.h.recorder.hits.any((h) => h.path == '/home/badges' && h.status == 200));
      await f.pumpFor(const Duration(seconds: 2));
      notifOnline = _header()?.notifUnseen;
      circleOnline = _header()?.circleUnread;
      f.note('online badges: notif=$notifOnline circle=$circleOnline');
      _expectCalmHome(f, 'online');
      await f.shot('online-home');
    });

    await f.step('2G (64 kbit/s, 300 ms): cold start -> Home from the phone, no spinner', () async {
      await _host(f, 'NETSPEED', 'gprs');
      final ms = await _coldStart(f);
      f.note('2G cold start -> Home: $ms ms');
      await f.pumpFor(const Duration(seconds: 10));
      _expectCalmHome(f, '2G');
      if (_header()?.notifUnseen != notifOnline || _header()?.circleUnread != circleOnline) {
        throw TestFailure('2G: badges ${_header()?.notifUnseen}/${_header()?.circleUnread}, '
            'expected the last counts $notifOnline/$circleOnline');
      }
      await f.shot('2g-home');
    });

    final q1 = 'Slow net question one $_tag';
    await f.step('2G + 10 % packet loss: one question -> one answer -> ONE saved turn', () async {
      await _host(f, 'NETSPEED', 'flaky');
      await f.openHomeChat();
      final sw = Stopwatch()..start();
      await _ask(f, q1);
      await _turnSettles(f, 'the 2G answer arrives');
      f.note('flaky 2G question -> answer: ${sw.elapsedMilliseconds} ms');
      if (find.byKey(const ValueKey('aibar_send_again')).evaluate().isNotEmpty) {
        throw TestFailure('flaky 2G: the question was reported as not sent');
      }
      if (_rawErrors().evaluate().isNotEmpty) throw TestFailure('flaky 2G: raw error text');
      await f.shot('flaky-answer');
      await _host(f, 'NETSPEED', 'full');
      final n = await f.net(() => _savedTurns(api, q1));
      if (n != 1) throw TestFailure('server saved $n turns for one question (want 1)');
    });

    final q2 = 'Black hole question two $_tag';
    await f.step('black-holed network: the chat ends in "not sent" (text kept), never spins for ever', () async {
      await _host(f, 'NETSPEED', 'blackhole');
      await f.eventually('the backend is black-holed', () async => !(await _answers()),
          seconds: 30);
      final sw = Stopwatch()..start();
      await _ask(f, q2);
      await f.waitFor(find.text(f.t.aibarNotSentOffline), seconds: 120,
          what: '"No internet — your message is kept"');
      f.note('black hole: "not sent" after ${sw.elapsedMilliseconds} ms');
      if (sw.elapsedMilliseconds > 100000) {
        throw TestFailure('black hole: "not sent" took ${sw.elapsedMilliseconds} ms');
      }
      f.expectVisible(find.text(q2), 'the unsent text in its bubble');
      f.expectVisible(find.byKey(const ValueKey('aibar_send_again')), 'Send again');
      f.expectVisible(find.byTooltip(f.t.send), 'Send is back');
      if (_rawErrors().evaluate().isNotEmpty) throw TestFailure('black hole: raw error text');
      await f.shot('blackhole-not-sent');
    });

    await f.step('black hole: leave the chat -> Home calm; reopen -> the unsent text is in the box', () async {
      await f.backToHome();
      await f.pumpFor(const Duration(seconds: 2));
      _expectCalmHome(f, 'black hole');
      await f.shot('blackhole-home');
      // (not f.openHomeChat(): it waits for the EMPTY box's hint text)
      final ask = find.byKey(const ValueKey('hv2_ask'));
      await f.tester.ensureVisible(ask);
      await f.tap(ask, settleSeconds: 3);
      await f.waitFor(find.byType(TextField), seconds: 25, what: 'home chat input');
      await f.pumpFor(const Duration(seconds: 1));
      final field = find.byType(TextField).evaluate().map((e) => e.widget as TextField);
      if (!field.any((t) => t.controller?.text == q2)) {
        throw TestFailure('the unsent message was lost when leaving the chat');
      }
      await f.shot('blackhole-draft-back');
    });

    await f.step('network back: Send -> exactly ONE saved turn for the unsent message', () async {
      await _host(f, 'NETSPEED', 'full');
      await f.eventually('the backend answers again', () => _answers(), seconds: 60);
      await f.tapSend(settleSeconds: 0.5);
      await _turnSettles(f, 'the answer after the network came back', seconds: 90);
      if (find.byKey(const ValueKey('aibar_send_again')).evaluate().isNotEmpty) {
        throw TestFailure('online again: still "not sent"');
      }
      final n = await f.net(() => _savedTurns(api, q2));
      if (n != 1) throw TestFailure('server saved $n turns for the unsent message (want 1)');
      await f.shot('online-again-answer');
    });

    await f.step('airplane mode: cold start -> Home + last counts + Offline strip, no spinner', () async {
      await f.backToHome();
      await _host(f, 'NET', 'off');
      await f.eventually('the backend is unreachable', () async => !(await _answers()),
          seconds: 30);
      final ms = await _coldStart(f);
      f.note('airplane cold start -> Home: $ms ms');
      if (!f.app.loggedIn) throw TestFailure('offline start showed the login screen');
      await f.waitFor(find.byKey(const Key('offline-strip')), seconds: 30, what: 'Offline strip');
      await f.pumpFor(const Duration(seconds: 5));
      _expectCalmHome(f, 'airplane');
      if (_header()?.notifUnseen != notifOnline || _header()?.circleUnread != circleOnline) {
        throw TestFailure('offline: badges ${_header()?.notifUnseen}/${_header()?.circleUnread}, '
            'expected the last counts $notifOnline/$circleOnline');
      }
      await f.shot('airplane-home');
    });

    await f.step('airplane mode off: the strip goes by itself and the badges are fetched again', () async {
      final mark = f.httpMark;
      await _host(f, 'NET', 'on');
      await _until(f, 'the Offline strip is gone (no app resume, no tap)',
          () => find.byKey(const Key('offline-strip')).evaluate().isEmpty, seconds: 90);
      await _until(f, 'Home re-fetched its badges after the reconnect', () =>
          f.h.recorder.hits.skip(mark).any((h) => h.path == '/home/badges' && h.status == 200));
      _expectCalmHome(f, 'back online');
      await f.shot('back-online-home');
    });
  }, timeout: const Duration(minutes: 20));
}
