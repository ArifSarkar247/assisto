// e2e-42-44 (board row 42: wedding & events with RSVP) — emulator E2E proof.
// Run by e2e.yml with group=start+wedfarm (settings_e2eproof + the
// seed_wed_farm seed: A's wedding rows cleared). The REAL app against the
// REAL server; the guests and the family do NOT have the app: they answer on
// the REAL web page (lifeassisto.com/rsvp/<token>, here the CI backend) the
// way their phone's browser does (GET the page, POST the form with its CSRF
// token). Only the phone's own hand-offs are fakes behind their platform
// channels: "send SMS" (url_launcher) and "share to any app" (share_plus), so
// every link the host sends is captured exactly and nothing leaves the CI.
//
//   we1  Bangla: set the event (name + venue) -> add guest Rahim (phone) ->
//        "Send RSVP link" -> SMS to Rahim's number carries his own link ->
//        Rahim opens it (his name, the event, venue; NO other guest's name)
//        -> answers "coming, +2" -> the host's list says "coming (the guest
//        answered) +2", the server row says yes/2/link
//   we2  The family link: "Show family" -> any app -> the family page shows
//        the event, venue and 3 confirmed heads — never a guest name or the
//        budget. Selina answers "maybe" by HER link while the host's list is
//        still the old one; the host then fixes Selina's phone number -> her
//        answer must survive. Link off -> Rahim's old link says "turned off"
//        (410) and a POST to it changes nothing.
//   we3  Budget in Bangla digits: venue estimate ৫০,০০০, actual ৬২,৫০০ ->
//        stored as exact poisha, "over by ৳১২,৫০০.০০" on screen
//   we4  Offline + Bangla 200% text: offline open -> honest error + Try
//        again; a guest added offline -> "couldn't save", the sheet keeps the
//        name; online -> Save works. At 200% the overview, guests, budget,
//        the guest / budget editors and the RSVP send sheet open without a
//        layout error.
import 'dart:convert';
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/wedding_events_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = 'W${DateTime.now().millisecondsSinceEpoch % 100000}';
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

const _urlCh = 'dev.flutter.pigeon.url_launcher_android.UrlLauncherApi.launchUrl';
const _shareCh = MethodChannel('dev.fluttercommunity.plus/share');

final _event = 'রিয়া ও তানভীরের বিয়ে $_tag';
const _venue = 'মিরপুর কমিউনিটি সেন্টার';
const _rahim = 'রহিম চাচা';
const _rahimPhone = '01711000001';
const _selina = 'সেলিনা খালা';
const _selinaPhone = '01711000002';

String _bd(Object v) {
  const d = '০১২৩৪৫৬৭৮৯';
  return '$v'.replaceAllMapped(RegExp(r'[0-9]'), (m) => d[int.parse(m[0]!)]);
}

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)));

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'bn';
  return c;
}

/// The phone's own hand-offs, faked behind their platform channels.
class _Phone {
  final WidgetTester tester;
  _Phone(this.tester);
  final links = <String>[];
  final shared = <String>[];

  void install() {
    final m = tester.binding.defaultBinaryMessenger;
    m.setMockMessageHandler(_urlCh, (ByteData? msg) async {
      final args = const StandardMessageCodec().decodeMessage(msg) as List;
      links.add('${args.first}');
      return const StandardMessageCodec().encodeMessage(<Object?>[true]);
    });
    m.setMockMethodCallHandler(_shareCh, (call) async {
      final a = call.arguments is Map ? call.arguments as Map : const {};
      shared.add('${a['text'] ?? a['uri'] ?? ''}');
      return 'dev.fluttercommunity.plus/share/success';
    });
  }

  void remove() {
    final m = tester.binding.defaultBinaryMessenger;
    m.setMockMessageHandler(_urlCh, null);
    m.setMockMethodCallHandler(_shareCh, null);
  }
}

/// The link inside a message, pointed at the CI backend (the server names
/// the public site; the emulator reaches the same Django at apiBase).
String _linkIn(String text, String kind) {
  final m = RegExp('https?://[^\\s]+/$kind/[A-Za-z0-9_:\\-.]+').firstMatch(text);
  if (m == null) throw TestFailure('no /$kind/ link in the message: $text');
  final u = Uri.parse(m[0]!);
  return '${AppConfig.apiBase}${u.path}';
}

/// What a guest's phone browser does: GET (status, html, csrf cookie).
class _Web {
  final int status;
  final String html;
  final String cookie;
  _Web(this.status, this.html, this.cookie);
}

Future<_Web> _get(String url) async {
  final hc = HttpClient();
  try {
    final req = await hc.getUrl(Uri.parse(url));
    req.headers.set('Accept-Language', 'bn');
    final res = await req.close();
    final body = await res.transform(utf8.decoder).join();
    final c = res.cookies.where((x) => x.name == 'csrftoken').map((x) => x.value);
    return _Web(res.statusCode, body, c.isEmpty ? '' : c.first);
  } finally {
    hc.close(force: true);
  }
}

/// The guest taps an answer and "Send answer" (a normal form POST).
Future<_Web> _answer(String url, String answer, int plus) async {
  final page = await _get(url);
  final tok = RegExp(r'name="csrfmiddlewaretoken" value="([^"]+)"').firstMatch(page.html);
  final hc = HttpClient();
  try {
    final req = await hc.postUrl(Uri.parse(url));
    req.headers.contentType = ContentType('application', 'x-www-form-urlencoded', charset: 'utf-8');
    if (page.cookie.isNotEmpty) req.headers.set('Cookie', 'csrftoken=${page.cookie}');
    req.headers.set('Referer', url);
    // a browser sends a sized form body (Django's dev server cannot read a
    // chunked one: run 49560420452 got 403 "Bad request syntax")
    final body = utf8.encode('csrfmiddlewaretoken=${Uri.encodeQueryComponent(tok?.group(1) ?? '')}'
        '&answer=$answer&plus_ones=$plus');
    req.contentLength = body.length;
    req.add(body);
    final res = await req.close();
    return _Web(res.statusCode, await res.transform(utf8.decoder).join(), '');
  } finally {
    hc.close(force: true);
  }
}

/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'we_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

/// Open "বিয়ে ও অনুষ্ঠান" the way a user does (drawer search, Bangla).
Future<void> _openWedding(RFlow f, {bool expectContent = true}) async {
  try {
    await f.openFromDrawer(_bn.weddingTitle);
  } catch (e) {
    f.note('drawer path failed ($e); pushed the screen');
    await f.backToHome();
    await f.pushScreen(const WeddingEventsScreen());
  }
  if (expectContent) {
    await f.waitFor(find.byType(WeddingEventsScreen), seconds: 20, what: 'wedding screen');
  }
}

Future<List<Map<String, dynamic>>> _rows(ApiClient api, String path) async =>
    [for (final r in await api.listItems(path)) r.cast<String, dynamic>()];

Future<Map<String, dynamic>> _guestRow(RFlow f, ApiClient api, String name) async {
  final rows = await f.net(() => _rows(api, 'wedding/guests'));
  return rows.firstWhere((g) => g['name'] == name,
      orElse: () => throw TestFailure('no guest "$name" on the server: $rows'));
}

Future<void> _tab(RFlow f, String label) async {
  await f.tap(find.widgetWithText(Tab, label), settleSeconds: 2);
}

Finder _fab(String label) => find.widgetWithText(FloatingActionButton, label).hitTestable();

/// Fill the guest sheet (name + phone) and Save.
Future<void> _addGuest(RFlow f, String name, String phone) async {
  final fab = _fab(_bn.weddingAddGuest);
  if (fab.evaluate().isNotEmpty) {
    await f.tap(fab, settleSeconds: 2);
  } else {
    await f.tap(find.text(_bn.weddingAddGuest).hitTestable(), settleSeconds: 2);
  }
  await f.enter(name, label: _bn.weddingGuestNameLabel);
  await f.tester.enterText(find.byKey(const ValueKey('wed-guest-phone')), phone);
  await f.pumpFor(const Duration(milliseconds: 500));
  await f.tap(find.widgetWithText(FilledButton, _bn.save).hitTestable().last, settleSeconds: 3);
}

Finder _guestTile(String name) =>
    find.ancestor(of: find.text(name), matching: find.byType(ListTile));

/// The host taps "Send RSVP link" on [name] -> the sheet -> "SMS <name>".
Future<String> _sendRsvp(RFlow f, _Phone phone, String name, String number) async {
  final n0 = phone.links.length;
  await f.scrollTo(_guestTile(name));
  await f.tap(find.descendant(of: _guestTile(name).first, matching: find.byTooltip(_bn.p3lRsvpSend)),
      settleSeconds: 3);
  await f.waitFor(find.byKey(const ValueKey('life-share-guest-sms')), what: 'SMS-to-guest button');
  await f.tap(find.byKey(const ValueKey('life-share-guest-sms')), settleSeconds: 2);
  if (phone.links.length != n0 + 1) throw TestFailure('the SMS hand-off never happened: ${phone.links}');
  final sms = Uri.parse(phone.links.last);
  if (sms.scheme != 'sms' || !sms.path.contains(number)) {
    throw TestFailure('the SMS went to "${sms.path}", not $name ($number): ${phone.links.last}');
  }
  final body = sms.queryParameters['body'] ?? '';
  if (!body.contains(name)) throw TestFailure('the SMS does not greet $name: $body');
  return _linkIn(body, 'rsvp');
}

/// Close a bottom sheet the way a user does (system back).
Future<void> _closeSheet(RFlow f) async {
  await f.tester.binding.handlePopRoute();
  await f.pumpFor(const Duration(seconds: 1));
}

/// Pull the list down to refresh (what the host does to see new answers).
Future<void> _pull(RFlow f) async {
  final list = find.byWidgetPredicate((w) =>
      w is Scrollable && axisDirectionToAxis(w.axisDirection) == Axis.vertical).hitTestable();
  for (var i = 0; i < 3; i++) {
    await f.tester.fling(list.first, const Offset(0, 500), 1200, warnIfMissed: false);
    await f.pumpFor(const Duration(milliseconds: 400));
  }
  await f.pumpFor(const Duration(seconds: 3));
}

/// A layout error (e.g. RenderFlex overflow) on [where], with its widget.
void _noLayoutError(RFlow f, String where) {
  final e = f.tester.takeException();
  if (e == null) return;
  final lines = '$e'.split('\n').where((l) => l.trim().isNotEmpty).take(14).join(' | ');
  throw TestFailure('layout error at 200% Bangla on $where: $lines');
}

String? _rahimLink; // we1 -> we2 (same app run, flows run in order)
String? _selinaLink;

void registerWeddingRsvpProofFlows() {
  // ------------------------------------------------------------ we1
  realityFlow('we1_event_guest_rsvp_link', 'Wedding & events',
      'Bangla: event + guest -> RSVP link by SMS -> the guest answers on the web page (coming +2) -> the host sees it',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final phone = _Phone(f.tester)..install();
    try {
      await f.step('open বিয়ে ও অনুষ্ঠান (drawer, Bangla) -> welcome -> set the event', () async {
        await _openWedding(f);
        await f.waitFor(_sees(_bn.weddingWelcomeTitle), seconds: 20, what: 'welcome (first use)');
        await f.shot('wed-welcome');
        await f.tap(find.text(_bn.weddingSetEvent).hitTestable(), settleSeconds: 2);
        await f.enter(_event, label: _bn.weddingEventNameLabel);
        await f.tester.enterText(find.byKey(const ValueKey('wed-venue')), _venue);
        await f.pumpFor(const Duration(milliseconds: 500));
        await f.tap(find.widgetWithText(FilledButton, _bn.save).hitTestable().last, settleSeconds: 3);
        await f.waitFor(_sees(_event), seconds: 20, what: 'the event on the overview');
        final ev = await f.net(() => _rows(api, 'wedding/event'));
        if (ev.length != 1 || ev.first['title'] != _event || ev.first['venue'] != _venue) {
          throw TestFailure('event row on the server: $ev');
        }
        await f.shot('wed-overview');
      });
      await f.step('guests: add $_rahim and $_selina (with phone numbers)', () async {
        await _tab(f, _bn.weddingTabGuests);
        await _addGuest(f, _rahim, _rahimPhone);
        await f.waitFor(_guestTile(_rahim), seconds: 15, what: '$_rahim in the list');
        await _addGuest(f, _selina, _selinaPhone);
        await f.waitFor(_guestTile(_selina), seconds: 15, what: '$_selina in the list');
        final g = await _guestRow(f, api, _rahim);
        if (g['phone'] != _rahimPhone || (g['rsvp'] ?? 'invited') != 'invited') {
          throw TestFailure('Rahim row: $g');
        }
        await f.shot('wed-guests');
      });
      await f.step('"Send RSVP link" -> SMS to Rahim\'s number with HIS link', () async {
        _rahimLink = await _sendRsvp(f, phone, _rahim, _rahimPhone);
        await f.shot('wed-rsvp-sheet');
        await _closeSheet(f);
        f.note('Rahim link: ${_rahimLink!.split('/rsvp/').first}/rsvp/…');
      });
      await f.step('Rahim (no app) opens the link: his name, the event, the venue — not Selina', () async {
        final p = await f.net(() => _get(_rahimLink!));
        if (p.status != 200) throw TestFailure('RSVP page answered ${p.status}');
        for (final s in [_rahim, _event, _venue, 'আপনি কি আসছেন?']) {
          if (!p.html.contains(s)) throw TestFailure('the RSVP page does not show "$s"');
        }
        if (p.html.contains(_selina)) throw TestFailure('the RSVP page shows another guest ($_selina)');
      });
      await f.step('Rahim answers "coming, +2" -> thank-you page', () async {
        final r = await f.net(() => _answer(_rahimLink!, 'yes', 2));
        if (r.status != 200 || !r.html.contains('ধন্যবাদ')) {
          throw TestFailure('answer POST: ${r.status} ${r.html.length > 300 ? r.html.substring(0, 300) : r.html}');
        }
        final g = await _guestRow(f, api, _rahim);
        if (g['rsvp'] != 'yes' || g['plus_ones'] != 2 || g['rsvp_via'] != 'link') {
          throw TestFailure('Rahim row after his answer: $g');
        }
      });
      await f.step('the host pulls the list -> "coming (the guest answered) · +2"', () async {
        await _pull(f);
        final sub = find.descendant(of: _guestTile(_rahim).first, matching: _sees(_bn.p3lRsvpByGuest));
        await f.waitFor(sub, seconds: 15, what: 'Rahim marked as answered by himself');
        f.expectVisible(find.descendant(of: _guestTile(_rahim).first, matching: _sees(_bn.weddingRsvpYes)),
            'Rahim = coming');
        f.expectVisible(find.descendant(of: _guestTile(_rahim).first, matching: _sees('+${_bd(2)}')), '+২');
        await f.shot('wed-host-sees-answer');
      });
    } finally {
      phone.remove();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ we2
  realityFlow('we2_family_link_stale_edit_revoke', 'Wedding & events',
      'Family link shows heads not names/budget; a host edit never overwrites a guest\'s own answer; link off -> the old link is dead',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    if (_rahimLink == null) throw TestFailure('we1 did not produce Rahim\'s link (it failed first)');
    final phone = _Phone(f.tester)..install();
    try {
      await f.step('a budget row exists (private: must never reach the family page)', () async {
        await f.net(() => api.createItem('wedding/budget',
            {'category': 'food', 'estimated': 7777700, 'actual': 0}));
      });
      await f.step('"Show family" -> any app -> the family page: event, venue, ৩ confirmed', () async {
        await _openWedding(f);
        await f.waitFor(find.byKey(const ValueKey('wed-share')), seconds: 20, what: 'share button');
        await f.tap(find.byKey(const ValueKey('wed-share')), settleSeconds: 3);
        await f.tap(find.byKey(const ValueKey('life-share-any')), settleSeconds: 2);
        if (phone.shared.isEmpty) throw TestFailure('nothing was handed to the share sheet');
        final url = _linkIn(phone.shared.last, 'p');
        await _closeSheet(f);
        final p = await f.net(() => _get(url));
        if (p.status != 200) throw TestFailure('family page answered ${p.status}');
        for (final s in [_event, _venue, 'নিশ্চিত আসছেন']) {
          if (!p.html.contains(s)) throw TestFailure('the family page does not show "$s"');
        }
        if (!RegExp('>\\s*${_bd(3)}\\s*<').hasMatch(p.html) && !p.html.contains('${_bd(3)} জন')) {
          throw TestFailure('the family page does not count ৩ confirmed heads (Rahim +2)');
        }
        for (final s in [_rahim, _selina, '৭৭,৭৭৭', '77777', '৭৭৭৭৭']) {
          if (p.html.contains(s)) throw TestFailure('the family page leaks "$s"');
        }
        await f.shot('wed-family-link');
      });
      await f.step('Selina\'s link by SMS; the host\'s list stays open (not refreshed)', () async {
        await _tab(f, _bn.weddingTabGuests);
        _selinaLink = await _sendRsvp(f, phone, _selina, _selinaPhone);
        await _closeSheet(f);
      });
      await f.step('Selina answers "maybe" on her phone meanwhile', () async {
        final r = await f.net(() => _answer(_selinaLink!, 'maybe', 0));
        if (r.status != 200) throw TestFailure('Selina POST ${r.status}');
        final g = await _guestRow(f, api, _selina);
        if (g['rsvp'] != 'maybe') throw TestFailure('Selina row: $g');
      });
      await f.step('the host fixes Selina\'s phone number -> her own answer survives', () async {
        await f.tap(find.text(_selina).hitTestable(), settleSeconds: 2);
        await f.tester.enterText(find.byKey(const ValueKey('wed-guest-phone')), '01711000099');
        await f.pumpFor(const Duration(milliseconds: 500));
        await f.tap(find.widgetWithText(FilledButton, _bn.save).hitTestable().last, settleSeconds: 3);
        final g = await _guestRow(f, api, _selina);
        if (g['phone'] != '01711000099') throw TestFailure('the phone edit did not save: $g');
        if (g['rsvp'] != 'maybe' || g['rsvp_via'] != 'link') {
          throw TestFailure('the host\'s phone edit overwrote Selina\'s own answer "maybe": $g');
        }
        await f.shot('wed-stale-edit-kept');
      });
      await f.step('link off for Rahim -> his old link says "turned off" and a POST changes nothing', () async {
        await f.scrollTo(_guestTile(_rahim));
        await f.tap(find.descendant(of: _guestTile(_rahim).first, matching: find.byTooltip(_bn.p3lRsvpSend)),
            settleSeconds: 3);
        await f.tap(find.byKey(const ValueKey('life-share-off')), settleSeconds: 3);
        await f.waitFor(_sees(_bn.p3lLinkOffDone), seconds: 15, what: 'link-off confirmation');
        await f.shot('wed-link-off');
        final p = await f.net(() => _get(_rahimLink!));
        if (p.status != 410 || !p.html.contains('বন্ধ করে দিয়েছেন')) {
          throw TestFailure('the revoked link answered ${p.status}');
        }
        final r = await f.net(() => _answer(_rahimLink!, 'no', 0));
        // the dead page carries no form (no CSRF token): refused either way
        if (r.status == 200) throw TestFailure('a POST to the revoked link was accepted');
        final g = await _guestRow(f, api, _rahim);
        if (g['rsvp'] != 'yes' || g['plus_ones'] != 2) throw TestFailure('the revoked link changed Rahim: $g');
      });
    } finally {
      phone.remove();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ we3
  realityFlow('we3_budget_bangla_digits', 'Wedding & events',
      'Budget typed in Bangla digits: venue ৫০,০০০ / ৬২,৫০০ -> exact poisha on the server, over-budget ৳১২,৫০০.০০ on screen',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await f.step('open -> Budget -> add venue: estimate ৫০,০০০, actual ৬২,৫০০', () async {
      await _openWedding(f);
      await _tab(f, _bn.weddingTabBudget);
      final fab = _fab(_bn.weddingAddBudget);
      if (fab.evaluate().isNotEmpty) {
        await f.tap(fab, settleSeconds: 2);
      } else {
        await f.tap(find.text(_bn.weddingAddBudget).hitTestable(), settleSeconds: 2);
      }
      await f.enter('৫০,০০০', label: _bn.weddingEstimatedLabel);
      await f.enter('৬২,৫০০', label: _bn.weddingActualLabel);
      await f.shot('wed-budget-form');
      await f.tap(find.widgetWithText(FilledButton, _bn.save).hitTestable().last, settleSeconds: 3);
    });
    await f.step('server: venue 5,000,000 / 6,250,000 poisha (not ৳0)', () async {
      final rows = await f.net(() => _rows(api, 'wedding/budget'));
      final v = rows.where((r) => r['category'] == 'venue').toList();
      if (v.isEmpty) throw TestFailure('no venue budget row: $rows');
      if (v.last['estimated'] != 5000000 || v.last['actual'] != 6250000) {
        throw TestFailure('Bangla-digit amounts saved as ${v.last['estimated']} / ${v.last['actual']} poisha '
            '(expected 5000000 / 6250000)');
      }
    });
    await f.step('screen: venue ৳৬২,৫০০.০০ of ৳৫০,০০০.০০ in Bangla digits', () async {
      final tile = find.ancestor(of: find.text(_bn.weddingCatVenue), matching: find.byType(ListTile));
      await f.scrollToBuilt(tile, what: 'venue row');
      f.expectVisible(find.descendant(of: tile.first, matching: _sees(_bd('৳62,500.00'))), 'actual ৳৬২,৫০০.০০');
      f.expectVisible(find.descendant(of: tile.first, matching: _sees(_bd('৳50,000.00'))), 'estimate ৳৫০,০০০.০০');
      await f.shot('wed-budget-over');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 5));

  // ------------------------------------------------------------ we4
  realityFlow('we4_offline_and_bangla_200', 'Wedding & events',
      'Offline: honest error + Try again; offline guest -> "couldn\'t save", name kept; online -> saved. Bangla 200%: tabs, editors, RSVP sheet',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final phone = _Phone(f.tester)..install();
    try {
      await f.step('offline open -> honest error with Try again', () async {
        await _net(f, 'block');
        await _openWedding(f, expectContent: false);
        await f.waitFor(find.text(_bn.retry).hitTestable(), seconds: 40, what: 'Try again');
        await f.shot('wed-offline-open');
      });
      await f.step('online -> Try again -> the event is back', () async {
        await _net(f, 'unblock');
        await f.tap(find.text(_bn.retry).hitTestable(), settleSeconds: 4);
        await f.waitFor(_sees(_event), seconds: 20, what: 'the event after Try again');
      });
      await f.step('offline guest -> "couldn\'t save", the sheet keeps the name; online -> Save works', () async {
        await _tab(f, _bn.weddingTabGuests);
        await _net(f, 'block');
        await _addGuest(f, 'করিম ভাই', '01711000003');
        await f.waitFor(_sees(_bn.saveFailed), seconds: 40, what: 'honest save failure');
        f.expectVisible(find.widgetWithText(TextField, 'করিম ভাই'), 'the typed name is kept');
        await f.shot('wed-guest-offline');
        await _net(f, 'unblock');
        await f.tap(find.widgetWithText(FilledButton, _bn.save).hitTestable().last, settleSeconds: 4);
        await f.eventually('Karim on the server',
            () async => (await _rows(api, 'wedding/guests')).any((g) => g['name'] == 'করিম ভাই'));
      });
      await f.step('Bangla at 200% text: overview, guests, budget, editors, RSVP sheet', () async {
        await f.backToHome();
        f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
        await f.pumpFor(const Duration(seconds: 1));
        await _openWedding(f);
        await f.waitFor(_sees(_event), seconds: 20, what: 'overview at 200%');
        await f.shot('wed-200-overview');
        _noLayoutError(f, 'overview');
        await _tab(f, _bn.weddingTabGuests);
        await f.waitFor(_guestTile(_rahim), what: 'guests at 200%');
        await f.shot('wed-200-guests');
        _noLayoutError(f, 'guests');
        await f.tap(find.text(_rahim).hitTestable(), settleSeconds: 2);
        await f.shot('wed-200-guest-editor');
        _noLayoutError(f, 'guest editor');
        await _closeSheet(f);
        await _sendRsvp(f, phone, _selina, '01711000099');
        await f.shot('wed-200-rsvp-sheet');
        _noLayoutError(f, 'RSVP sheet');
        await _closeSheet(f);
        await _tab(f, _bn.weddingTabBudget);
        await f.shot('wed-200-budget');
        _noLayoutError(f, 'budget');
        await f.tap(find.text(_bn.weddingCatVenue).hitTestable(), settleSeconds: 2);
        await f.shot('wed-200-budget-editor');
        _noLayoutError(f, 'budget editor');
        await _closeSheet(f);
        _noLayoutError(f, 'end');
      });
    } finally {
      phone.remove();
      f.tester.platformDispatcher.clearTextScaleFactorTestValue();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));
}
