// e2e-60 (board row 60: digital inheritance / nominee access) — emulator E2E
// proof. Run by e2e.yml with group=start+row60 (settings_e2eproof + the
// seed_row60 seed: A's nominees cleared, ONE nominee "করিম (গ্রেস শেষ)" whose
// release was requested 49 h ago — the only stand-in for real time passing).
// The REAL app against the REAL server, in Bangla.
//
//   nr1  Nominee screen -> add রহিমা (emergency + final wishes; the two
//        triggers that are not wired yet are shown as "not ready", not
//        offered) -> armed, nothing opens; Manage access -> Request release
//        -> the second confirmation -> pending with the grace time left,
//        "Open now" disabled AND refused by the server; Cancel release ->
//        armed at once (server too)
//   nr2  করিম (grace over) -> Open now -> final confirmation -> open (only
//        emergency + insurance); the honest line (no nominee view yet);
//        the nominee's own phone (user B) reads none of A's rows; Revoke ->
//        armed, closed
//   nr3  Offline: the screen with NO network -> honest error + Try again ->
//        online -> the list; Request release offline -> the internet line,
//        nothing changed on the server; Bangla 200%: list, add form, sheet
//   nr4  merge-03-06 (owner yes 24 Dec, mockup 06_legacy_inactivity): the
//        nominee screen -> "If I stop responding" on the REAL server: default
//        60 days selected; the SMS/call step shows the server's honest reason
//        (no SMS gateway / cost not covered on CI) while the free steps are
//        listed; Save with fewer than 2 trusted people is refused before it
//        is sent (server rule unchanged); Bangla 200% without layout errors
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/nominee_screen.dart';
import 'package:assisto/legacy/legacy_screens.dart';
import 'package:assisto/widgets/nominee_release_sheet.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = 'N${DateTime.now().millisecondsSinceEpoch % 100000}';
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

const _rahima = 'রহিমা খাতুন';
const _karim = 'করিম (গ্রেস শেষ)';

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)));

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'bn';
  return c;
}

/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'nr_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

void _noLayoutError(RFlow f, String where) {
  final e = f.tester.takeException();
  if (e != null) throw TestFailure('layout error at 200% ($where): ${'$e'.split('\n').first}');
}

/// HTTP status of [fn] — caught INSIDE the async closure (tester.runAsync
/// swallows a throw and hands back null).
Future<int> _status(RFlow f, Future<Object?> Function() fn) async {
  final st = await f.net<int?>(() async {
    try {
      await fn();
      return 200;
    } on ApiException catch (e) {
      return e.status ?? 0;
    } catch (_) {
      return -1;
    }
  });
  return st ?? -2;
}

Future<String> _refusal(RFlow f, Future<Object?> Function() fn) async =>
    await f.net<String?>(() async {
      try {
        await fn();
        return '';
      } on ApiException catch (e) {
        return e.message;
      } catch (e) {
        return '$e';
      }
    }) ??
    '';

Future<List<Map<String, dynamic>>> _rows(RFlow f, ApiClient api) async {
  final l = await f.net(() => api.listItems('nominees'));
  return [for (final x in l) x.cast<String, dynamic>()];
}

Future<Map<String, dynamic>> _row(RFlow f, ApiClient api, String name) async {
  final m = (await _rows(f, api)).where((x) => x['name'] == name).toList();
  if (m.length != 1) throw TestFailure('expected ONE server row "$name", got ${m.length}');
  return m.single;
}

/// Open the nominee screen the way a user does (drawer search -> Family ->
/// Nominee access), falling back to the same ChatNav route the home chat uses.
Future<void> _openNominees(RFlow f) async {
  await f.openFeature(_bn.nominee, 'nominee');
  if (!await f.appears(find.byType(NomineeScreen), seconds: 12)) {
    f.note('route did not land on NomineeScreen; pushed it');
    await f.backToHome();
    await f.pushScreen(const NomineeScreen());
  }
  await f.waitFor(find.byType(NomineeScreen), seconds: 20, what: 'Nominee screen');
}

Future<void> _manage(RFlow f, int id) async {
  final b = find.byKey(Key('nominee-manage-$id'));
  await f.scrollToBuilt(b, what: 'Manage access of nominee $id');
  await f.tap(b, settleSeconds: 2);
  await f.waitFor(find.byType(NomineeReleaseSheet), what: 'release sheet');
}

/// Close the top sheet like the system back gesture (the release sheet's
/// PopScope hands "changed" back so the list reloads).
Future<void> _closeSheet(RFlow f) async {
  for (final w in [find.byType(NomineeReleaseSheet), find.byKey(const Key('nominee-name'))]) {
    if (w.evaluate().isNotEmpty) {
      await Navigator.of(f.tester.element(w.first)).maybePop();
      await f.pumpFor(const Duration(seconds: 2));
      return;
    }
  }
}

/// Tap the dialog's confirm button (the last FilledButton in the dialog).
Future<void> _confirmDialog(RFlow f, String label) async {
  final b = find.descendant(of: find.byType(AlertDialog), matching: find.text(label));
  await f.waitFor(b, what: 'confirm "$label"');
  await f.tap(b.last, settleSeconds: 3);
}

void registerNomineeRow60Flows() {
  // ------------------------------------------------------------ nr4
  realityFlow('nr4_legacy_rule_honest_sms_bn', 'Digital inheritance',
      'If I stop responding (mockup 06): default 60 days from the server; the SMS/call step says honestly why it is skipped (no SMS gateway or cost not covered) while push + email are listed; Save without 2 trusted people refused before sending, server rule unchanged; Bangla 200%',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final before = await f.net(() => api.getJson('/legacy/rule'));
    if (before['window_days'] != 60 || before['window_default'] != 60) {
      throw TestFailure('server rule: $before');
    }
    final sms = ((before['paid_steps'] as Map)['sms'] as Map);
    if (sms['on'] == true) throw TestFailure('SMS must stay off on CI (no gateway / no legacy price): $sms');
    final honest =
        sms['why'] == 'sms_gateway_not_set' ? _bn.lgcStepSmsOffGateway : _bn.lgcStepSmsOffCost;
    await f.step('নমিনি পাতা -> সাড়া না দিলে', () async {
      await _openNominees(f);
      final row = find.byKey(const ValueKey('nominee-legacy-rule'));
      await f.scrollToBuilt(row, what: 'If I stop responding row');
      await f.tap(row, settleSeconds: 3);
      await f.waitFor(find.byType(LegacyRuleScreen), seconds: 20, what: 'rule page');
      await f.waitFor(find.text(_bn.lgcAsk), seconds: 20, what: 'the question');
      final chip = f.tester.widget<ChoiceChip>(find.descendant(
          of: find.byKey(const ValueKey('lgc-window-60')), matching: find.byType(ChoiceChip)));
      if (!chip.selected) throw TestFailure('60 days is not the selected default');
      await f.waitFor(find.text(_bn.lgcStepPush), what: 'free push + email step');
      await f.waitFor(find.text(honest), what: 'the honest SMS/call line');
      await f.shot('nr4-rule');
    });
    await f.step('৩০ দিন + Save without 2 trusted -> refused, server unchanged', () async {
      await f.tap(find.byKey(const ValueKey('lgc-window-30')), settleSeconds: 1);
      await f.tap(find.byKey(const ValueKey('lgc-save')), settleSeconds: 2);
      await f.waitFor(find.text(_bn.lgcErrTwo), what: 'pick 2 trusted people');
      final after = await f.net(() => api.getJson('/legacy/rule'));
      if (after['window_days'] != 60 || after['enabled'] == true) {
        throw TestFailure('a refused save changed the server: $after');
      }
      await f.shot('nr4-refused');
    });
    await f.step('Bangla 200%: the rule page', () async {
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      try {
        await f.pumpFor(const Duration(seconds: 2));
        _noLayoutError(f, 'legacy rule');
        await f.shot('nr4-200');
      } finally {
        f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      }
      await f.backToHome();
    });
  });

  // ------------------------------------------------------------ nr1
  realityFlow('nr1_save_request_grace_cancel', 'Digital inheritance',
      'Add a nominee in Bangla (emergency + final wishes) -> armed, nothing opens; Request release needs a second confirmation -> pending with grace time left, Open now disabled + refused by the server; owner cancels at once -> armed',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    late int id;
    await f.step('নমিনি পাতা -> seeded nominee listed', () async {
      await _openNominees(f);
      await f.waitFor(_sees(_karim), seconds: 20, what: 'the seeded nominee');
      await f.waitFor(_sees(_bn.nomineeAccessNeverSilent), what: 'the safety line');
      await f.shot('nr-list');
    });
    await f.step('add রহিমা: emergency + final wishes, owner_grant only', () async {
      await f.tap(find.text(_bn.nominee2), settleSeconds: 2);
      await f.waitFor(find.byKey(const Key('nominee-name')), what: 'add form');
      await f.tester.enterText(find.byKey(const Key('nominee-name')), _rahima);
      await f.pumpFor(const Duration(milliseconds: 500));
      await f.tester.enterText(find.byKey(const Key('nominee-contact')), '01700000002');
      await f.pumpFor(const Duration(milliseconds: 500));
      // the Save button is ON as soon as a name is typed (bug fixed)
      final save = find.byKey(const Key('nominee-save'));
      await f.scrollToBuilt(save, what: 'Save');
      if (f.tester.widget<FilledButton>(save).onPressed == null) {
        throw TestFailure('Save stays disabled after typing a name');
      }
      final wishes = find.text(_bn.nomineeScopeWishes);
      await f.scrollToBuilt(wishes, what: 'final wishes category');
      await f.tap(wishes, settleSeconds: 1);
      // the two triggers with no server job are honest "not ready", disabled
      final notReady = _sees(_bn.nomineeTriggerNotReady);
      await f.scrollToBuilt(notReady, what: 'not-ready line');
      final radios = f.tester.widgetList<RadioListTile<String>>(find.byType(RadioListTile<String>)).toList();
      final enabled = {for (final r in radios) r.value: r.onChanged != null};
      if (enabled['owner_grant'] != true || enabled['inactivity'] != false || enabled['multi_verify'] != false) {
        throw TestFailure('trigger options: $enabled (only owner_grant may be selectable)');
      }
      await f.shot('nr-add-form');
      await f.scrollToBuilt(save, what: 'Save');
      await f.tap(save, settleSeconds: 4);
      await f.waitFor(_sees(_rahima), seconds: 20, what: 'রহিমা in the list');
      final r = await _row(f, api, _rahima);
      id = r['id'] as int;
      if (r['release_state'] != 'armed' || r['activated'] == true) {
        throw TestFailure('a saved plan must open nothing: $r');
      }
      final scopes = (r['scopes'] as List).cast<String>().toSet();
      if (scopes.length != 2 || !scopes.containsAll(['emergency', 'wishes'])) {
        throw TestFailure('scopes on the server: $scopes');
      }
    });
    await f.step('request release -> second confirmation -> pending, grace left', () async {
      await _manage(f, id);
      await f.waitFor(find.byKey(const Key('nominee-state-armed')), what: 'armed');
      await f.tap(find.byKey(const Key('nominee-request-release')), settleSeconds: 2);
      // the dialog IS the second confirmation: Cancel there changes nothing
      await f.waitFor(find.text(_bn.nomineeRequestReleaseTitle), what: 'confirm dialog');
      await f.shot('nr-request-confirm');
      await _confirmDialog(f, _bn.nomineeRequestReleaseConfirm);
      await f.waitFor(find.byKey(const Key('nominee-state-pending')), seconds: 15, what: 'pending');
      await f.waitFor(find.byKey(const Key('nominee-grace-left')), what: 'grace time left');
      await f.waitFor(_sees('৪৭ ঘণ্টা'), what: 'grace 47 h .. in Bangla digits');
      final open = find.byKey(const Key('nominee-open-now'));
      await f.scrollToBuilt(open, what: 'Open now');
      if (f.tester.widget<OutlinedButton>(open).onPressed != null) {
        throw TestFailure('Open now must be disabled during the grace window');
      }
      await f.shot('nr-pending');
      final r = await _row(f, api, _rahima);
      if (r['release_state'] != 'pending' || ((r['grace_remaining_seconds'] ?? 0) as num) < 47 * 3600) {
        throw TestFailure('server not pending with ~48 h grace: $r');
      }
      // the server refuses too (a client cannot skip the grace window)
      Future<Object?> early() =>
          api.postJson('/nominees/$id/confirm-open', {'owner_confirmed': true});
      final st = await _status(f, early);
      if (st != 409) throw TestFailure('confirm-open inside the grace window answered $st (want 409)');
      final why = await _refusal(f, early);
      if (!why.contains('গ্রেস')) throw TestFailure('refusal not in Bangla: $why');
      if ((await _row(f, api, _rahima))['activated'] == true) throw TestFailure('opened!');
    });
    await f.step('owner cancels at once -> armed (server too)', () async {
      await f.tap(find.byKey(const Key('nominee-cancel-release')), settleSeconds: 3);
      await f.waitFor(find.byKey(const Key('nominee-state-armed')), seconds: 15, what: 'armed again');
      await f.shot('nr-cancelled');
      // (eventually() already runs the probe in runAsync: call the API directly)
      await f.eventually('server back to armed', () async {
        final r = (await api.listItems('nominees')).firstWhere((x) => x['name'] == _rahima);
        return r['release_state'] == 'armed' && r['release_requested_at'] == null;
      });
      await _closeSheet(f);
    });
  });

  // ------------------------------------------------------------ nr2
  realityFlow('nr2_release_after_grace_revoke', 'Digital inheritance',
      'Grace over -> Open now -> final confirmation -> open with only the chosen categories + the honest no-nominee-view line; the nominee\'s own phone (B) reads none of A\'s rows; Revoke -> armed',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final k = await _row(f, api, _karim);
    final id = k['id'] as int;
    if (k['release_state'] != 'pending' || k['grace_remaining_seconds'] != 0) {
      throw TestFailure('seed: করিম must be pending with the grace over: $k');
    }
    await f.step('করিম: pending, grace over -> Open now -> final confirm -> open', () async {
      await _openNominees(f);
      await f.waitFor(_sees(_karim), seconds: 20, what: 'করিম');
      await _manage(f, id);
      await f.waitFor(find.byKey(const Key('nominee-state-pending')), what: 'pending');
      final open = find.byKey(const Key('nominee-open-now'));
      await f.scrollToBuilt(open, what: 'Open now');
      if (f.tester.widget<OutlinedButton>(open).onPressed == null) {
        throw TestFailure('Open now disabled although the grace window is over');
      }
      await f.tap(open, settleSeconds: 2);
      await f.waitFor(find.text(_bn.nomineeOpenNowTitle), what: 'final confirmation');
      await f.shot('nr-open-confirm');
      await _confirmDialog(f, _bn.nomineeOpenNowConfirm);
      await f.waitFor(find.byKey(const Key('nominee-state-open')), seconds: 15, what: 'open');
      await f.waitFor(_sees(_bn.nomineeStatusOpenDesc), what: 'the honest open line');
      await f.shot('nr-open');
      final r = await _row(f, api, _karim);
      final scopes = (r['scopes'] as List).cast<String>().toSet();
      if (r['release_state'] != 'open' || scopes.length != 2 ||
          !scopes.containsAll(['emergency', 'insurance'])) {
        throw TestFailure('server after open: $r');
      }
    });
    await f.step('the nominee\'s phone (B) reads none of A\'s rows', () async {
      final b = await f.h.backend(userB: true);
      final mine = await f.net<List<Map<String, dynamic>>?>(() async {
        try {
          return await b.listItems('nominees');
        } catch (_) {
          return null;
        }
      });
      if (mine == null) throw TestFailure('B could not list nominees (want an empty list)');
      if (mine.any((x) => x['name'] == _karim || x['name'] == _rahima)) {
        throw TestFailure('B sees A\'s nominee rows');
      }
      final read = await _status(f, () => b.getJson('/nominees/$id/'));
      if (read != 404) throw TestFailure('B reading A\'s nominee answered $read (want 404)');
      final cancel = await _status(f, () => b.postJson('/nominees/$id/cancel-release'));
      if (cancel != 404) throw TestFailure('B cancelling A\'s nominee answered $cancel (want 404)');
      if ((await _row(f, api, _karim))['release_state'] != 'open') {
        throw TestFailure('B\'s attempt changed A\'s nominee');
      }
    });
    await f.step('Revoke -> armed, closed (server too)', () async {
      final rv = find.byKey(const Key('nominee-revoke'));
      await f.scrollToBuilt(rv, what: 'Revoke');
      await f.tap(rv, settleSeconds: 3);
      await f.waitFor(find.byKey(const Key('nominee-state-armed')), seconds: 15, what: 'armed');
      await f.shot('nr-revoked');
      final r = await _row(f, api, _karim);
      if (r['release_state'] != 'armed' || r['activated'] == true) {
        throw TestFailure('server after revoke: $r');
      }
      await _closeSheet(f);
    });
  });

  // ------------------------------------------------------------ nr3
  realityFlow('nr3_nominee_sees_nothing_offline_bn200', 'Digital inheritance',
      'Offline: the nominee screen says so honestly + Try again -> online list; Request release offline -> the internet line, server unchanged; Bangla 200%: list, add form, release sheet without layout errors',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final id = (await _row(f, api, _rahima))['id'] as int;
    // independent of nr1's outcome: start from a dormant plan
    await _status(f, () => api.postJson('/nominees/$id/cancel-release'));
    try {
      await f.step('offline open -> honest error -> Try again online', () async {
        await f.backToHome();
        await _net(f, 'block');
        await f.pushScreen(const NomineeScreen());
        await f.waitFor(find.text(_bn.loadFailed), seconds: 40, what: 'offline error');
        await f.waitFor(find.text(_bn.checkInternetRetry), what: 'the internet line');
        await f.shot('nr-offline');
        await _net(f, 'unblock');
        await f.tap(find.text(_bn.retry), settleSeconds: 4);
        await f.waitFor(_sees(_rahima), seconds: 20, what: 'list after Try again');
      });
      await f.step('Request release offline -> internet line, nothing changed', () async {
        await _manage(f, id);
        await f.waitFor(find.byKey(const Key('nominee-state-armed')), what: 'armed');
        await _net(f, 'block');
        await f.tap(find.byKey(const Key('nominee-request-release')), settleSeconds: 2);
        await _confirmDialog(f, _bn.nomineeRequestReleaseConfirm);
        await f.waitFor(find.text(_bn.checkInternetRetry), seconds: 40, what: 'offline snack');
        await f.waitFor(find.byKey(const Key('nominee-state-armed')), what: 'still armed');
        await f.shot('nr-offline-request');
        await _net(f, 'unblock');
        final r = await _row(f, api, _rahima);
        if (r['release_state'] != 'armed') throw TestFailure('offline request changed the server: $r');
        await _closeSheet(f);
      });
    } finally {
      await _online(f);
    }
    await f.step('Bangla 200%: list, add form, release sheet', () async {
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      try {
        await f.backToHome();
        await f.pushScreen(const NomineeScreen());
        await f.waitFor(_sees(_karim), seconds: 20, what: 'list at 200%');
        await f.scrollToBuilt(find.byKey(Key('nominee-manage-$id')), what: 'রহিমা at 200%');
        _noLayoutError(f, 'list');
        await f.shot('nr-200-list');
        await _manage(f, id);
        _noLayoutError(f, 'release sheet');
        await f.shot('nr-200-sheet');
        await _closeSheet(f);
        await f.tap(find.text(_bn.nominee2), settleSeconds: 2);
        await f.waitFor(find.byKey(const Key('nominee-name')), what: 'add form at 200%');
        _noLayoutError(f, 'add form');
        await f.shot('nr-200-form');
        await _closeSheet(f);
      } finally {
        f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      }
    });
  });
}
