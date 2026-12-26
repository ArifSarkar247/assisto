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

/// What the blood hub shows at the end of a step (written to the flow notes:
/// perf2gb has no screenshot of a step that did not fail).
String _bloodWhy() {
  final es = find.byType(BloodHubScreen).evaluate();
  String? spinner;
  if (es.isNotEmpty) {
    void visit(Element c) {
      if (spinner != null) return;
      final w = c.widget;
      if (w is SkeletonList || w is Skeleton || w is DsSkeleton ||
          (w is CircularProgressIndicator && w.value == null) ||
          (w is LinearProgressIndicator && w.value == null)) {
        spinner = '${w.runtimeType}${w.key == null ? '' : ' ${w.key}'}';
        return;
      }
      c.visitChildElements(visit);
    }

    es.first.visitChildElements(visit);
  }
  final donors = find
      .byWidgetPredicate((w) => w.key is ValueKey && RegExp(r'^bp-donor-\d+$').hasMatch('${(w.key as ValueKey).value}'))
      .evaluate()
      .length;
  final donorsAll = find
      .byWidgetPredicate((w) => w.key is ValueKey && RegExp(r'^bp-donor-\d+$').hasMatch('${(w.key as ValueKey).value}'),
          skipOffstage: false)
      .evaluate()
      .length;
  final top = PerfFlowCtx.topRoute();
  return 'hub=${es.length} loading=${spinner ?? '-'} counts=${find.byKey(const ValueKey('bp-counts')).evaluate().length} '
      'donors=$donors (incl. offstage $donorsAll) top=${top.runtimeType}';
}

/// Blood hub ready = the donor search for THIS step came back (HTTP 200),
/// nothing under the hub is loading any more, and the top of the hub (the
/// urgent-request hero) is drawn. The donor cards themselves sit below the
/// hero + filters, i.e. below the fold of a small 2 GB phone, and a lazy
/// list does not build them until the user scrolls: with "a donor card
/// exists" (the old `_bloodList`) as the bar every hub step "timed out" with
/// the data already loaded (runs 51885765939, 51894216471). Each step's note
/// records what was built (`_bloodWhy`).
bool Function() _bloodLoaded(RFlow f, int from) => () {
      final es = find.byType(BloodHubScreen).evaluate();
      if (es.isEmpty || _loadingUnder(es.first)) return false;
      final got = f.h.recorder.hits
          .skip(from)
          .any((x) => x.path.startsWith('/blood-panel/donors') && x.status == 200);
      return got && find.byKey(const ValueKey('bp-hero-request')).evaluate().isNotEmpty;
    };


/// The app's one-time start-up prompt — the "Add an email to protect your
/// account" sheet (EmailNudge: once per app run, after GET /account/security
/// a few seconds after the app opens) — must never land inside a timed step.
/// Run 51885765939: it slid over the blood hub ~20 s into sz46 and was still
/// up when sz53 started ("timed out waiting for home screen"). Wait (max 30 s, once per run: the
/// HTTP recorder spans the whole run) until the app has asked, let the sheet
/// show, then tap "Later" like a user. No sheet = nothing to do.
Future<void> _startupPromptDone(RFlow f) async {
  for (var i = 0; i < 60; i++) {
    if (f.h.recorder.hits.any((x) => x.path.startsWith('/account/security'))) break;
    await f.pumpFor(const Duration(milliseconds: 500));
  }
  await f.pumpFor(const Duration(milliseconds: 1500));
  await f.dismissNudges();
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
      await _startupPromptDone(f);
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
      await _startupPromptDone(f);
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
      await _startupPromptDone(f);
      await f.backToHome();
      for (final k in const ['cold', 'warm']) {
        await _guard(p, 'blood_hub_$k', () async {
          final from = f.h.recorder.hits.length;
          final r = await _push(p, 'blood_hub_$k', const BloodHubScreen(), _bloodLoaded(f, from));
          p.notes.add('blood_hub_$k ${r['timed_out'] == true ? 'NOT ready' : 'ready'}: ${_bloodWhy()}');
        });
        if (k == 'cold') {
          await _pop(f);
          await f.pumpFor(const Duration(milliseconds: 600));
        }
      }
      await f.pumpFor(const Duration(seconds: 1));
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
          _bloodLoaded(f, from),
          sameRoute: true,
        );
      });
      await f.pumpFor(const Duration(milliseconds: 600));
      // the urgent request form ("Need blood urgently")
      await _guard(p, 'blood_request_form', () async {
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
      await _pop(f);
      await _pop(f);
      await p.memory('after');
    },
  );
}
