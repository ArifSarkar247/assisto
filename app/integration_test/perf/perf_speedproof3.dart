// speed359: open time of the main screens of board rows 3 (voice / video
// call setup), 19 ("Hey Assisto" wake-word settings), 29 (mock interview +
// role practice), 47 (the floating chat bubble's chat) and 59 (kids' watch +
// child emergency audio), COLD and WARM, on the 2 GB CI emulator profile
// (perf2gb.yml, flows "sx03".."sx59", run with only=sx).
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
import 'package:assisto/messaging/bubble_main.dart';
import 'package:assisto/push/push_service.dart' show appNavigatorKey;
import 'package:assisto/screens/career/interview_role_screen.dart';
import 'package:assisto/screens/circle_call_screen.dart';
import 'package:assisto/screens/circle_chat_screen.dart';
import 'package:assisto/screens/kid_audio/kid_audio_screen.dart';
import 'package:assisto/screens/kids_watch/kids_watch_screen.dart';
import 'package:assisto/screens/mock_interview_screen.dart';
import 'package:assisto/screens/voice_assistant_settings_screen.dart';
import 'package:assisto/state.dart' show AppState;
import 'package:assisto/widgets/skeleton.dart' show Skeleton, SkeletonList;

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
