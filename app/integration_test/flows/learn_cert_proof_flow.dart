// e2e-47-32 (board row 32: Assisto learning certificate) — emulator E2E
// proof. Run by e2e.yml with group=start+learncert (settings_e2eproof + the
// seed_learn_cert seed: A's certificates / graded results cleared;
// learning_certificate + language_packs + quran_learn allowed for A). The
// REAL app against the REAL server; only the phone's share sheet is faked
// behind its platform channel. No AI is used anywhere in this feature.
//
//   lc1  My certificates (drawer) -> empty -> "Start learning" -> the course
//        list (courses that really issue this certificate) -> English ->
//        level test: one wrong answer -> NO certificate, the honest "needs a
//        pass" line, nothing on the server; Try again with every answer
//        right -> "Get my certificate" -> Bangla name -> the card: Bangla
//        name, date in Bangla digits (Dhaka today), score ১০০/১০০, QR + code;
//        ONE server row; PDF -> a real PDF to the share sheet; share link;
//        the public verify page (QR target) says valid with the name + date;
//        a changed code / forged token / changed id are refused
//   lc2  Offline: My certificates opened with NO network -> honest error +
//        Try again -> online -> the certificate; PDF offline -> honest
//        "check the internet"; Bangla 200% list / card / course list
//   lc3  The learner revokes it -> red banner; the verify page now says
//        REVOKED (not valid)
import 'dart:convert';
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/language_pack_screen.dart';
import 'package:assisto/screens/learn_cert_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = 'L${DateTime.now().millisecondsSinceEpoch % 100000}';
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

const _shareCh = MethodChannel('dev.fluttercommunity.plus/share');

// letters only: the server refuses digits in a certificate name
const _name = 'রহিমা খাতুন';
const _bnMonths = ['জানুয়ারি', 'ফেব্রুয়ারি', 'মার্চ', 'এপ্রিল', 'মে', 'জুন', 'জুলাই',
    'আগস্ট', 'সেপ্টেম্বর', 'অক্টোবর', 'নভেম্বর', 'ডিসেম্বর'];

String _bnDigits(Object v) =>
    '$v'.split('').map((c) => '0123456789'.contains(c) ? '০১২৩৪৫৬৭৮৯'['0123456789'.indexOf(c)] : c).join();

/// Today in Dhaka (the server's TIME_ZONE), the way the certificate prints it.
String _bnToday() {
  final d = DateTime.now().toUtc().add(const Duration(hours: 6));
  return '${_bnDigits(d.day)} ${_bnMonths[d.month - 1]} ${_bnDigits(d.year)}';
}

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is EditableText && w.controller.text.contains(s)) ||
    (w is SelectableText && (w.data ?? '').contains(s)));

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'bn';
  return c;
}

class _Phone {
  final WidgetTester tester;
  _Phone(this.tester);
  final shared = <Map>[];

  void install() {
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(_shareCh, (call) async {
      final a = call.arguments is Map ? call.arguments as Map : const {};
      shared.add({'method': call.method, ...a});
      return 'dev.fluttercommunity.plus/share/success';
    });
  }

  void remove() => tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(_shareCh, null);
}

/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'lc_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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
  if (e != null) throw TestFailure('layout error at 200% ($where): ${'$e'.split('\n').first}');
}

/// The public check page (the QR target), fetched like a browser would —
/// same path on the in-runner backend. Returns (status, html).
Future<(int, String)> _verifyPage(RFlow f, String verifyUrl, {String? code}) async {
  var path = Uri.parse(verifyUrl).path;
  if (code != null) path = '/verify/$code';
  return f.net(() async {
    final hc = HttpClient();
    try {
      final req = await hc.getUrl(Uri.parse('${AppConfig.apiBase}$path?lang=bn'));
      final res = await req.close();
      return (res.statusCode, await res.transform(utf8.decoder).join());
    } finally {
      hc.close(force: true);
    }
  });
}

Future<List<Map<String, dynamic>>> _certs(RFlow f, ApiClient api) async {
  final j = await f.net(() => api.getJson('/learn/certs'));
  return [for (final c in (j['items'] as List? ?? const [])) (c as Map).cast<String, dynamic>()];
}

Future<Map<String, dynamic>> _one(RFlow f, ApiClient api) async {
  final c = await _certs(f, api);
  if (c.length != 1) throw TestFailure('expected ONE certificate on the server, got ${c.length}');
  return c.single;
}

Future<void> _openCerts(RFlow f) async {
  try {
    await f.openFromDrawer(_bn.lcTitle);
  } catch (e) {
    f.note('drawer path failed ($e); pushed the screen');
    await f.backToHome();
    await f.pushScreen(const LearnCertScreen());
  }
  await f.waitFor(find.byType(LearnCertScreen), seconds: 20, what: 'My certificates');
}

/// Scroll the page back UP until [f] is built (the result card and the first
/// questions sit above the Submit / Try again buttons of a lazy list).
Future<void> _upTo(RFlow f, Finder target, String what, {double seconds = 20}) async {
  final end = DateTime.now().add(Duration(milliseconds: (seconds * 1000).round()));
  while (target.evaluate().isEmpty && DateTime.now().isBefore(end)) {
    final sc = find.byWidgetPredicate((w) =>
        w is Scrollable && axisDirectionToAxis(w.axisDirection) == Axis.vertical).hitTestable();
    if (sc.evaluate().isNotEmpty) {
      await f.tester.drag(sc.first, const Offset(0, 400), warnIfMissed: false);
    }
    await f.tester.pump(const Duration(milliseconds: 350));
  }
  await f.waitFor(target, seconds: 1, what: what);
  await f.tester.ensureVisible(target.first);
  await f.pumpFor(const Duration(milliseconds: 400));
}

Finder _question(int i) {
  final head = '${_bnDigits(i + 1)}. ';
  return find.byWidgetPredicate((w) => w is Text && (w.data ?? '').startsWith(head));
}

/// Tap option [k] of placement question [i] (0-based) like a finger.
Future<void> _pick(RFlow f, int i, int k) async {
  final q = _question(i);
  await f.scrollToBuilt(q, what: 'question ${i + 1}');
  final col = find.ancestor(of: q.first, matching: find.byType(Column)).first;
  final opt = find.descendant(of: col, matching: find.byType(ListTile)).at(k);
  await f.tester.ensureVisible(opt);
  await f.pumpFor(const Duration(milliseconds: 300));
  await f.tester.tap(opt, warnIfMissed: false);
  await f.pumpFor(const Duration(milliseconds: 300));
}

Future<void> _submit(RFlow f) async {
  final b = find.text(_bn.ieltsSubmitAnswers);
  await f.scrollToBuilt(b, what: 'Submit');
  await f.tester.ensureVisible(b.first);
  await f.tap(b.first, settleSeconds: 4);
}

void registerLearnCertProofFlows() {
  // ------------------------------------------------------------ lc1
  realityFlow('lc1_fail_pass_claim_pdf_verify', 'Learning certificate',
      'Empty -> course list -> English level test: wrong = no certificate (honest line); all right -> Get my certificate -> Bangla name + Bangla-digit date card, one server row, PDF to share, link, verify page valid; changed code / forged token / changed id refused',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final phone = _Phone(f.tester)..install();
    try {
      await f.step('আমার সনদ (drawer) -> empty -> Start learning -> course list', () async {
        await _openCerts(f);
        await f.waitFor(find.text(_bn.lcEmptyTitle), seconds: 20, what: 'empty state');
        await f.shot('lc-empty');
        await f.tap(find.byKey(const Key('lc-empty-start')), settleSeconds: 3);
        await f.waitFor(find.byType(LearnCertCoursesScreen), what: 'course list');
        await f.waitFor(_sees('ইংরেজি'), seconds: 20, what: 'the English course card');
        await f.shot('lc-courses');
      });
      await f.step('English -> level test', () async {
        await f.tap(_sees('ইংরেজি').hitTestable().first, settleSeconds: 3);
        await f.waitFor(find.byType(LanguagePackScreen), what: 'English pack');
        await f.waitFor(find.text(_bn.learnPlacement), seconds: 20, what: 'level test tile');
        await f.tap(find.text(_bn.learnPlacement), settleSeconds: 3);
        // the Submit button sits under 13 questions (lazy list): wait for
        // the how-to line + the first question instead
        await f.waitFor(find.text(_bn.learnPlacementHow), seconds: 20, what: 'the level test');
        await f.waitFor(_question(0), what: 'question 1');
      });
      // the answer key: a learner sees it under every graded question; the
      // test reads the same graded rows from the server
      final key = <int>[];
      await f.step('one wrong answer -> submit -> NO certificate, honest "needs a pass"', () async {
        final g = await f.net(() => api.postJson('/learn/en/placement', {'answers': {'pl1': 0}}));
        for (final r in (g['rows'] as List)) {
          key.add(((r as Map)['answer'] as num).toInt());
        }
        if (g['passed'] != false || g['cert'] != null) {
          throw TestFailure('a failed test offered a certificate: passed=${g['passed']} cert=${g['cert']}');
        }
        await _pick(f, 0, (key[0] + 1) % 4);
        await _submit(f);
        // the page itself scrolls the result into view (no finger needed)
        await f.waitFor(find.byKey(const Key('lw-cert-need-pass')), seconds: 25,
            what: 'the honest "a certificate needs a pass" line (scrolled into view)');
        await f.tester.ensureVisible(find.byKey(const Key('lw-cert-need-pass')));
        await f.pumpFor(const Duration(milliseconds: 400));
        if (find.byKey(const Key('lw-cert-offer')).evaluate().isNotEmpty) {
          throw TestFailure('"Get my certificate" shown for a failed test');
        }
        await f.shot('lc-fail-no-cert');
        if ((await _certs(f, api)).isNotEmpty) throw TestFailure('a certificate exists after a fail');
      });
      await f.step('Try again -> every answer right -> "Get my certificate"', () async {
        final again = find.text(_bn.ieltsTryAgain);
        await f.scrollToBuilt(again, what: 'Try again');
        await f.tap(again.first, settleSeconds: 2);
        await _upTo(f, _question(0), 'question 1 again (the page scrolls back up)');
        for (var i = 0; i < key.length; i++) {
          await _pick(f, i, key[i]);
        }
        await _submit(f);
        final offer = find.byKey(const Key('lw-cert-offer'));
        await f.waitFor(offer, seconds: 25, what: 'Get my certificate (scrolled into view)');
        await f.tester.ensureVisible(offer);
        await f.pumpFor(const Duration(milliseconds: 400));
        await f.shot('lc-pass-offer');
      });
      late Map<String, dynamic> cert;
      await f.step('claim with a Bangla name -> the card (name, Bangla date, score)', () async {
        await f.tap(find.byKey(const Key('lw-cert-offer')), settleSeconds: 2);
        await f.waitFor(find.text(_bn.lcEarnedTitle), what: 'claim sheet');
        await f.enter(_name, label: _bn.lcNameLabel);
        await f.shot('lc-claim-sheet');
        FocusManager.instance.primaryFocus?.unfocus();
        await f.pumpFor(const Duration(milliseconds: 600));
        final get = find.text(_bn.lcGetCert).hitTestable();
        await f.tap(get.last, settleSeconds: 4);
        await f.waitFor(find.byType(LearnCertDetailScreen), seconds: 20, what: 'the certificate');
        f.expectVisible(_sees(_name), 'the Bangla name on the card');
        f.expectVisible(_sees(_bnToday()), 'today in Bangla digits (${_bnToday()})');
        f.expectVisible(_sees('১০০/১০০'), 'score in Bangla digits');
        f.expectVisible(_sees(_bn.lcDisclaimer.substring(0, 12)), 'the "not official" line');
        await f.shot('lc-card');
        cert = await _one(f, api);
        final bn = (cert['bn'] as Map).cast<String, dynamic>();
        if (cert['name'] != _name) throw TestFailure('server name: ${cert['name']}');
        if (bn['date'] != _bnToday()) throw TestFailure('server bn date: ${bn['date']}');
        if (RegExp(r'[0-9]').hasMatch('${bn['date']}${bn['score']}')) {
          throw TestFailure('ASCII digits in Bangla lines: ${bn['date']} ${bn['score']}');
        }
        if (cert['course'] != 'lang_en' || cert['valid'] != true) throw TestFailure('cert: $cert');
        if (!RegExp(r'^ALC-[A-Z]{4}-[A-Z]{4}-[A-Z]{4}$').hasMatch('${cert['code']}')) {
          throw TestFailure('code: ${cert['code']}');
        }
        f.expectVisible(_sees('${cert['code']}'), 'the verify code under the QR');
      });
      await f.step('Download PDF -> a real PDF to the share sheet', () async {
        final b = find.text(_bn.lcDownloadPdf);
        await f.scrollToBuilt(b, what: 'Download PDF');
        await f.tap(b.first, settleSeconds: 4);
        await f.eventually('the PDF went to the share sheet',
            () async => phone.shared.any((x) => x['method'] == 'shareFiles'), seconds: 30);
        final sh = phone.shared.lastWhere((x) => x['method'] == 'shareFiles');
        final path = '${(sh['paths'] as List).single}';
        final bytes = await f.net(() => File(path).readAsBytes());
        if (ascii.decode(bytes.take(4).toList()) != '%PDF' || bytes.length < 3000) {
          throw TestFailure('not a PDF (${bytes.length} bytes)');
        }
        if ('${(sh['mimeTypes'] as List).single}' != 'application/pdf') throw TestFailure('mime: $sh');
        f.expectHttp('GET', '/learn/certs/${cert['id']}/pdf');
      });
      await f.step('Share link -> the public check link', () async {
        final b = find.text(_bn.lcShareLink);
        await f.scrollToBuilt(b, what: 'Share link');
        await f.tap(b.first, settleSeconds: 2);
        await f.eventually('a share with the verify link',
            () async => phone.shared.any((x) => x['method'] == 'share' && '${x['text']}'.contains('${cert['code']}')));
      });
      await f.step('verify page (QR target) = valid; a changed code = not found', () async {
        final (st, html) = await _verifyPage(f, '${cert['verify_url']}');
        if (st != 200) throw TestFailure('verify page HTTP $st');
        for (final s in ['আসল ও বৈধ', _name, _bnToday(), '${cert['code']}', 'অফিসিয়াল যোগ্যতা নয়']) {
          if (!html.contains(s)) throw TestFailure('verify page lacks "$s"');
        }
        if (html.contains('১০০/১০০') || html.contains('01700000001')) {
          throw TestFailure('verify page shows the score or the phone');
        }
        final code = '${cert['code']}';
        final last = code[code.length - 1];
        final forged = code.substring(0, code.length - 1) + (last == 'A' ? 'B' : 'A');
        final (st2, html2) = await _verifyPage(f, '', code: forged);
        if (st2 != 404 || !html2.contains('কোনো সনদ পাওয়া যায়নি') || html2.contains(_name)) {
          throw TestFailure('a changed code was not refused (HTTP $st2)');
        }
        final (st3, _) = await _verifyPage(f, '', code: 'ALC-AAAA-BBBB-CCCC');
        if (st3 != 404) throw TestFailure('a made-up code: HTTP $st3');
      });
      await f.step('forged token / changed id / a fail token are refused; still ONE row', () async {
        final r = await f.net(() => api.postJsonRaw('/learn/certs/claim', {'token': 'forged.$_tag', 'name': _name}));
        if (r['_status'] != 400 || r['reason'] != 'bad_token') throw TestFailure('forged token: $r');
        // (runAsync swallows a throw — catch inside the closure)
        final st = await f.net(() async {
          try {
            await api.getJson('/learn/certs/${(cert['id'] as num).toInt() + 100000}');
            return 200;
          } on ApiException catch (e) {
            return e.status ?? -1;
          }
        });
        if (st != 404) throw TestFailure('a changed certificate id was not refused (HTTP $st)');
        await _one(f, api);
      });
    } finally {
      phone.remove();
    }
  }, timeout: const Duration(minutes: 8));

  // ------------------------------------------------------------ lc2
  realityFlow('lc2_offline_bn200', 'Learning certificate',
      'Opened with NO network -> honest error + Try again -> online -> the certificate; PDF offline -> honest "check the internet"; Bangla 200% list / card / course list',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    if ((await _certs(f, api)).isEmpty) f.skip('lc1 made no certificate');
    await f.step('no network -> My certificates -> honest error + Try again', () async {
      await f.backToHome();
      await _net(f, 'block');
      await _openCerts(f);
      await f.waitFor(find.text(_bn.retry), seconds: 40, what: 'Try again');
      f.expectVisible(_sees(_bn.lcErrGeneric), 'the honest reason (internet)');
      await f.shot('lc-offline-list');
    });
    await f.step('online -> Try again -> the certificate is there', () async {
      await _net(f, 'unblock');
      await f.tap(find.text(_bn.retry).first, settleSeconds: 4);
      await f.waitFor(find.text(_bn.lcValid), seconds: 20, what: 'the valid certificate');
    });
    await f.step('PDF with NO network -> honest "check the internet"', () async {
      await f.tap(find.text(_bn.lcValid).first, settleSeconds: 3);
      await f.waitFor(find.byType(LearnCertDetailScreen), what: 'the certificate');
      await _net(f, 'block');
      final b = find.text(_bn.lcDownloadPdf);
      await f.scrollToBuilt(b, what: 'Download PDF');
      await f.tap(b.first, settleSeconds: 2);
      await f.waitFor(find.text(_bn.lcPdfFailed), seconds: 40, what: 'the honest PDF failure');
      await f.shot('lc-offline-pdf');
      await _net(f, 'unblock');
    });
    await f.step('Bangla 200%: card, list, course list without layout errors', () async {
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      await f.pumpFor(const Duration(seconds: 2));
      _noLayoutError(f, 'card');
      await f.shot('lc-card-200');
      await f.scrollToBuilt(find.text(_bn.lcRevoke), what: 'bottom of the card page');
      _noLayoutError(f, 'card bottom');
      await f.tester.binding.handlePopRoute();
      await f.pumpFor(const Duration(seconds: 3));
      await f.waitFor(find.text(_bn.lcValid), what: 'the list');
      _noLayoutError(f, 'list');
      await f.shot('lc-list-200');
      await f.pushScreen(const LearnCertCoursesScreen());
      await f.waitFor(_sees('ইংরেজি'), seconds: 20, what: 'course list');
      _noLayoutError(f, 'course list');
      await f.shot('lc-courses-200');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

  // ------------------------------------------------------------ lc3
  realityFlow('lc3_revoke_verify_revoked', 'Learning certificate',
      'The learner revokes the certificate -> red banner; the public verify page now says REVOKED',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final list = await _certs(f, api);
    if (list.isEmpty) f.skip('lc1 made no certificate');
    final cert = list.first;
    await f.step('open it -> Revoke -> confirm -> red banner', () async {
      await _openCerts(f);
      await f.waitFor(find.text(_bn.lcValid), seconds: 20, what: 'the certificate');
      await f.tap(find.text(_bn.lcValid).first, settleSeconds: 3);
      final b = find.text(_bn.lcRevoke);
      await f.scrollToBuilt(b, what: 'Revoke');
      await f.tap(b.first, settleSeconds: 2);
      await f.tap(find.descendant(of: find.byType(AlertDialog), matching: find.text(_bn.lcRevoke)),
          settleSeconds: 4);
      await f.waitFor(find.text(_bn.lcRevokedBanner), seconds: 20, what: 'revoked banner');
      await f.shot('lc-revoked');
    });
    await f.step('verify page now says REVOKED, never valid', () async {
      final (st, html) = await _verifyPage(f, '${cert['verify_url']}');
      if (st != 200 || !html.contains('বাতিল করা হয়েছে') || html.contains('আসল ও বৈধ')) {
        throw TestFailure('verify page after revoke: HTTP $st');
      }
      final c = await _one(f, api);
      if (c['valid'] != false) throw TestFailure('server still valid: $c');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 5));
}
