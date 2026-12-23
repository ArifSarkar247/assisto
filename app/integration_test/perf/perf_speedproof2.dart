// speed4252: open time of the main screens of board rows 42 (wedding & RSVP),
// 43 (ride & food), 44 (farmer mode), 49 (safety plans + guardians),
// 50 (linked devices + encrypted backup) and 52 (account & security), COLD and
// WARM, on the 2 GB CI emulator profile (perf2gb.yml, flows "s42".."s52"),
// measured exactly like perf_speedproof.dart (tap -> loaded screen, the
// route animation included, no skeleton / spinner left).
//
// Row 50 also measures the encrypted backup itself: "Create backup" -> the
// result card, and the longest the UI thread stood still meanwhile
// (`ui_stall_ms` = the biggest wall-clock gap between two pumped frames; a
// passphrase key derivation on the UI thread shows up here as a frozen
// screen).
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/push/push_service.dart' show appNavigatorKey;
import 'package:assisto/ds/ds_feedback.dart' show DsSkeleton;
import 'package:assisto/safe_plans/safe_plans_screen.dart';
import 'package:assisto/screens/account_security_screen.dart';
import 'package:assisto/screens/circle_guardians_screen.dart';
import 'package:assisto/screens/encrypted_backup_screen.dart';
import 'package:assisto/screens/farmer_mode_screen.dart';
import 'package:assisto/screens/messenger/linked_devices_screen.dart';
import 'package:assisto/screens/ride_food_screen.dart';
import 'package:assisto/screens/wedding_events_screen.dart';
import 'package:assisto/widgets/skeleton.dart' show Skeleton, SkeletonList;

import '../support/harness.dart';
import 'perf_probe.dart';

/// [T] is on screen and none of its content is a loading skeleton any more.
Finder _loaded<T extends Widget>() => find.byElementPredicate((e) {
      if (e.widget is! T) return false;
      var loading = false;
      void visit(Element c) {
        if (loading) return;
        final w = c.widget;
        if (w is SkeletonList || w is Skeleton || w is DsSkeleton) {
          loading = true;
          return;
        }
        c.visitChildElements(visit);
      }

      e.visitChildElements(visit);
      return !loading;
    });

Future<void> _pop(RFlow f) async {
  appNavigatorKey.currentState?.maybePop();
  await f.pumpFor(const Duration(milliseconds: 900));
}

/// The screen pushed twice: `<label>_cold`, back, `<label>_warm`.
Future<void> _push2(PerfFlowCtx p, String label, Widget Function() screen, Finder ready) async {
  await p.f.backToHome();
  for (final k in const ['cold', 'warm']) {
    try {
      await p.pushTimed('${label}_$k', screen(), ready: ready);
    } catch (e) {
      p.notes.add('${label}_$k: ${'$e'.split('\n').first}');
      p.opens['${label}_$k'] = {'ready_ms': null, 'timed_out': true, 'error': '$e'.split('\n').first};
    }
    if (k == 'cold') {
      await _pop(p.f);
      await p.f.pumpFor(const Duration(milliseconds: 600));
    }
  }
  await _pop(p.f);
}

/// Seed rows into one of the user's generic collections (idempotent: tops up).
Future<void> _seed(RFlow f, String path, int n, Map<String, dynamic> Function(int i) row) async {
  final api = await f.h.backend();
  await f.net(() async {
    final have = (await api.listItems(path)).length;
    for (var i = have; i < n; i++) {
      await api.createItem(path, row(i));
    }
  });
}

void registerSpeedproof2Flows() {
  // ---------------------------------------------- row 42: wedding & events
  perfFlow('s42_wedding', '৪২. বিয়ে ও ইভেন্ট', 'Wedding & events (40 guests)', (p) async {
    final f = p.f;
    await _seed(f, 'wedding/event', 1, (_) => {
          'title': 'Perf Wedding', 'event_date': '2027-01-15', 'venue': 'Perf Hall'});
    await _seed(f, 'wedding/guests', 40, (i) => {
          'name': 'Perf Guest ${i + 1}', 'phone': '0171800${(1000 + i)}',
          'rsvp': const ['yes', 'no', 'maybe', ''][i % 4], 'plus_ones': i % 3});
    await _seed(f, 'wedding/budget', 12, (i) => {
          'item': 'Perf item ${i + 1}', 'estimate': (i + 1) * 100000, 'paid': i * 50000});
    await _seed(f, 'wedding/tasks', 12, (i) => {
          'title': 'Perf task ${i + 1}', 'due': '2027-01-${(i % 28 + 1).toString().padLeft(2, '0')}',
          'done': i.isOdd});
    await _push2(p, 'wedding', () => const WeddingEventsScreen(), _loaded<WeddingEventsScreen>());
  });

  // ---------------------------------------------- row 43: ride & food
  perfFlow('s43_ridefood', '৪৩. রাইড ও খাবার', 'Ride & food launcher', (p) async {
    await _push2(p, 'ride_food', () => const RideFoodScreen(), find.byKey(const ValueKey('ride-dest')));
  });

  // ---------------------------------------------- row 44: farmer mode
  perfFlow('s44_farmer', '৪৪. কৃষক মোড', 'Farmer mode (20 crops + 20 animals)', (p) async {
    final f = p.f;
    await _seed(f, 'farmer/records', 20, (i) => {
          'name': 'Perf plot ${i + 1}', 'crop': 'boro', 'cost': 1200000, 'income': 1850000});
    await _seed(f, 'farmer/livestock', 20, (i) => {
          'kind': 'cow', 'name': 'Perf cow ${i + 1}', 'count': 1 + i % 3});
    await _push2(p, 'farmer', () => const FarmerModeScreen(), _loaded<FarmerModeScreen>());
  });

  // ---------------------------------------------- row 49: safety plans + guardians
  perfFlow('s49_safeplans', '৪৯. সেফটি প্ল্যান', 'Safety plans + guardians', (p) async {
    await _push2(p, 'safe_plans', () => const SafePlansScreen(), _loaded<SafePlansScreen>());
    await _push2(p, 'guardians', () => const CircleGuardiansScreen(), _loaded<CircleGuardiansScreen>());
  });

  // ---------------------------------------------- row 50: linked devices + backup
  perfFlow('s50_devices', '৫০. লিংকড ডিভাইস', 'Linked devices + encrypted backup', (p) async {
    final f = p.f;
    await _push2(p, 'linked_devices', () => const LinkedDevicesScreen(), _loaded<LinkedDevicesScreen>());
    await _push2(p, 'backup_screen', () => const EncryptedBackupScreen(),
        find.text(f.t.bkCreateBtn));
    // the backup itself: export -> key derivation -> seal -> result card
    await f.backToHome();
    await p.pushTimed('backup_open', const EncryptedBackupScreen(), ready: find.text(f.t.bkCreateBtn));
    // run 51352229036: enterText left the fields empty on the device (as
    // in s02), so the passphrase goes straight into the two controllers and
    // the button's own onPressed runs (= a tap on it)
    final fields = find.byType(TextField);
    for (final i in const [0, 1]) {
      f.tester.widget<TextField>(fields.at(i)).controller?.text = 'perf-pass-4252';
    }
    FocusManager.instance.primaryFocus?.unfocus();
    await f.pumpFor(const Duration(milliseconds: 600));
    final btn = find.ancestor(
        of: find.text(f.t.bkCreateBtn),
        matching: find.byWidgetPredicate((w) => w is ButtonStyleButton));
    await f.tester.ensureVisible(btn.first);
    await f.pumpFor(const Duration(milliseconds: 300));
    final press = f.tester.widget<ButtonStyleButton>(btn.first).onPressed;
    if (press == null) p.notes.add('backup_create: the button is disabled');
    final httpFrom = f.h.recorder.hits.length;
    final sw = Stopwatch()..start();
    press?.call();
    var last = 0;
    var stall = 0;
    int? done;
    while (sw.elapsedMilliseconds < 60000) {
      await f.tester.pump(const Duration(milliseconds: 16));
      final now = sw.elapsedMilliseconds;
      if (now - last > stall) stall = now - last;
      last = now;
      if (find.text(f.t.bkCreateBtn).evaluate().isEmpty &&
          find.text(f.t.bkEncrypting).evaluate().isEmpty) {
        done = now;
        break;
      }
    }
    p.opens['backup_create'] = {
      'ready_ms': done,
      'timed_out': done == null,
      'ui_stall_ms': stall,
      'http': [
        for (final x in f.h.recorder.hits.skip(httpFrom).take(10))
          {'m': x.method, 'p': x.path, 's': x.status, 'ms': x.ms}
      ],
    };
    p.out['backup_ui_stall_ms'] = stall;
    if (done == null) {
      p.notes.add('backup_create: no result in 60 s; '
          '${find.byType(TextField).evaluate().length} fields on screen');
    }
    await _pop(f);
  }, timeout: const Duration(minutes: 8));

  // ---------------------------------------------- row 52: account & security
  perfFlow('s52_security', '৫২. অ্যাকাউন্ট রিকভারি', 'Account & security page', (p) async {
    await _push2(p, 'account_security', () => const AccountSecurityScreen(),
        _loaded<AccountSecurityScreen>());
  });
}
