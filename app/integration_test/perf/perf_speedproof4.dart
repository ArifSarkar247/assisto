// speed-53-61: speed of board rows 53 (Nearby emergency list) and 61 (City
// Service: routes and fares) on the 2 GB CI emulator profile (perf2gb.yml,
// flows "sz53" / "sz61", run with only=sz).
//
// Every timed step records (in perf2gb.json -> flows[].opens[label]):
//   * first_frame_ms  — the new screen's first frame (route on top);
//   * first_result_ms — the first useful result on screen (Nearby: the first
//                       place card, even from the phone's saved copy);
//   * ready_ms        — the step is DONE: the list / route / fare is shown,
//                       no skeleton / spinner left, route animation finished
//                       (Nearby: and the list is confirmed by the server);
//   * ui_stall_ms     — the longest the UI thread stood still meanwhile;
//   * http            — every request the step made (client ms).
//
// Data: seed_perf's made-up Dhaka area (3,500 emergency places) and the
// small sample Dhaka transit network (Farmgate -> Motijheel).
//
// city-blood-best: flow "sz46" (board row 46, Blood donor) — the hub opens
// cold / warm and lists donors from seed_perf's 3,220 made-up donors (user
// A is a B+ donor in Dhaka, so the hub searches by itself), another blood
// group, the urgent request form.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/ds/ds_feedback.dart' show DsSkeleton;
import 'package:assisto/nearby/area_cache.dart';
import 'package:assisto/nearby/phone_country.dart';
import 'package:assisto/push/push_service.dart' show appNavigatorKey;
import 'package:assisto/ds/ds_surfaces.dart' show DsSurface;
import 'package:assisto/screens/blood/blood_hub_screen.dart';
import 'package:assisto/screens/blood/blood_request_form_screen.dart';
import 'package:assisto/screens/city/city_metro_screen.dart';
import 'package:assisto/screens/city/city_service_screen.dart';
import 'package:assisto/screens/nearby_screen.dart';
import 'package:assisto/widgets/nearby_category_bar.dart';
import 'package:assisto/widgets/nearby_data.dart';
import 'package:assisto/widgets/nearby_place_card.dart';
import 'package:assisto/widgets/skeleton.dart' show Skeleton, SkeletonList;

import '../support/harness.dart';
import 'perf_probe.dart';

const _farmgate = (lat: 23.7577, lon: 90.3897);

bool _loadingUnder(Element e) {
  var loading = false;
  void visit(Element c) {
    if (loading) return;
    final w = c.widget;
    if (w is SkeletonList ||
        w is Skeleton ||
        w is DsSkeleton ||
        (w is CircularProgressIndicator && w.value == null) ||
        (w is LinearProgressIndicator && w.value == null)) {
      loading = true;
      return;
    }
    c.visitChildElements(visit);
  }

  e.visitChildElements(visit);
  return loading;
}

/// Wait (max 12 s) until the app made no new request for ~1.5 s: the app's
/// own start-up sync (My Circle receipts, calls, budgets ...) must not run
/// inside a timed step — on the first flow after a cold process start it
/// froze the UI for ~0.5 s and was charged to whichever screen opened first.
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

/// Time [trigger] -> first frame of a new top route -> [early] (optional) ->
/// [ready]; the longest UI-thread stall in between. [sameRoute]: a step
/// inside the open screen.
Future<Map<String, dynamic>> _timed(
  PerfFlowCtx p,
  String label,
  FutureOr<void> Function() trigger,
  bool Function() ready, {
  bool Function()? early,
  bool sameRoute = false,
  int capMs = 15000,
}) async {
  final f = p.f;
  final before = PerfFlowCtx.topRoute();
  final httpFrom = f.h.recorder.hits.length;
  final sw = Stopwatch()..start();
  await trigger();
  int? first;
  int? firstResult;
  int? readyMs;
  var calmSince = -1;
  var last = sw.elapsedMilliseconds;
  var stall = last; // the trigger itself ran on the UI thread
  var stallAt = 0;
  while (sw.elapsedMilliseconds < capMs) {
    await f.tester.pump(const Duration(milliseconds: 16));
    final now = sw.elapsedMilliseconds;
    if (now - last > stall) {
      stall = now - last;
      stallAt = last;
    }
    last = now;
    final top = PerfFlowCtx.topRoute();
    final changed = sameRoute || (top != null && !identical(top, before));
    if (!changed) continue;
    first ??= now;
    final anim = top is ModalRoute ? top.animation : null;
    final settled = sameRoute || anim == null || anim.status == AnimationStatus.completed;
    if (firstResult == null && early != null) {
      try {
        if (settled && early()) firstResult = now;
      } catch (_) {}
    }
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
  final r = <String, dynamic>{
    'first_frame_ms': first,
    if (early != null) 'first_result_ms': firstResult ?? readyMs,
    'ready_ms': readyMs,
    'timed_out': readyMs == null,
    'ui_stall_ms': stall,
    'ui_stall_at_ms': stallAt,
    'http': [
      for (final x in f.h.recorder.hits.skip(httpFrom).where((x) => !x.path.startsWith('/rt/')).take(30))
        {'m': x.method, 'p': x.path, 's': x.status, 'ms': x.ms},
    ],
  };
  p.opens[label] = r;
  return r;
}

Future<Map<String, dynamic>> _push(
  PerfFlowCtx p,
  String label,
  Widget screen,
  bool Function() ready, {
  bool Function()? early,
}) {
  final nav = appNavigatorKey.currentState;
  if (nav == null) throw TestFailure('no navigator');
  return _timed(
    p,
    label,
    () {
      unawaited(nav.push(MaterialPageRoute<void>(builder: (_) => screen)));
    },
    ready,
    early: early,
  );
}

Future<void> _guard(PerfFlowCtx p, String label, Future<void> Function() body) async {
  await _quiet(p.f);
  try {
    await body();
  } catch (e) {
    p.notes.add('$label: ${'$e'.split('\n').first}');
    p.opens[label] ??= {'ready_ms': null, 'timed_out': true, 'error': '$e'.split('\n').first};
  }
}

Iterable<NearbyPlaceCard> _cards() => find.byType(NearbyPlaceCard).evaluate().map((e) => e.widget as NearbyPlaceCard);

/// Place cards of [cat] on screen, nothing loading.
bool Function() _listOf(NearbyCat cat) => () {
  final es = find.byType(NearbyScreen).evaluate();
  if (es.isEmpty || _loadingUnder(es.first)) return false;
  final c = _cards();
  return c.isNotEmpty && c.every((w) => w.place.cat == cat);
};

/// ... and confirmed by the server (no "saved list" note any more).
bool Function() _confirmed(NearbyCat cat) =>
    () => _listOf(cat)() && find.byKey(const ValueKey('nearby_offline_note')).evaluate().isEmpty;

bool _cityOption() {
  final es = find.byType(CityServiceScreen).evaluate();
  return es.isNotEmpty && find.byKey(const ValueKey('city_option')).evaluate().isNotEmpty;
}

bool _metroFare() =>
    find.byType(CityMetroScreen).evaluate().isNotEmpty &&
    find
        .byWidgetPredicate((w) => w.key is ValueKey && '${(w.key as ValueKey).value}'.startsWith('city_metro_pair_tk_'))
        .evaluate()
        .isNotEmpty;

/// Blood hub: the donor list + header numbers are on screen, nothing loading.
bool _bloodList() {
  final es = find.byType(BloodHubScreen).evaluate();
  if (es.isEmpty || _loadingUnder(es.first)) return false;
  return find.byKey(const ValueKey('bp-counts')).evaluate().isNotEmpty &&
      find
          .byWidgetPredicate((w) => w.key is ValueKey && RegExp(r'^bp-donor-\d+$').hasMatch('${(w.key as ValueKey).value}'))
          .evaluate()
          .isNotEmpty;
}

// TEMP diagnostic (city-blood-gaps, sz46 6-min hang): prints the frame
// state every 5 s from a timer that runs even while a pump waits.
String _szStage = '';
Timer? _szDiag;
void _szDiagStart() {
  final sw = Stopwatch()..start();
  _szDiag?.cancel();
  _szDiag = Timer.periodic(const Duration(seconds: 5), (_) {
    final b = SchedulerBinding.instance;
    final top = PerfFlowCtx.topRoute();
    // ignore: avoid_print
    print('SZ46DIAG t=${sw.elapsed.inSeconds}s stage=$_szStage framesEnabled=${b.framesEnabled} '
        'life=${b.lifecycleState} phase=${b.schedulerPhase} scheduled=${b.hasScheduledFrame} '
        'transient=${b.transientCallbackCount} top=${top?.settings.name ?? top.runtimeType} '
        'anim=${top is ModalRoute ? top.animation?.status : null}');
  });
}

void _szMark(String s) {
  _szStage = s;
  // ignore: avoid_print
  print('SZ46DIAG stage=$s');
}

void registerSpeedproofSzFlows() {
  // ------------------------------------------------- row 53: Nearby
  perfFlow(
    'sz53_nearby',
    '৫৩. কাছের জরুরি তালিকা',
    'Nearby: open cold (no saved area) / warm (saved + server check), pull-to-refresh, '
        'switch category, search',
    (p) async {
      final f = p.f;
      final cache = AreaCache(FileAreaStore());
      // cold = this phone has no saved area yet
      await f.net(() async {
        for (final k in await cache.keys()) {
          await cache.store.delete('area_$k');
        }
        await cache.store.delete('index');
      });
      Widget screen() => NearbyScreen(
        placeType: 'hospital',
        debugLocation: _farmgate,
        debugPhoneCountry: const PhoneCountry(network: 'bd', sim: 'bd'),
        cache: cache,
      );
      await f.backToHome();
      for (final k in const ['cold', 'warm']) {
        await _guard(p, 'nearby_list_$k', () async {
          await _push(
            p,
            'nearby_list_$k',
            screen(),
            _confirmed(NearbyCat.hospital),
            early: _listOf(NearbyCat.hospital),
          );
        });
        if (k == 'cold') {
          await _pop(f);
          await f.pumpFor(const Duration(milliseconds: 600));
        }
      }
      await f.pumpFor(const Duration(seconds: 1));
      // pull down -> the server really asked again -> "updated" message
      await _guard(p, 'nearby_refresh', () async {
        await _timed(
          p,
          'nearby_refresh',
          () {
            unawaited(f.tester.state<RefreshIndicatorState>(find.byType(RefreshIndicator)).show());
          },
          () => find.byKey(const ValueKey('nearby_refreshed')).evaluate().isNotEmpty,
          sameRoute: true,
        );
      });
      await f.pumpFor(const Duration(seconds: 1));
      // another category: the nearest pharmacies (sorted on the phone)
      await _guard(p, 'nearby_category', () async {
        final bar = f.tester.widget<NearbyCategoryBar>(find.byType(NearbyCategoryBar));
        await _timed(
          p,
          'nearby_category',
          () => bar.onSelect(NearbyCat.pharmacy),
          _listOf(NearbyCat.pharmacy),
          sameRoute: true,
        );
      });
      await f.pumpFor(const Duration(milliseconds: 600));
      // search in the list (typed, the way the keyboard does)
      await _guard(p, 'nearby_search', () async {
        final field = find.descendant(of: find.byType(NearbyScreen), matching: find.byType(TextField));
        const q = 'pharmacy 00';
        await _timed(
          p,
          'nearby_search',
          () async {
            final tf = f.tester.widget<TextField>(field.first);
            tf.controller?.text = q;
            tf.onChanged?.call(q);
          },
          () {
            final c = _cards();
            return c.isNotEmpty && c.every((w) => w.place.nameEn.toLowerCase().contains(q));
          },
          sameRoute: true,
        );
      });
      await _pop(f);
      await p.memory('after');
    },
  );

  // ------------------------------------------------- row 61: City Service
  perfFlow(
    'sz61_city',
    '৬১. সিটি সার্ভিস',
    'City Service: route + fare cold/warm (Farmgate -> Motijheel), swap -> new route, '
        'metro fare cold/warm + another station pair',
    (p) async {
      final f = p.f;
      Widget screen() => const CityServiceScreen(
        debugHere: (lat: 23.7577, lon: 90.3897),
        debugTo: (name: 'Motijheel', address: '', lat: 23.7330, lng: 90.4177),
        debugSimple: false,
      );
      await f.backToHome();
      for (final k in const ['cold', 'warm']) {
        await _guard(p, 'city_plan_$k', () async {
          await _push(p, 'city_plan_$k', screen(), _cityOption);
        });
        if (k == 'cold') {
          await _pop(f);
          await f.pumpFor(const Duration(milliseconds: 600));
        }
      }
      await f.pumpFor(const Duration(seconds: 1));
      // swap From / To -> the server plans the way back -> route + fare
      await _guard(p, 'city_swap_replan', () async {
        final swap = f.tester.widget<IconButton>(find.byKey(const ValueKey('city_swap')));
        await _timed(p, 'city_swap_replan', () => swap.onPressed?.call(), _cityOption, sameRoute: true);
      });
      await _pop(f);
      await f.pumpFor(const Duration(milliseconds: 600));
      // metro guide: the station-to-station fare card
      for (final k in const ['cold', 'warm']) {
        await _guard(p, 'metro_fare_$k', () async {
          await _push(p, 'metro_fare_$k', const CityMetroScreen(), _metroFare);
        });
        if (k == 'cold') {
          await _pop(f);
          await f.pumpFor(const Duration(milliseconds: 600));
        }
      }
      await _guard(p, 'metro_fare_pair', () async {
        final to = find.byKey(const ValueKey('city_metro_pair_to'));
        final dd = f.tester.widget<DropdownButtonFormField<String>>(to);
        final menu = f.tester.widget<DropdownButton<String>>(
          find.descendant(of: to, matching: find.byType(DropdownButton<String>)),
        );
        final ids = [
          for (final it in menu.items ?? const <DropdownMenuItem<String>>[])
            if (it.value != null) it.value!,
        ];
        final from = f.tester
            .widget<DropdownButtonFormField<String>>(find.byKey(const ValueKey('city_metro_pair_from')))
            .initialValue;
        final pick = ids.firstWhere((x) => x != from && x != dd.initialValue, orElse: () => '');
        if (pick.isEmpty) throw StateError('no other station to pick');
        await _timed(p, 'metro_fare_pair', () => dd.onChanged?.call(pick), () {
          final cur = f.tester.widget<DropdownButtonFormField<String>>(to);
          return cur.initialValue == pick &&
              (_metroFare() || find.byKey(const ValueKey('city_metro_pair_none')).evaluate().isNotEmpty);
        }, sameRoute: true);
      });
      await _pop(f);
      await p.memory('after');
    },
  );
  // ------------------------------------------------- row 46: Blood donor
  perfFlow(
    'sz46_blood',
    '৪৬. রক্তদাতা',
    'Blood donor: hub + donor list cold/warm (3,220 made-up donors), another blood group, '
        'urgent request form',
    (p) async {
      final f = p.f;
      _szDiagStart();
      _szMark('backToHome');
      await f.backToHome();
      for (final k in const ['cold', 'warm']) {
        _szMark('hub_$k');
        await _guard(p, 'blood_hub_$k', () async {
          await _push(p, 'blood_hub_$k', const BloodHubScreen(), _bloodList);
        });
        if (k == 'cold') {
          await _pop(f);
          await f.pumpFor(const Duration(milliseconds: 600));
        }
      }
      _szMark('after_hubs');
      await f.pumpFor(const Duration(seconds: 1));
      _szMark('group_switch');
      // another group (O-): the server searches again -> new list + numbers
      await _guard(p, 'blood_group_switch', () async {
        final from = f.h.recorder.hits.length;
        final cell = f.tester.widget<DsSurface>(find.byKey(const ValueKey('bp-g-O-')));
        await _timed(
          p,
          'blood_group_switch',
          () {
            cell.onTap?.call(); // same rule: never await the screen's own callback
          },
          () =>
              f.h.recorder.hits.skip(from).any((x) => x.path.startsWith('/blood-panel/donors')) &&
              _bloodList(),
          sameRoute: true,
        );
      });
      _szMark('after_switch');
      await f.pumpFor(const Duration(milliseconds: 600));
      _szMark('request_form');
      // the urgent request form ("Need blood urgently")
      await _guard(p, 'blood_request_form', () async {
        _szMark('request_form_found_btn');
        final btn = f.tester.widget<ButtonStyleButton>(find.byKey(const ValueKey('bp-hero-request')));
        await _timed(
          p,
          'blood_request_form',
          // fire and forget: onPressed is the hub's async _newRequest, whose
          // Future ends only when the form is CLOSED. `() => onPressed()`
          // handed that Future to _timed, which awaited it -> the flow waited
          // for the form to close while waiting for the form to show (the
          // 6-min sz46 hang, found with frame-state diagnostics, run
          // 51879701083). A block body returns nothing to await.
          () {
            btn.onPressed?.call();
          },
          () =>
              find.byType(BloodRequestFormScreen).evaluate().isNotEmpty &&
              find.byKey(const ValueKey('bp-req-hospital')).evaluate().isNotEmpty,
        );
      });
      _szMark('pop1');
      await _pop(f);
      _szMark('pop2');
      await _pop(f);
      _szMark('memory');
      await p.memory('after');
      _szMark('done');
      _szDiag?.cancel();
    },
  );
}
