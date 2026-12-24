// speed359: open time of the main screens of board rows 3 (voice / video
// call setup), 19 ("Hey Assisto" wake-word settings), 29 (mock interview +
// role practice), 47 (the floating chat bubble's chat) and 59 (kids' watch +
// child emergency audio), COLD and WARM, on the 2 GB CI emulator profile
// (perf2gb.yml, flows "sx03".."sx59", run with only=sx).
// rel-17-18: + rows 17 (Personal Secretary), 18 (after-call note + money
// from notifications) and 34 (Unseen World travel discovery) — flows
// "sy17".."sy34", run with only=sy (registerSpeedproofSyFlows below).
//
// Every timed step records (in perf2gb.json -> flows[].opens[label]):
//   * first_frame_ms — the new screen's first frame (route on top);
//   * ready_ms       — first USEFUL content: the screen's own data is shown,
//                      no skeleton / spinner left, route animation finished;
//   * ui_stall_ms    — the longest the UI thread stood still meanwhile (the
//                      biggest wall-clock gap between two pumped frames);
//   * http           — every request the step made (client ms).
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:assisto/calls/api_call_signaling.dart';
import 'package:assisto/calls/call_controller.dart';
import 'package:assisto/calls/call_runtime.dart';
import 'package:assisto/crypto/key_wiring.dart';
import 'package:assisto/ds/ds_feedback.dart' show DsSkeleton;
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/messaging/bubble_main.dart';
import 'package:assisto/notiflisten/callmoney_screens.dart';
import 'package:assisto/notiflisten/money_notif_parser.dart';
import 'package:assisto/notiflisten/notif_listen_channel.dart' show NotifLaunch;
import 'package:assisto/notiflisten/notif_listen_service.dart';
import 'package:assisto/push/push_service.dart' show appNavigatorKey;
import 'package:assisto/screens/career/interview_role_screen.dart';
import 'package:assisto/screens/circle_call_screen.dart';
import 'package:assisto/screens/circle_chat_screen.dart';
import 'package:assisto/screens/kid_audio/kid_audio_screen.dart';
import 'package:assisto/screens/kids_watch/kids_watch_screen.dart';
import 'package:assisto/screens/mock_interview_screen.dart';
import 'package:assisto/screens/pa/ps_pickup_sheet.dart';
import 'package:assisto/screens/pa/ps_today_screen.dart';
import 'package:assisto/screens/unseen_world_screen.dart';
import 'package:assisto/screens/voice_assistant_settings_screen.dart';
import 'package:assisto/state.dart' show AppState;
import 'package:assisto/widgets/skeleton.dart' show Skeleton, SkeletonList;
import 'package:assisto/widgets/unseen_card.dart';

import '../../test/c2_calls_fakes.dart' show FakeCallMedia, FakeSounds;
import '../support/harness.dart';
import 'perf_probe.dart';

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

/// [T] is on screen and nothing under it is a skeleton / spinner any more.
bool Function() _loaded<T extends Widget>() => () {
      final es = find.byType(T).evaluate();
      return es.isNotEmpty && !_loadingUnder(es.first);
    };

Future<void> _pop(RFlow f) async {
  appNavigatorKey.currentState?.maybePop();
  await f.pumpFor(const Duration(milliseconds: 900));
}

/// Time [trigger] -> first frame of a new top route -> [ready]; the longest
/// UI-thread stall in between. [sameRoute]: a step inside the open screen.
Future<Map<String, dynamic>> _timed(PerfFlowCtx p, String label,
    FutureOr<void> Function() trigger, bool Function() ready,
    {bool sameRoute = false, int capMs = 15000}) async {
  final f = p.f;
  final before = PerfFlowCtx.topRoute();
  final httpFrom = f.h.recorder.hits.length;
  final sw = Stopwatch()..start();
  await trigger();
  int? first;
  int? readyMs;
  var calmSince = -1;
  var last = sw.elapsedMilliseconds;
  var stall = last; // the trigger itself ran on the UI thread
  while (sw.elapsedMilliseconds < capMs) {
    await f.tester.pump(const Duration(milliseconds: 16));
    final now = sw.elapsedMilliseconds;
    if (now - last > stall) stall = now - last;
    last = now;
    final top = PerfFlowCtx.topRoute();
    final changed = sameRoute || (top != null && !identical(top, before));
    if (!changed) continue;
    first ??= now;
    final anim = top is ModalRoute ? top.animation : null;
    final settled = sameRoute || anim == null || anim.status == AnimationStatus.completed;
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
    'ready_ms': readyMs,
    'timed_out': readyMs == null,
    'ui_stall_ms': stall,
    'http': [
      for (final x in f.h.recorder.hits.skip(httpFrom).where((x) => !x.path.startsWith('/rt/')).take(30))
        {'m': x.method, 'p': x.path, 's': x.status, 'ms': x.ms}
    ],
  };
  p.opens[label] = r;
  return r;
}

Future<Map<String, dynamic>> _push(PerfFlowCtx p, String label, Widget screen,
    bool Function() ready) {
  final nav = appNavigatorKey.currentState;
  if (nav == null) throw TestFailure('no navigator');
  return _timed(p, label, () {
    unawaited(nav.push(MaterialPageRoute<void>(builder: (_) => screen)));
  }, ready);
}

/// The screen pushed twice: `<label>_cold`, back, `<label>_warm`.
Future<void> _push2(PerfFlowCtx p, String label, Widget Function() screen,
    bool Function() ready) async {
  await p.f.backToHome();
  for (final k in const ['cold', 'warm']) {
    try {
      await _push(p, '${label}_$k', screen(), ready);
    } catch (e) {
      p.notes.add('${label}_$k: ${'$e'.split('\n').first}');
      p.opens['${label}_$k'] = {'ready_ms': null, 'timed_out': true, 'error': '$e'.split('\n').first};
    }
    await _pop(p.f);
    await p.f.pumpFor(const Duration(milliseconds: 600));
  }
}

List<Map<String, dynamic>> _rows(Map<String, dynamic> r) =>
    ((r['results'] ?? r['members'] ?? const []) as List)
        .whereType<Map>()
        .map((e) => e.cast<String, dynamic>())
        .toList();

Future<int?> _memberB(RFlow f) async {
  final api = await f.h.backend();
  return f.net(() async {
    final edge = _rows(await api.getJson('/circle/members'))
        .firstWhere((m) => '${m['name']}' == Seed.nameB, orElse: () => {});
    return (edge['id'] as num?)?.toInt();
  });
}

void registerSpeedproof3Flows() {
  // ------------------------------------------------- row 3: call set-up
  // The real CallController + the real signalling against the CI server
  // (GET /rtc/turn -> POST /circle/<id>/call -> ringing UI); only the
  // WebRTC media is a fake (no mic / camera on the emulator).
  perfFlow('sx03_calls', '৩. ভয়েস ও ভিডিও কল', 'Call set-up until the ringing screen', (p) async {
    final f = p.f;
    final mid = await _memberB(f);
    if (mid == null) {
      p.notes.add('no Circle edge to ${Seed.nameB}: call set-up not measured');
      return;
    }
    final member = {'id': mid, 'name': Seed.nameB};
    final apiB = await f.h.backend(userB: true);
    for (final k in const ['voice_cold', 'voice_warm', 'video_warm']) {
      await f.backToHome();
      // B's app is open (it polls for calls) -> A's call really RINGS
      await f.net(() async {
        try {
          await apiB.getJson('/circle/calls/incoming');
        } catch (_) {}
      });
      final video = k.startsWith('video');
      final app = f.app;
      final c = CallController(
        media: FakeCallMedia(),
        signaling: ApiCallSignaling(app.api, CallRuntime.instance.transportFor(app)),
        sounds: FakeSounds(),
        video: video,
        outgoing: true,
        memberId: mid,
      );
      final nav = appNavigatorKey.currentState!;
      try {
        await _timed(p, 'call_setup_$k', () {
          unawaited(nav.push(MaterialPageRoute<void>(
              builder: (_) => CircleCallScreen(
                  member: member, kind: video ? 'video' : 'voice', controller: c))));
          unawaited(c.start());
        }, () =>
            find.byType(CircleCallScreen).evaluate().isNotEmpty &&
            c.callId != null &&
            (c.phase == CallPhase.calling || c.phase == CallPhase.ringing || c.isEnded));
        p.opens['call_setup_$k']?['phase'] = c.phase.name;
        p.opens['call_setup_$k']?['log'] = c.log.take(12).toList();
      } catch (e) {
        p.notes.add('call_setup_$k: ${'$e'.split('\n').first}');
      }
      try {
        await c.hangup();
      } catch (_) {}
      await f.pumpFor(const Duration(milliseconds: 800));
      await _pop(f);
      await f.pumpFor(const Duration(milliseconds: 600));
    }
  }, timeout: const Duration(minutes: 8));

  // ------------------------------------------------- row 19: wake word
  perfFlow('sx19_wake', '১৯. "Hey Assisto"', 'Wake-word settings screen', (p) async {
    final f = p.f;
    await _push2(p, 'wake_settings', () => const VoiceAssistantSettingsScreen(), () =>
        find.byType(VoiceAssistantSettingsScreen).evaluate().isNotEmpty &&
        find.text(f.t.vaWakeChecking).evaluate().isEmpty);
  });

  // ------------------------------------------------- row 29: mock interview
  perfFlow('sx29_interview', '২৯. মক ইন্টারভিউ', 'Mock interview open + start + role practice',
      (p) async {
    final f = p.f;
    final api = await f.h.backend();
    await f.net(() async {
      final have = (await api.listItems('interview/sessions')).length;
      for (var i = have; i < 20; i++) {
        await api.createItem('interview/sessions', {
          'category': const ['general', 'bank', 'it', 'sales'][i % 4],
          'question_id': 'perf${i % 8}', 'answer': 'Perf answer ${i + 1}: আমি দলে কাজ করতে পারি।',
          'level': 'ok', 'words': 12 + i, 'coverage': 0.4, 'self_score': 1 + i % 5,
          'date': '2026-12-${(1 + i % 22).toString().padLeft(2, '0')}'});
      }
    });
    await _push2(p, 'mock_interview', () => const MockInterviewScreen(),
        _loaded<MockInterviewScreen>());
    // start: open -> pick the first category -> the first question card
    await f.backToHome();
    await _push(p, 'mi_open', const MockInterviewScreen(), _loaded<MockInterviewScreen>());
    final cat = find.ancestor(of: find.byType(CircleAvatar), matching: find.byType(ListTile));
    if (cat.evaluate().isEmpty) {
      p.notes.add('mi_start: no category on screen');
    } else {
      final tap = f.tester.widget<ListTile>(cat.first).onTap;
      await _timed(p, 'mi_start', () => tap?.call(), () =>
          find.byWidgetPredicate((w) => w.runtimeType.toString() == '_QuestionCard')
              .evaluate().isNotEmpty, sameRoute: true);
    }
    await _pop(f);
    await _push2(p, 'interview_roles', () => const InterviewRoleScreen(),
        _loaded<InterviewRoleScreen>());
  });

  // ------------------------------------------------- row 47: chat bubble
  // The bubble's own light engine path, in-process: a fresh AppState
  // (initLite: token -> GET /me) + BubbleChatHost -> ChatOpener (identity
  // + Circle list) -> the chat with its messages.
  perfFlow('sx47_bubble', '৪৭. ভাসমান চ্যাট বাবল', 'Bubble open -> chat shown', (p) async {
    final f = p.f;
    await f.net(() async {
      try {
        KeyWiring.instance.start(f.app);
      } catch (_) {}
    });
    await f.pumpFor(const Duration(seconds: 3));
    final mid = await _memberB(f);
    if (mid == null) {
      p.notes.add('no Circle edge to ${Seed.nameB}: bubble not measured');
      return;
    }
    for (final k in const ['cold', 'warm']) {
      await f.backToHome();
      final lite = AppState();
      final nav = appNavigatorKey.currentState!;
      try {
        await _timed(p, 'bubble_open_$k', () {
          unawaited(lite.initLite());
          unawaited(nav.push(MaterialPageRoute<void>(
              builder: (_) => ChangeNotifierProvider<AppState>.value(
                  value: lite,
                  child: BubbleChatHost(app: lite, takeChat: () async => 'member:$mid')))));
        }, _loaded<CircleChatScreen>());
      } catch (e) {
        p.notes.add('bubble_open_$k: ${'$e'.split('\n').first}');
      }
      await _pop(f);
      await f.pumpFor(const Duration(milliseconds: 600));
    }
  });

  // ------------------------------------------------- row 59: kids
  perfFlow('sx59_kids', '৫৯. বাচ্চাদের ঘড়ি', "Kids' watch + child emergency audio", (p) async {
    await _push2(p, 'kids_watch', () => const KidsWatchScreen(), _loaded<KidsWatchScreen>());
    await _push2(p, 'kid_audio', () => const KidAudioScreen(), _loaded<KidAudioScreen>());
  });
}


/// rel-17-18: a timed step that is not a screen change (a service call) —
/// recorded in the same shape as [_timed] (ready_ms = the wall time).
Future<void> _wall(PerfFlowCtx p, String label, Future<void> Function() body) async {
  final f = p.f;
  final httpFrom = f.h.recorder.hits.length;
  final sw = Stopwatch()..start();
  Object? err;
  try {
    await f.net(body);
  } catch (e) {
    err = e;
  }
  final ms = sw.elapsedMilliseconds;
  p.opens[label] = {
    'first_frame_ms': null,
    'ready_ms': err == null ? ms : null,
    'timed_out': err != null,
    'ui_stall_ms': null,
    if (err != null) 'error': '$err'.split('\n').first,
    'http': [
      for (final x in f.h.recorder.hits.skip(httpFrom).where((x) => !x.path.startsWith('/rt/')).take(30))
        {'m': x.method, 'p': x.path, 's': x.status, 'ms': x.ms}
    ],
  };
}

String _enHm(DateTime d) {
  final h12 = d.hour % 12 == 0 ? 12 : d.hour % 12;
  return '$h12:${d.minute.toString().padLeft(2, '0')} ${d.hour < 12 ? 'am' : 'pm'}';
}

/// The brief is on screen with its sections (a server section title, the
/// next-meeting card) or its honest empty card — never the spinner or the
/// "could not load" box. (The grounded foot line is below the fold on a
/// full day, so it is not built by the lazy list.)
bool Function() _briefReadyFor(AppLocalizations t) => () {
      final es = find.byType(PsTodayScreen).evaluate();
      if (es.isEmpty || _loadingUnder(es.first)) return false;
      if (find.text(t.psecLoadFailed).evaluate().isNotEmpty) return false;
      return find.byKey(const ValueKey('ps-today-empty')).evaluate().isNotEmpty ||
          find.text("Today's meetings").evaluate().isNotEmpty ||
          find.text('Follow-ups').evaluate().isNotEmpty ||
          find.text("Today's reminders").evaluate().isNotEmpty;
    };

/// Put [text] into a TextField the way the keyboard does (controller +
/// onChanged). The perf harness has no test text input (enterText is a
/// no-op there), so typing goes straight to the field.
Future<void> _type(RFlow f, Finder field, String text) async {
  final tf = f.tester.widget<TextField>(field.first);
  tf.controller?.text = text;
  tf.onChanged?.call(text);
  await f.tester.pump(const Duration(milliseconds: 100));
}

/// Tap [finder] the way a finger does: scrolled into view first.
Future<void> _tapSeen(RFlow f, Finder finder) async {
  await f.tester.ensureVisible(finder.first);
  await f.tester.pump(const Duration(milliseconds: 300));
  await f.tester.tap(finder.first, warnIfMissed: false);
}

void registerSpeedproofSyFlows() {
  // ------------------------------------------------- row 17: Personal Secretary
  // seed_perf: today's meetings (two clash) + 30 follow-ups + 500 reminders;
  // A is allow-listed on ps_secretary.
  perfFlow('sy17_secretary', '১৭. পার্সোনাল সেক্রেটারি',
      'Today brief cold/warm + pick a meeting up from a message -> on the brief', (p) async {
    final f = p.f;
    final briefReady = _briefReadyFor(f.t);
    await _push2(p, 'ps_today', () => const PsTodayScreen(), briefReady);
    await f.backToHome();
    try {
      await _push(p, 'ps_today_open', const PsTodayScreen(), briefReady);
      await _timed(p, 'ps_pickup_open', () => f.tester.tap(find.byKey(const ValueKey('ps-act-pickup'))),
          () => find.byType(PsPickupSheet).evaluate().isNotEmpty);
      final now = DateTime.now();
      var at = now.add(const Duration(hours: 2));
      at = DateTime(at.year, at.month, at.day, at.hour, (at.minute ~/ 10) * 10);
      final today = at.day == now.day;
      final title = 'Perf supplier meeting ${now.millisecondsSinceEpoch % 100000}';
      await _type(f, find.byKey(const ValueKey('ps-pickup-msg')),
          'Meeting with the supplier ${today ? 'today' : 'tomorrow'} at ${_enHm(at)}');
      final findBtn = find.byKey(const ValueKey('ps-pickup-find'));
      await f.tester.ensureVisible(findBtn);
      await f.pumpFor(const Duration(milliseconds: 300));
      await _timed(p, 'ps_pickup_find', () => f.tester.tap(findBtn, warnIfMissed: false),
          () => find.byKey(const ValueKey('ps-pickup-title')).evaluate().isNotEmpty, sameRoute: true);
      await _tapSeen(f, find.byKey(const ValueKey('ps-kind-meeting')));
      await _type(f, find.byKey(const ValueKey('ps-pickup-title')), title);
      await f.pumpFor(const Duration(milliseconds: 400));
      final add = find.byKey(const ValueKey('ps-pickup-add'));
      await f.tester.ensureVisible(add);
      await f.pumpFor(const Duration(milliseconds: 400));
      // Add -> saved on the server -> the sheet closes -> the brief reloads
      // and lists it (tomorrow's meeting: until the sheet is gone)
      await _timed(p, 'ps_pickup_add_to_brief', () => f.tester.tap(add), () =>
          find.byType(PsPickupSheet).evaluate().isEmpty &&
          briefReady() &&
          (!today || find.textContaining(title).evaluate().isNotEmpty));
      if (!today) p.notes.add('ps_pickup_add_to_brief: late in the day, the meeting is tomorrow');
    } catch (e) {
      p.notes.add('ps pick-up: ${'$e'.split('\n').first}');
    }
    await _pop(f);
    await p.memory('after');
  });

  // ------------------------------------------------- row 18: call note + money
  perfFlow('sy18_callmoney', '১৮. কলের পরে নোট ও টাকার হিসাব',
      'Settings + review cold/warm, after-call note -> drafts -> saved, money entry saved, parser speed',
      (p) async {
    final f = p.f;
    await _push2(p, 'callmoney_settings', () => const CallMoneySettingsScreen(),
        _loaded<CallMoneySettingsScreen>());
    await _push2(p, 'money_review', () => const MoneyNotifReviewScreen(), _loaded<MoneyNotifReviewScreen>());
    // after-call note: the sheet -> the words -> drafts -> Confirm saved
    await f.backToHome();
    try {
      final ctx = appNavigatorKey.currentContext!;
      await _timed(p, 'callnote_sheet_open', () {
        unawaited(showCallNoteSheet(ctx, const NotifLaunch(kind: 'callnote', mode: 'type', source: 'sim')));
      }, () => find.byType(CallNoteSheet).evaluate().isNotEmpty);
      await _type(f, find.byKey(const ValueKey('cmn_callnote_text')),
          'Call Rahim tomorrow at 5 pm about the shop rent');
      await f.pumpFor(const Duration(milliseconds: 300));
      final go = find.byKey(const ValueKey('cmn_callnote_go'));
      await f.tester.ensureVisible(go);
      await f.pumpFor(const Duration(milliseconds: 300));
      await _timed(p, 'callnote_understand', () => f.tester.tap(go, warnIfMissed: false),
          () => find.byKey(const ValueKey('cmn_draft_0')).evaluate().isNotEmpty, sameRoute: true);
      Finder? ok;
      for (var i = 0; i < 3; i++) {
        final b = find.byKey(ValueKey('cmn_draft_ok_$i'));
        if (b.evaluate().isNotEmpty && f.tester.widget<FilledButton>(b).onPressed != null) {
          ok = b;
          break;
        }
      }
      if (ok == null) {
        p.notes.add('callnote_confirm: no draft could be confirmed');
      } else {
        await f.tester.ensureVisible(ok);
        await f.pumpFor(const Duration(milliseconds: 300));
        final t = f.t;
        await _timed(p, 'callnote_confirm_saved', () => f.tester.tap(ok!, warnIfMissed: false),
            () => find.text(t.clnSaved).evaluate().isNotEmpty, sameRoute: true);
      }
    } catch (e) {
      p.notes.add('callnote: ${'$e'.split('\n').first}');
    }
    await _pop(f);
    // money from notifications: a parsed bKash payment -> the khata (the
    // wallet account + the entry on the server; 300 money entries seeded)
    final tag = DateTime.now().millisecondsSinceEpoch % 1000000;
    final text = 'You have received Tk 1,250.00 from 01712345678. Fee Tk 0.00. '
        'Balance Tk 3,250.50. TrxID PF${tag.toString().padLeft(6, '0')}QX at 24/12/2026 14:22';
    final parsed = MoneyNotifParser.parse(text, wallet: 'bkash', postedAt: DateTime.now());
    if (!parsed.ok) p.notes.add('money parse failed: ${parsed.reason}');
    await _wall(p, 'money_save_to_khata', () async {
      final ok = await NotifListenService.saveConfirmed(f.app, f.t, parsed, 'income', queueId: -1);
      if (!ok) throw StateError('not saved (offline / no account)');
    });
    // the phone-side parser: 200 notifications (no network)
    final sw = Stopwatch()..start();
    for (var i = 0; i < 200; i++) {
      MoneyNotifParser.parse(i.isEven ? text : 'আপনি ০১৭১২৩৪৫৬৭৮ থেকে ৳৫০০.০০ পেয়েছেন। TrxID 9JK7AB12CD',
          wallet: 'bkash');
    }
    p.opens['money_parse_200'] = {'first_frame_ms': null, 'ready_ms': sw.elapsedMilliseconds, 'timed_out': false};
    await p.memory('after');
  });

  // ------------------------------------------------- row 34: Unseen World
  perfFlow('sy34_unseen', '৩৪. অদেখা দুনিয়া', 'Unseen World cold/warm + search + wishlist', (p) async {
    final f = p.f;
    bool listed() {
      final es = find.byType(UnseenWorldScreen).evaluate();
      return es.isNotEmpty && !_loadingUnder(es.first) && find.byType(UnseenCard).evaluate().isNotEmpty;
    }

    await _push2(p, 'unseen_world', () => const UnseenWorldScreen(), listed);
    await f.backToHome();
    try {
      await _push(p, 'unseen_open', const UnseenWorldScreen(), listed);
      await f.pumpFor(const Duration(seconds: 1));
      final field = find.descendant(of: find.byType(UnseenWorldScreen), matching: find.byType(TextField));
      if (field.evaluate().isEmpty) throw StateError('no search field');
      bool onlySajek() {
        final cards = find.byType(UnseenCard).evaluate().toList();
        return cards.isNotEmpty && cards.every((e) => (e.widget as UnseenCard).dest.id == 'sajek');
      }

      // the field is focused first (a finger tap), then the typing is timed
      await f.tester.ensureVisible(field.first);
      await f.tester.tap(field.first, warnIfMissed: false);
      await f.pumpFor(const Duration(milliseconds: 400));
      await _timed(p, 'unseen_search', () => _type(f, field, 'Sajek'), onlySajek, sameRoute: true);
      final heart = find.byTooltip(f.t.unseenAddWishlist);
      if (heart.evaluate().isNotEmpty) {
        await f.tester.ensureVisible(heart.first);
        await f.pumpFor(const Duration(milliseconds: 300));
        await _timed(p, 'unseen_wishlist_save', () => f.tester.tap(heart.first, warnIfMissed: false),
            () => find.byTooltip(f.t.unseenRemoveWishlist).evaluate().isNotEmpty, sameRoute: true);
        final rm = find.byTooltip(f.t.unseenRemoveWishlist);
        if (rm.evaluate().isNotEmpty) await _tapSeen(f, rm); // leave it as it was
        await f.pumpFor(const Duration(milliseconds: 600));
      } else {
        p.notes.add('unseen_wishlist_save: no wishlist button on the card');
      }
    } catch (e) {
      p.notes.add('unseen: ${'$e'.split('\n').first}');
    }
    await _pop(f);
    await p.memory('after');
  });
}
