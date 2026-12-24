// rel-40-46-55 (board rows 40 / 46 / 55, RELIABILITY) — emulator E2E proof.
// Run by e2e.yml with group=start+bloodguide (settings_e2eproof + the
// seed_rel_40_46_55 seed: the blood_donors flag for A and B, B = an O+ donor
// in Dhaka, none of A's old blood requests live). The REAL app against the
// REAL server; the network cut is a real TCP reject on the runner (the same
// REALITY_NETSPEED block / unblock as the crmsec flows).
//
//   rl1 (46)  urgent request in Bangla: no network -> the honest Bangla error
//             and every typed field still there (nothing lost); back online
//             ONE tap sends it; two taps in a row and the phone resending the
//             same request (a lost answer) still leave ONE request with ONE
//             notice for the donor
//   rl2 (46)  donor B says "I can donate" twice (a retry) -> the family is
//             told once, one line in the chat; "Blood found" sent twice at
//             the same moment -> one ends it, B is told once; the family's
//             same donor search 65 times (the hub reloads) never hits the
//             daily cap, a new search still works
//   rl3 (40)  Service guide offline: opened in English online, then Bangla
//             online, then OFFLINE in English and in Bangla -> each language
//             shows ITS OWN saved guides (before: the last fetched language
//             for both), never the error state
//   rl4 (40)  Student corner: delete a goal with no network -> "মুছে ফেলা
//             যায়নি", the goal stays (before: nothing was said); back online
//             the same delete removes it from the server
//   rl5 (55)  start-up stores on THIS phone: a hung settings store costs the
//             wait once, not on every read; a Keystore that hangs is asked
//             at most twice for a missing secret (real files on the device);
//             the previous launch's crash log reaches the REAL server once
//             the session is known
import 'dart:async';
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/blood_panel_api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/home_api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/blood/blood_request_form_screen.dart';
import 'package:assisto/screens/guide_screen.dart';
import 'package:assisto/screens/student_corner_screen.dart';
import 'package:assisto/security/secret_store.dart';
import 'package:assisto/services/startup_guard.dart';
import 'package:assisto/state.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../support/harness.dart';

final _tag = DateTime.now().millisecondsSinceEpoch % 100000;
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is EditableText && w.controller.text.contains(s)));

ApiClient _apiA(RFlow f, [String lang = 'bn']) =>
    ApiClient.detached(f.app.api.token ?? '')..lang = lang;

Future<void> _lang(RFlow f, String code) async {
  if (f.app.locale?.languageCode != code) {
    await f.net(() => f.app.setLocale(Locale(code), syncServer: false));
    await f.pumpFor(const Duration(seconds: 2));
  }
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

/// block = the phone cannot reach the test backend (runner-side TCP reset);
/// unblock = back. Same channel as the crmsec / homenet flows.
Future<void> _net(RFlow f, String arg) async {
  final file = 'rel_net_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

int _countIn(Map<String, dynamic> feed, List<String> needles) {
  final items = (feed['items'] as List?) ?? const [];
  return items.where((x) => needles.any((n) => '$x'.contains(n))).length;
}

/// The form: group A+, the tagged hospital, Dhaka, "real need" ticked.
Future<void> _fillForm(RFlow f, String hospital) async {
  await f.tap(find.byKey(const ValueKey('bp-req-g-A+')), settleSeconds: 1);
  await f.tester.enterText(find.byKey(const ValueKey('bp-req-hospital')), hospital);
  await f.tap(find.byKey(const ValueKey('bp-req-district')), settleSeconds: 2);
  // the district names come in the account's profile language
  final dhaka = find.byWidgetPredicate((w) => w is Text && (w.data == 'ঢাকা' || w.data == 'Dhaka'));
  await f.waitFor(dhaka, what: 'Dhaka in the district list');
  await f.tap(dhaka.last, settleSeconds: 2);
  final area = find.byKey(const ValueKey('bp-req-area'));
  await f.tester.ensureVisible(area);
  await f.tester.enterText(area, 'মিরপুর');
  final real = find.byKey(const ValueKey('bp-req-real'));
  await f.scrollTo(real);
  await f.tap(real, settleSeconds: 1);
}

/// Plain call: inside [RFlow.eventually] (already runAsync) or via f.net.
Future<List<Map>> _mine(ApiClient api, String hospital) async {
  final r = await api.getJson('/blood-panel/requests');
  return (r['mine'] as List).cast<Map>().where((x) => '${x['hospital']}' == hospital).toList();
}

/// A hung legacy Keystore, as on the ColorOS / MIUI phones: every probe
/// waits [wait] and then gives up (not answered).
class _StuckKeystore implements LegacySecrets, LegacyProbe {
  _StuckKeystore(this.wait);
  final Duration wait;
  int probes = 0;

  @override
  Future<({String? value, bool answered})> probe(String name) async {
    probes++;
    await Future<void>.delayed(wait);
    return (value: null, answered: false);
  }

  @override
  Future<String?> read(String name) async => (await probe(name)).value;

  @override
  Future<void> delete(String name) async {}
}

void registerRel404655Flows() {
  // ------------------------------------------------------------ rl1
  realityFlow('rl1_blood_offline_kept_double_tap_resend_one_request_bn', 'Blood donor',
      'Urgent request in Bangla: offline -> honest error, nothing typed lost; online one request even after two taps and a resent request; the donor is told once',
      (f) async {
    await f.home();
    await _online(f);
    await _lang(f, 'bn');
    final api = _apiA(f);
    final b = await f.h.backend(userB: true);
    final hospital = 'ঢাকা মেডিকেল কলেজ হাসপাতাল rl$_tag';
    final cfg = await f.net(() => api.bpConfig());
    if (cfg['enabled'] != true) throw TestFailure('blood_donors is off for A: $cfg');
    await f.step('no network: the form says so honestly and keeps every field', () async {
      await f.pushScreen(BloodRequestFormScreen(config: cfg), settleSeconds: 2);
      await _fillForm(f, hospital);
      await f.shot('rl1-form-bn');
      await _net(f, 'block');
      try {
        final submit = find.byKey(const ValueKey('bp-req-submit'));
        await f.scrollTo(submit);
        await f.tap(submit, settleSeconds: 1);
        await f.waitFor(find.text(_bn.bpErrGeneric), seconds: 30, what: 'the honest Bangla error');
        await f.shot('rl1-offline-error');
        // nothing typed is lost: the hospital + area are still in the boxes
        if (_sees(hospital).evaluate().isEmpty) throw TestFailure('the hospital text was lost');
        if (_sees('মিরপুর').evaluate().isEmpty) throw TestFailure('the area text was lost');
        if (find.byType(BloodRequestFormScreen).evaluate().isEmpty) {
          throw TestFailure('the form closed on the error');
        }
      } finally {
        await _net(f, 'unblock');
      }
    });
    int? rid;
    await f.step('back online: two taps in a row -> ONE request on the server', () async {
      final submit = find.byKey(const ValueKey('bp-req-submit'));
      FocusManager.instance.primaryFocus?.unfocus(); // no keyboard over the button
      await f.pumpFor(const Duration(seconds: 1));
      await f.scrollTo(submit);
      await f.tester.ensureVisible(submit);
      await f.pumpFor(const Duration(milliseconds: 600));
      await f.waitFor(submit.hitTestable(), what: 'the send button on screen');
      // two taps back to back (no frame between them)
      await f.tester.tap(submit.hitTestable().first, warnIfMissed: false);
      await f.tester.tap(submit.hitTestable().first, warnIfMissed: false);
      await f.pumpFor(const Duration(seconds: 4));
      await f.eventually('the request is live on the server', () async {
        final mine = await _mine(api, hospital);
        if (mine.isEmpty) return false;
        rid = mine.first['id'] as int;
        return true;
      });
      await f.pumpFor(const Duration(seconds: 3));
      final mine = await f.net(() => _mine(api, hospital));
      if (mine.length != 1) throw TestFailure('${mine.length} requests for one form (want 1)');
      if (find.byType(BloodRequestFormScreen).evaluate().isNotEmpty) {
        throw TestFailure('the form did not close after the request was sent');
      }
      await f.shot('rl1-sent');
    });
    await f.step('the phone resends the same request (lost answer) -> the same request', () async {
      final det = await f.net(() => api.bpRequest(rid!));
      final again = await f.net(() => api.bpCreateRequest({
            'blood_group': det['blood_group'], 'units': det['units'],
            'hospital': det['hospital'], 'area_text': det['area_text'],
            'district': 'dhaka', 'needed_by': det['needed_by'],
            'radius_km': det['radius_km'], 'note': det['note'],
          }));
      if (again['ok'] != true) throw TestFailure('the resend was refused: $again');
      final same = (again['request'] as Map?)?['id'];
      if (same != rid) throw TestFailure('the resend made request $same (want $rid)');
      final mine = await f.net(() => _mine(api, hospital));
      if (mine.length != 1) throw TestFailure('${mine.length} requests after the resend');
      f.note('resend -> request $rid again (one row)');
    });
    await f.step('donor B (O+, Dhaka) has it once: one notice, listed once', () async {
      await f.eventually('the request is in B\'s nearby list', () async {
        final r = await b.getJson('/blood-panel/requests');
        return (r['near'] as List).where((x) => (x as Map)['id'] == rid).length == 1;
      });
      await f.pumpFor(const Duration(seconds: 3)); // a late second fan-out would land now
      final feed = await f.net(() => b.getJson('/notif/feed'));
      final n = _countIn(feed, ['rl$_tag']);
      if (n != 1) throw TestFailure('B has $n notices for one request (want 1)');
    });
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ rl2
  realityFlow('rl2_blood_i_can_twice_found_twice_search_repeat_once', 'Blood donor',
      '"I can donate" twice -> the family is told once; "Blood found" twice at once -> B told once; the same search 65 times never hits the cap',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f, 'en');
    final b = await f.h.backend(userB: true);
    final hospital = 'Mugda Medical College Hospital rl$_tag';
    int? rid;
    await f.step('A asks (API), B answers "I can donate" twice (a retry)', () async {
      final r = await f.net(() => api.bpCreateRequest({
            'blood_group': 'A+', 'units': 1, 'hospital': hospital, 'area_text': 'Mugda',
            'district': 'dhaka', 'radius_km': 10,
            'needed_by': DateTime.now().toUtc().add(const Duration(hours: 5)).toIso8601String(),
          }));
      if (r['ok'] != true) throw TestFailure('request refused: $r');
      rid = (r['request'] as Map)['id'] as int;
      final before = _countIn(await f.net(() => api.getJson('/notif/feed')),
          ['A donor can help', 'একজন দাতা রাজি']);
      for (var i = 0; i < 2; i++) {
        final x = await f.net(() => b.bpAct(rid!, 'respond', {'answer': 'can'}));
        if (x['ok'] != true) throw TestFailure('B\'s answer ${i + 1} failed: $x');
      }
      await f.pumpFor(const Duration(seconds: 2));
      final after = _countIn(await f.net(() => api.getJson('/notif/feed')),
          ['A donor can help', 'একজন দাতা রাজি']);
      if (after - before != 1) throw TestFailure('the family was told ${after - before} times (want 1)');
      final det = await f.net(() => api.bpRequest(rid!));
      final resp = (det['responders'] as List).cast<Map>();
      if (resp.length != 1) throw TestFailure('${resp.length} responders (want 1)');
      if (resp.first['phone'] != null) throw TestFailure('the private number was shown');
      final th = await f.net(() => api.bpThread(resp.first['thread_id'] as int));
      final lines = (th['messages'] as List)
          .where((m) => '${(m as Map)['text']}'.contains('রক্ত দিতে পারব') || '${m['text']}'.contains('I can donate'))
          .length;
      if (lines != 1) throw TestFailure('$lines "I can donate" lines in the chat (want 1)');
    });
    await f.step('"Blood found" sent twice at the same moment -> ended once, B told once', () async {
      final beforeB = _countIn(await f.net(() => b.getJson('/notif/feed')),
          ['Blood arranged', 'রক্তের ব্যবস্থা হয়েছে']);
      final both = await f.net(() => Future.wait([
            api.bpAct(rid!, 'found'),
            api.bpAct(rid!, 'found'),
          ]));
      final codes = both.map((x) => x['_status']).toList()..sort();
      if (!(codes.first == 200 && codes.last == 400)) {
        throw TestFailure('the two "found" taps answered $codes (want one 200, one 400)');
      }
      await f.pumpFor(const Duration(seconds: 2));
      final afterB = _countIn(await f.net(() => b.getJson('/notif/feed')),
          ['Blood arranged', 'রক্তের ব্যবস্থা হয়েছে']);
      if (afterB - beforeB != 1) throw TestFailure('B was told ${afterB - beforeB} times (want 1)');
      final det = await f.net(() => api.bpRequest(rid!));
      if (det['state'] != 'fulfilled') throw TestFailure('state ${det['state']}');
    });
    await f.step('the same donor search 65 times (hub reloads) -> never "too many"', () async {
      final q = {'group': 'O+', 'district': 'dhaka', 'radius': '10'};
      for (var i = 0; i < 65; i++) {
        final r = await f.net(() => api.bpDonors(q));
        if (r['ok'] != true) throw TestFailure('search ${i + 1} refused: $r');
      }
      final other = await f.net(() => api.bpDonors({'group': 'O-', 'district': 'dhaka', 'radius': '25'}));
      if (other['ok'] != true) throw TestFailure('a new search was refused: $other');
      f.note('65 identical searches + 1 new: all answered');
    });
  }, timeout: const Duration(minutes: 5));

  // ------------------------------------------------------------ rl3
  realityFlow('rl3_guide_offline_own_language_copy', 'Service guide',
      'Service guide offline: English and Bangla each show their OWN saved guides, never the error',
      (f) async {
    await f.home();
    await _online(f);
    const en = 'National ID (NID)';
    const bn = 'জাতীয় পরিচয়পত্র (NID)';
    Future<void> open(String want, String shot) async {
      await f.pushScreen(const GuideScreen(), settleSeconds: 4);
      await f.waitFor(_sees(want), seconds: 25, what: 'the guide "$want"');
      if (find.text(_bn.loadFailed).evaluate().isNotEmpty ||
          find.text(_bn.lifebarGuideNeedNetTitle).evaluate().isNotEmpty) {
        throw TestFailure('the error state is shown');
      }
      await f.shot(shot);
      await f.backToHome();
    }

    await f.step('online: English, then Bangla (each saved on the phone)', () async {
      await _lang(f, 'en');
      await open(en, 'rl3-en-online');
      await _lang(f, 'bn');
      await open(bn, 'rl3-bn-online');
    });
    await f.step('offline: English shows the English copy, Bangla the Bangla copy', () async {
      await _net(f, 'block');
      try {
        await _lang(f, 'en');
        await open(en, 'rl3-en-offline');
        if (_sees(bn).evaluate().isNotEmpty) throw TestFailure('Bangla guides in English');
        await _lang(f, 'bn');
        await f.pushScreen(const GuideScreen(), settleSeconds: 4);
        await f.waitFor(_sees(bn), seconds: 25, what: 'the Bangla copy offline');
        if (_sees(en).evaluate().isNotEmpty) {
          throw TestFailure('English guides shown in Bangla offline (the old single copy)');
        }
        await f.shot('rl3-bn-offline');
        await f.backToHome();
      } finally {
        await _net(f, 'unblock');
      }
    });
    await f.step('back to English', () => _lang(f, 'en'));
  }, timeout: const Duration(minutes: 5));

  // ------------------------------------------------------------ rl4
  realityFlow('rl4_student_offline_delete_honest_then_deleted', 'Student corner',
      'Student corner: delete offline -> "could not delete", the goal stays; online the delete reaches the server',
      (f) async {
    await f.home();
    await _online(f);
    await _lang(f, 'bn');
    final api = _apiA(f);
    final title = 'অধ্যায় ৩ পড়া rl$_tag';
    final made = await f.net(() => api.createItem('student/goals', {'title': title, 'done': false}));
    final gid = made['id'] as int;
    // the row's own delete button, by its tooltip (what a screen reader reads)
    Finder del() => find.descendant(
        of: find.ancestor(of: _sees(title), matching: find.byType(ListTile)).first,
        matching: find.byTooltip(MaterialLocalizations.of(
                f.tester.element(find.byType(StudentCornerScreen)))
            .deleteButtonTooltip));
    Future<void> confirm() async {
      await f.tap(find.descendant(of: find.byType(AlertDialog), matching: find.byType(FilledButton)),
          settleSeconds: 3);
    }

    await f.step('the goal is in Student corner -> লক্ষ্য', () async {
      await f.pushScreen(const StudentCornerScreen(), settleSeconds: 4);
      await f.tap(find.text(_bn.studentTabGoals), settleSeconds: 2);
      await f.waitFor(_sees(title), seconds: 20, what: 'the goal');
      await f.shot('rl4-goal');
    });
    await f.step('no network: delete -> "মুছে ফেলা যায়নি", the goal stays', () async {
      await _net(f, 'block');
      try {
        await f.tap(del(), settleSeconds: 2);
        await confirm();
        await f.waitFor(find.text(_bn.deleteFailed), seconds: 30, what: 'the honest "could not delete"');
        if (_sees(title).evaluate().isEmpty) throw TestFailure('the goal vanished offline');
        await f.shot('rl4-offline-delete');
      } finally {
        await _net(f, 'unblock');
      }
    });
    await f.step('back online: the same delete removes it on the server', () async {
      await f.tap(del(), settleSeconds: 2);
      await confirm();
      await f.eventually('the goal is gone from the server', () async {
        final rows = await api.listItems('student/goals');
        return !rows.any((x) => x['id'] == gid);
      });
      await f.pumpFor(const Duration(seconds: 2));
      if (_sees(title).evaluate().isNotEmpty) throw TestFailure('the deleted goal is still listed');
      await f.shot('rl4-deleted');
      await f.backToHome();
    });
    await f.step('back to English', () => _lang(f, 'en'));
  }, timeout: const Duration(minutes: 4));

  // ------------------------------------------------------------ rl5
  realityFlow('rl5_start_stores_hung_keystore_crash_log_device', 'App start',
      'Start-up stores on this phone: hung settings wait once, a stuck Keystore is asked at most twice, the last crash log reaches the server',
      (f) async {
    await f.home();
    await _online(f);
    await f.step('a HUNG settings store: 4 reads wait once (~3 s), not 4 x 3 s', () async {
      final ms = await f.net(() async {
        Settings.prefsProvider = () => Completer<SharedPreferences>().future;
        final sw = Stopwatch()..start();
        try {
          for (final k in ['theme_mode', 'locale', 'onboarded', 'feature_flags_v1']) {
            await Settings.getString(k);
          }
        } finally {
          Settings.prefsProvider = SharedPreferences.getInstance;
        }
        return sw.elapsedMilliseconds;
      });
      f.note('4 reads on a hung store: $ms ms (before the fix ~12000)');
      if (ms > 6000) throw TestFailure('4 reads took $ms ms');
      // the real store answers again right after
      final v = await f.net(() async {
        await Settings.setString('rel55_probe', 'ok$_tag');
        return Settings.getString('rel55_probe');
      });
      if (v != 'ok$_tag') throw TestFailure('the store did not come back: $v');
    });
    await f.step('a stuck Keystore (real files on this phone): asked at most twice', () async {
      final res = await f.net(() async {
        final base = await getApplicationSupportDirectory();
        final dir = Directory('${base.path}/rel55_$_tag');
        final ks = _StuckKeystore(const Duration(seconds: 3));
        final times = <int>[];
        try {
          for (var start = 0; start < 4; start++) {
            final s = SecretStore(dir: () async => dir, legacy: ks);
            final sw = Stopwatch()..start();
            final v = await s.read('token');
            times.add(sw.elapsedMilliseconds);
            if (v != null) throw TestFailure('a value from nowhere: $v');
          }
        } finally {
          if (await dir.exists()) await dir.delete(recursive: true);
        }
        return (times, ks.probes);
      });
      final (times, probes) = res;
      f.note('signed-out starts read the token in $times ms; Keystore asked $probes times');
      if (probes != 2) throw TestFailure('the stuck Keystore was asked $probes times (want 2)');
      if (times[2] > 500 || times[3] > 500) throw TestFailure('starts 3-4 still waited: $times');
    });
    await f.step('the previous launch\'s crash log reaches the server once signed in', () async {
      final mark = f.httpMark;
      final ok = await f.net(() async {
        await StartupGuard.recordError('rel55 device probe $_tag (not a real crash)');
        return StartupGuard.uploadPrevious(
          ready: () => !f.app.loading,
          signedIn: () => f.app.loggedIn,
          send: (log) => f.app.api.reportStartupCrash(log),
        );
      });
      if (!ok) throw TestFailure('the log was not sent');
      f.expectHttp('POST', '/client/crash-report', since: mark);
      final left = await f.net(StartupGuard.takeError);
      if (left != null) throw TestFailure('the log is still on the phone: $left');
    });
  }, timeout: const Duration(minutes: 4));
}
