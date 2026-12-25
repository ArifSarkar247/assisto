// rows-3-11: speed of board row 11 (anti-theft & lost phone) on the 2 GB CI
// emulator profile (perf2gb.yml, flow "sw11", run with only=sw).
//
// Screens, each COLD (first open after the app started) and WARM (again):
//   * at_tile        — the "Lost phone" tile (route lost_stolen)
//   * at_my_lost     — "My lost phone" (server view + phones I watch)
//   * at_protection  — "Always-on protection" (engine state + this phone)
//   * at_timeline    — the protection timeline = the alert list (200 events)
//   * at_watched     — "Phones I watch" (A is B's trusted contact)
//
// Every timed step records (perf2gb.json -> flows[].opens[label]):
// first_frame_ms, ready_ms (data shown: no skeleton / spinner of the screen's
// own data left), ui_stall_ms and every request it made (client ms).
// Data: seed_perf's made-up anti-theft history of user A (perf flow notes).
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/ds/ds_feedback.dart' show DsSkeleton;
import 'package:assisto/push/push_service.dart' show appNavigatorKey;
import 'package:assisto/screens/always_on_protection_screen.dart';
import 'package:assisto/screens/my_lost_phone_screen.dart';
import 'package:assisto/screens/watched_phones_screen.dart';
import 'package:assisto/widgets/chatnav.dart';
import 'package:assisto/widgets/skeleton.dart' show Skeleton, SkeletonList;

import '../support/harness.dart';
import 'perf_probe.dart';

bool _loadingUnder(Element e) {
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
  return loading;
}

/// [T] is on screen and nothing under it is still a skeleton.
bool Function() _loaded<T>() => () {
  final es = find.byType(T).evaluate();
  return es.isNotEmpty && !_loadingUnder(es.first);
};

bool _hasKey(String k) => find.byKey(ValueKey(k)).evaluate().isNotEmpty;

/// Wait (max 12 s) until the app made no new request for ~1.5 s, so the app's
/// own start-up sync never runs inside a timed step.
Future<void> _quiet(RFlow f) async {
  var last = -1, same = 0;
  for (var i = 0; i < 24 && same < 3; i++) {
    await f.pumpFor(const Duration(milliseconds: 500));
    final n = f.h.recorder.hits.length;
    same = n == last ? same + 1 : 0;
    last = n;
  }
}

Future<void> _pop(RFlow f) async {
  appNavigatorKey.currentState?.maybePop();
  await f.pumpFor(const Duration(milliseconds: 900));
}

/// Time [trigger] -> first frame of a new top route -> [ready]; the longest
/// UI-thread stall in between.
Future<void> _timed(
  PerfFlowCtx p,
  String label,
  FutureOr<void> Function() trigger,
  bool Function() ready, {
  int capMs = 15000,
}) async {
  final f = p.f;
  final before = PerfFlowCtx.topRoute();
  final httpFrom = f.h.recorder.hits.length;
  final sw = Stopwatch()..start();
  await trigger();
  int? first;
  int? readyMs;
  var calmSince = -1;
  var last = sw.elapsedMilliseconds;
  var stall = last;
  while (sw.elapsedMilliseconds < capMs) {
    await f.tester.pump(const Duration(milliseconds: 16));
    final now = sw.elapsedMilliseconds;
    if (now - last > stall) stall = now - last;
    last = now;
    final top = PerfFlowCtx.topRoute();
    if (top == null || identical(top, before)) continue;
    first ??= now;
    final anim = top is ModalRoute ? top.animation : null;
    final settled = anim == null || anim.status == AnimationStatus.completed;
    var ok = false;
    try {
      ok = settled && ready();
    } catch (_) {}
    if (ok) {
      if (calmSince < 0) calmSince = now;
      if (now - calmSince >= 32) {
        readyMs = calmSince;
        break;
      }
    } else {
      calmSince = -1;
    }
  }
  p.opens[label] = <String, dynamic>{
    'first_frame_ms': first,
    'ready_ms': readyMs,
    'timed_out': readyMs == null,
    'ui_stall_ms': stall,
    'http': [
      for (final x in f.h.recorder.hits.skip(httpFrom).where((x) => !x.path.startsWith('/rt/')).take(30))
        {'m': x.method, 'p': x.path, 's': x.status, 'ms': x.ms},
    ],
  };
}

/// [open] cold then warm; one failing open never stops the flow.
Future<void> _twice(PerfFlowCtx p, String label, Future<void> Function(String l) open) async {
  for (final k in const ['cold', 'warm']) {
    await _quiet(p.f);
    try {
      await open('${label}_$k');
    } catch (e) {
      p.notes.add('${label}_$k: ${'$e'.split('\n').first}');
      p.opens['${label}_$k'] ??= {'ready_ms': null, 'timed_out': true, 'error': '$e'.split('\n').first};
    }
    await _pop(p.f);
    await p.f.pumpFor(const Duration(milliseconds: 600));
  }
}

Future<void> _push(PerfFlowCtx p, String label, Widget Function() screen, bool Function() ready) async {
  await p.f.backToHome();
  await _twice(p, label, (l) {
    final nav = appNavigatorKey.currentState;
    if (nav == null) throw TestFailure('no navigator');
    return _timed(p, l, () {
      unawaited(nav.push(MaterialPageRoute<void>(builder: (_) => screen())));
    }, ready);
  });
}

void registerSpeedproofSwFlows() {
  perfFlow(
    'sw11_antitheft',
    '১১. চুরি-রোধ ও হারানো ফোন',
    'Anti-theft: lost-phone tile, My lost phone, Always-on protection, the alert '
        'timeline (200 events) and Phones I watch, cold + warm',
    (p) async {
      final f = p.f;
      // the "Lost phone" tile the home / drawer opens
      await f.backToHome();
      await _twice(p, 'at_tile', (l) {
        final ctx = appNavigatorKey.currentContext;
        if (ctx == null) throw TestFailure('no navigator');
        return _timed(p, l, () {
          if (!ChatNav.push(ctx, 'lost_stolen')) throw TestFailure('route lost_stolen not available');
        }, () => _hasKey('svc-sections'));
      });
      await _push(
        p,
        'at_my_lost',
        () => const MyLostPhoneScreen(),
        () => _hasKey('mlp-lost-on') || _hasKey('mlp-lost-off'),
      );
      await _push(p, 'at_protection', () => const AlwaysOnProtectionScreen(), _loaded<AlwaysOnProtectionScreen>());
      await _push(p, 'at_timeline', () => const AntiTheftTimelineScreen(), () {
        final es = find.byType(AntiTheftTimelineScreen).evaluate();
        return es.isNotEmpty && !_loadingUnder(es.first) && find.byType(ListTile).evaluate().isNotEmpty;
      });
      // one watched phone opens straight into its page (at100-watch-status);
      // several = the list (at100-watch-<id>); none = the empty state
      await _push(p, 'at_watched', () => const WatchedPhonesScreen(), () {
        if (_hasKey('at100-watch-retry')) return false; // a failure is not "ready"
        if (_hasKey('at100-watch-status') || _hasKey('at100-watch-empty')) return true;
        final rows = find.byWidgetPredicate(
          (w) => w.key is ValueKey<String> && (w.key as ValueKey<String>).value.startsWith('at100-watch-'),
        );
        return rows.evaluate().isNotEmpty && _loaded<WatchedPhonesScreen>()();
      });
      await f.backToHome();
      await p.memory('after');
    },
  );
}
