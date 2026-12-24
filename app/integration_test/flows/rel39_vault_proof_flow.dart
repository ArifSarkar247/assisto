// rel-39 (board row 39: Document vault, biometric PIN) — emulator E2E proof
// of the vault's RELIABILITY, run by e2e.yml group=start+relrows (seed
// seed_rel_rows). The REAL app on the REAL server; only the vault's re-lock
// clock is moved forward (instead of waiting a real minute on Home).
//
//   r39_1  in Bangla: PIN -> a document with Bangla digits on the server ->
//          REAL Home + back from the launcher after "a minute" -> the PIN
//          screen again, the list hidden; PIN -> the list; a short trip away
//          keeps it open
//   r39_2  wrong PIN x5 -> the honest lock-out with the wait; leaving the
//          vault and coming back (a fresh screen) is STILL locked out; after
//          the wait the right PIN opens it and the run is reset
//   r39_3  no internet: adding a document says "needs internet" (never a raw
//          exception), nothing reaches the server; back online it saves ONCE;
//          "available offline" -> no internet again -> the vault opens from
//          the phone's copy, honestly labelled; Bangla 200 % text, no overflow
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/vault_screen.dart';
import 'package:assisto/vault/vault_offline.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = DateTime.now().millisecondsSinceEpoch % 100000;
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));
const _pin = '4826';
int _hostN = 0;
var _noted = false;

const _bnDigits = ['০', '১', '২', '৩', '৪', '৫', '৬', '৭', '৮', '৯'];
String _bnNum(String s) {
  var o = s;
  for (var i = 0; i < 10; i++) {
    o = o.replaceAll('$i', _bnDigits[i]);
  }
  return o;
}

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is EditableText && w.controller.text.contains(s)));

ApiClient _apiA(RFlow f) => ApiClient.detached(f.app.api.token ?? '')..lang = 'bn';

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

/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'r39_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

Future<void> _online(RFlow f) async {
  if (!await f.net(_reachable)) await _net(f, 'unblock');
}

/// CI host verb (tools/reality/run_flows.sh host_verb): `app_bgfg` = the REAL
/// Home key, then Assisto again from the launcher.
Future<String> _host(RFlow f, String verb, {int seconds = 120}) async {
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
  f.note('host $verb: ${out.trim().split('\n').join(' | ')}');
  return out;
}

/// The document's row in the list (its digits may show in either script).
Finder _listed(String title) => find.byWidgetPredicate((w) =>
    w is Text && _latin(w.data ?? w.textSpan?.toPlainText() ?? '') == _latin(title));

final _pinBox = find.byKey(const Key('vault_pin'));
final _fab = find.byType(FloatingActionButton);

/// Open the REAL vault screen and get past its PIN (set it on the first open).
Future<void> _openVault(RFlow f, {bool expectList = true}) async {
  await f.pushScreen(const VaultScreen(), settleSeconds: 3);
  await f.waitFor(_pinBox, seconds: 20, what: 'the vault PIN box');
  if (!expectList) return;
  await _enterPin(f, _pin);
  await f.waitFor(_fab, seconds: 20, what: 'the vault list after the PIN');
}

Future<void> _enterPin(RFlow f, String pin) async {
  final setting = find.byKey(const Key('vault_pin2')).evaluate().isNotEmpty;
  await f.tester.enterText(_pinBox, pin);
  if (setting) await f.tester.enterText(find.byKey(const Key('vault_pin2')), pin);
  await f.tester.pump(const Duration(milliseconds: 300));
  await f.tap(find.byKey(const Key('vault_pin_submit')), settleSeconds: 3);
}

/// Add a details-only document through the real add form.
Future<void> _addDoc(RFlow f, String title, {double settleSeconds = 4}) async {
  await f.tap(_fab, settleSeconds: 2);
  await f.waitFor(find.text(_bn.vaultAddDocument), what: 'the add form');
  await f.enter(title, label: _bn.vaultNameRequired);
  final sw = find.byKey(const Key('vault_seal_switch'));
  if (sw.evaluate().isNotEmpty && (f.tester.widget(sw) as SwitchListTile).value) {
    await f.tap(sw, settleSeconds: 1); // a plain document: the server copy is the proof
  }
  await f.tap(find.descendant(of: find.byType(AlertDialog), matching: find.widgetWithText(FilledButton, _bn.save)),
      settleSeconds: settleSeconds);
}

String _latin(String s) {
  var o = s;
  for (var i = 0; i < 10; i++) {
    o = o.replaceAll(_bnDigits[i], '$i');
  }
  return o;
}

/// Real async (call it inside f.eventually, or wrap it in f.net — never both:
/// a nested runAsync never completes).
Future<List<Map<String, dynamic>>> _docs(RFlow f, String title) async {
  // compared digit-blind (the run tag may come back in either script)
  final all = await _apiA(f).listDocuments();
  final mine = all.where((d) => _latin('${d['title']}').trim() == _latin(title)).toList();
  if (mine.isEmpty && all.isNotEmpty && !_noted) {
    _noted = true;
    f.note('server titles: ${all.map((d) => '"${d['title']}"').take(6).join(', ')}');
  }
  return mine;
}

void registerRel39VaultProofFlows() {
  // ------------------------------------------------------------ r39_1
  realityFlow('r39_1_relock_after_background_bn', 'Documents',
      'Vault in Bangla: a Bangla-digit document on the server; real Home + back after a minute -> PIN screen again (list hidden); short trip keeps it open',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final title = 'NID r39 ${_bnNum('$_tag')}'; // Bangla digits in the name
    final mark = f.httpMark;
    try {
      await f.step('open the vault (PIN) and add a document with Bangla digits -> on the server', () async {
        await _openVault(f);
        await f.shot('r39-1-open');
        await _addDoc(f, title);
        await f.eventually('the document on the server', () async => (await _docs(f, title)).length == 1);
        await f.waitFor(_listed(title), seconds: 15, what: 'the document in the list');
        await f.shot('r39-1-doc');
      });
      await f.step('a Bangla name round-trips: the server keeps exactly what was typed', () async {
        final bnTitle = 'পাসপোর্ট ${_bnNum('$_tag')}';
        await _addDoc(f, bnTitle);
        final tag = '$_tag';
        Map<String, dynamic>? got;
        await f.eventually('the Bangla-named document on the server', () async {
          final all = await _apiA(f).listDocuments();
          for (final d in all) {
            if (_latin('${d['title']}').contains(tag) && !'${d['title']}'.startsWith('NID')) got = d;
          }
          return got != null;
        });
        final stored = '${got!['title']}';
        if (_latin(stored) != _latin(bnTitle)) {
          throw TestFailure('the name changed on the way: typed "$bnTitle" '
              '(${bnTitle.runes.map((r) => r.toRadixString(16)).join(' ')}), server "$stored" '
              '(${stored.runes.map((r) => r.toRadixString(16)).join(' ')})');
        }
      });
      await f.step('a short trip away (Home, back at once) keeps the vault open', () async {
        await _host(f, 'app_bgfg');
        await f.pumpFor(const Duration(seconds: 3));
        if (_pinBox.evaluate().isNotEmpty) throw TestFailure('locked after a few seconds away');
        await f.waitFor(_listed(title), seconds: 10, what: 'the list still open');
      });
      await f.step('Home, back "a minute" later -> the PIN screen; the document is hidden', () async {
        // the vault's re-lock clock: the moment it goes away reads "now",
        // the return reads 90 s later (the real Home / launcher are real)
        var calls = 0;
        VaultScreen.clock = () => calls++ == 0 ? DateTime.now() : DateTime.now().add(const Duration(seconds: 90));
        await _host(f, 'app_bgfg');
        await f.pumpFor(const Duration(seconds: 3));
        await f.waitFor(_pinBox, seconds: 15, what: 'the PIN screen after the background');
        if (_listed(title).evaluate().isNotEmpty) throw TestFailure('the document shows under the lock');
        if (_fab.evaluate().isNotEmpty) throw TestFailure('the list is still usable while locked');
        await f.shot('r39-1-relocked');
        VaultScreen.clock = DateTime.now;
        await _enterPin(f, _pin);
        await f.waitFor(_listed(title), seconds: 20, what: 'the document after the PIN');
        await f.shot('r39-1-reopened');
      });
    } finally {
      VaultScreen.clock = DateTime.now;
    }
    f.expectNoServerErrors(since: mark);
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ r39_2
  realityFlow('r39_2_wrong_pin_lockout_survives_reopen_bn', 'Documents',
      'Wrong PIN x5 -> honest lock-out with the wait; a fresh vault screen is still locked out; after the wait the right PIN opens and the run resets',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    await f.step('make sure the vault has its PIN (first open sets it)', () async {
      await _openVault(f);
      await f.backToHome();
    });
    await f.step('five wrong PINs -> "too many tries" with the wait, the button off', () async {
      await _openVault(f, expectList: false);
      for (var i = 0; i < 5; i++) {
        await f.tester.enterText(_pinBox, '9999');
        await f.tap(find.byKey(const Key('vault_pin_submit')), settleSeconds: 2);
        if (i < 4 && _fab.evaluate().isNotEmpty) throw TestFailure('a wrong PIN opened the vault');
      }
      await f.waitFor(_sees(_bn.vaultTooManyTries), seconds: 10, what: 'the lock-out line');
      final btn = f.tester.widget<FilledButton>(find.byKey(const Key('vault_pin_submit')));
      if (btn.onPressed != null) throw TestFailure('Unlock still tappable during the lock-out');
      await f.shot('r39-2-lockout');
    });
    await f.step('leave and come back: a fresh vault screen is STILL locked out', () async {
      await f.backToHome();
      await _openVault(f, expectList: false);
      await f.waitFor(_sees(_bn.vaultTooManyTries), seconds: 10, what: 'the lock-out after reopening');
      await f.shot('r39-2-still-locked');
    });
    await f.step('after the wait the right PIN opens it; the wrong-PIN run is reset', () async {
      await f.eventually('the lock-out ends', () async {
        await f.tester.pump(const Duration(seconds: 1));
        return _sees(_bn.vaultTooManyTries).evaluate().isEmpty;
      }, seconds: 75);
      await _enterPin(f, _pin);
      await f.waitFor(_fab, seconds: 20, what: 'the vault after the lock-out');
      await f.backToHome();
      await _openVault(f, expectList: false);
      final oldRun = [for (var n = 0; n < 5; n++) _bn.vaultTriesLeft(_bnNum('$n'))]
          .any((s) => _sees(s).evaluate().isNotEmpty);
      if (oldRun || _sees(_bn.vaultTooManyTries).evaluate().isNotEmpty) {
        throw TestFailure('the old wrong-PIN run survived a correct PIN');
      }
      await _enterPin(f, _pin);
      await f.waitFor(_fab, seconds: 20, what: 'the vault');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ r39_3
  realityFlow('r39_3_offline_add_honest_saved_once_offline_copy_bn200', 'Documents',
      'No internet: add says "needs internet", nothing on the server; online saves once; offline copy opens from the phone with no internet, labelled; Bangla 200%',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final title = 'Passport r39 ${_bnNum('$_tag')}';
    await f.step('no internet: adding a document says so honestly; nothing reaches the server', () async {
      await _openVault(f);
      await _net(f, 'block');
      try {
        // the line is a 4-second snack bar: look for it at once, not after a long settle
        await _addDoc(f, title, settleSeconds: 0.3);
        await f.waitFor(_sees(_bn.vaultNeedInternet), seconds: 20, what: 'the honest "needs internet" line');
        if (_sees('Exception').evaluate().isNotEmpty) throw TestFailure('a raw exception on screen');
        await f.shot('r39-3-offline-add');
      } finally {
        await _net(f, 'unblock');
      }
      if ((await f.net(() => _docs(f, title))).isNotEmpty) throw TestFailure('saved while "offline"?');
    });
    await f.step('back online: the same document saves exactly once', () async {
      await f.pumpFor(const Duration(seconds: 3));
      await _addDoc(f, title);
      await f.eventually('the document on the server', () async => (await _docs(f, title)).isNotEmpty);
      await f.pumpFor(const Duration(seconds: 2));
      final n = (await f.net(() => _docs(f, title))).length;
      if (n != 1) throw TestFailure('$n copies on the server (want 1)');
      await f.waitFor(_listed(title), seconds: 15, what: 'the document in the list');
    });
    await f.step('"available offline" -> no internet -> the vault opens from the phone, labelled', () async {
      await f.tap(_listed(title).first, settleSeconds: 2);
      final sw = find.byKey(const Key('vault_offline_switch'));
      await f.scrollToBuilt(sw, what: 'the offline switch');
      await f.tap(sw, settleSeconds: 3);
      await f.eventually('the encrypted copy is on this phone', () async {
        final idx = await VaultOffline.instance.index();
        return idx.values.any((e) => _latin('${e.meta['title']}') == _latin(title));
      });
      await f.shot('r39-3-offline-on');
      await f.backToHome();
      await _net(f, 'block');
      try {
        await _openVault(f);
        await f.waitFor(find.byKey(const Key('vault_offline_banner')), seconds: 25, what: 'the "from this phone" banner');
        await f.waitFor(_listed(title), seconds: 10, what: 'the document from the phone copy');
        await f.shot('r39-3-offline-copy');
      } finally {
        await _net(f, 'unblock');
      }
    });
    await f.step('Bangla at 200 % text: lock screen + list, no overflow', () async {
      await f.backToHome();
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      try {
        await f.pumpFor(const Duration(seconds: 1));
        await f.pushScreen(const VaultScreen(), settleSeconds: 3);
        await f.waitFor(_pinBox, seconds: 20, what: 'the PIN box at 200%');
        final e1 = f.tester.takeException();
        if (e1 != null) throw TestFailure('lock screen at 200%: $e1');
        await f.shot('r39-3-lock-200');
        await _enterPin(f, _pin);
        await f.waitFor(_fab, seconds: 20, what: 'the list at 200%');
        final e2 = f.tester.takeException();
        if (e2 != null) throw TestFailure('list at 200%: $e2');
        await f.shot('r39-3-list-200');
      } finally {
        f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      }
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));
}
