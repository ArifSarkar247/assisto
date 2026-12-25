// mock-02 gallery states for test/screenshots_test.dart (owner mockups
// 02_wake_test + 02_wake_history): the self-test mid-run (try 7 of 10, 5
// heard, 1 missed — the mockup's state), its result, the "turn it on first"
// state, the wake history with today's four wake-ups (one heard nothing)
// and the empty history. Made-up data only.
import 'package:flutter/material.dart';

import 'package:assisto/screens/wake_history_screen.dart';
import 'package:assisto/screens/wake_test_screen.dart';
import 'package:assisto/voice/va_wake_logic.dart';
import 'package:assisto/voice/wake_history.dart';

const _h = WakeTry.heard, _m = WakeTry.missed, _c = WakeTry.current, _p = WakeTry.pending;

/// The mockup's day: 23 Dec 2026, looked at 22:00.
final mock02Now = DateTime(2026, 12, 23, 22, 0);

List<WakeEvent> mock02Events(String l) {
  final bn = l == 'bn';
  DateTime at(int h, int m) => DateTime(2026, 12, 23, h, m);
  return [
    WakeEvent(1, at(21, 12),
        said: bn ? 'কাল সকাল ৮টায় ওষুধের রিমাইন্ডার' : 'medicine reminder 8 am tomorrow'),
    WakeEvent(2, at(16, 5)),
    WakeEvent(3, at(13, 40), said: bn ? 'আম্মুকে কল করো' : 'call Ammu', done: 'call'),
    WakeEvent(4, at(8, 2), said: bn ? 'আজকের আবহাওয়া' : "today's weather"),
  ];
}

/// ~4 h 50 min of listening today -> "≈2%" (estimate).
const mock02Status = WakeStatus(WakeRun.listening, wanted: true, listenMsToday: 17400000);

final Map<String, Widget Function(String)> mock02Shots = {
  'wake_test': (l) => const WakeTestScreen(debugSlots: [_h, _h, _m, _h, _h, _h, _c, _p, _p, _p]),
  'wake_test_done': (l) => const WakeTestScreen(debugDone: true),
  'wake_test_off': (l) => const WakeTestScreen(debugStatus: WakeStatus(WakeRun.off)),
  'wake_history': (l) =>
      WakeHistoryScreen(debugEvents: mock02Events(l), debugStatus: mock02Status, debugNow: mock02Now),
  'wake_history_empty': (l) =>
      WakeHistoryScreen(debugEvents: const [], debugStatus: mock02Status, debugNow: mock02Now),
};
