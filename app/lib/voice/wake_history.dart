// mock-02 (board rows 19/20) — "Hey Assisto" wake history, the self-test
// and the local "I didn't say it" tuning. Everything stays ON THIS PHONE:
//  * the native wake service logs each real detection = its time only
//    (WakeLog.kt; never audio), pruned after 7 days;
//  * this file keeps, next to each detection, what the user then said to
//    Assisto Voice (or that nothing was heard) and their "I didn't say it" /
//    "Yes, me" answer — in the app's own preferences, also pruned after 7
//    days, wiped by "Clear history" and on sign-out;
//  * "I didn't say it" only nudges the detector threshold on this phone
//    ([WakeTuning]); nothing is uploaded and the model is not changed.
// Pure logic ([WakeEvent], [WakeDay], [WakeTuning], [WakeBattery],
// [WakeSelfTestRun]) has no Flutter dependency and is unit-tested
// (test/wake_history_test.dart).
import 'dart:convert';

import '../state.dart' show Settings;
import 'va_native.dart';
import 'voice_intents.dart' show VaAction;

/// The user's answer on a wake-up that heard nothing.
enum WakeVerdict { none, notMe, me }

/// One wake-up on this phone.
class WakeEvent {
  final int id; // epoch ms of the detection (native id)
  final DateTime at;

  /// What the user said to Assisto Voice after it (empty = nothing heard).
  final String said;

  /// What Assisto then did: '' | 'call' | 'alarm' | 'timer'.
  final String done;
  final WakeVerdict verdict;

  const WakeEvent(this.id, this.at,
      {this.said = '', this.done = '', this.verdict = WakeVerdict.none});

  bool get heardSomething => said.isNotEmpty;

  /// A wake-up nobody followed up — maybe a false wake (TV, talk).
  bool get maybeWrong => !heardSomething && verdict != WakeVerdict.me;

  /// The "I didn't say it" / "Yes, me" buttons still wait for an answer.
  bool get asks => !heardSomething && verdict == WakeVerdict.none;
}

/// What the history page shows for one day.
class WakeDay {
  final DateTime day; // local midnight
  final List<WakeEvent> events; // newest first
  const WakeDay(this.day, this.events);

  /// Newest day first, newest wake-up first inside a day.
  static List<WakeDay> group(List<WakeEvent> all) {
    final sorted = [...all]..sort((a, b) => b.at.compareTo(a.at));
    final out = <WakeDay>[];
    for (final e in sorted) {
      final d = DateTime(e.at.year, e.at.month, e.at.day);
      if (out.isEmpty || out.last.day != d) {
        out.add(WakeDay(d, [e]));
      } else {
        out.last.events.add(e);
      }
    }
    return out;
  }
}

/// Header numbers: wake-ups today, maybe-wrong today.
class WakeTodayStats {
  final int woke;
  final int maybeWrong;
  const WakeTodayStats(this.woke, this.maybeWrong);

  factory WakeTodayStats.of(List<WakeEvent> all, DateTime now) {
    final today = DateTime(now.year, now.month, now.day);
    final list = all
        .where((e) => !e.at.isBefore(today) && e.at.isBefore(today.add(const Duration(days: 1))))
        .toList();
    return WakeTodayStats(list.length, list.where((e) => e.maybeWrong).length);
  }
}

/// "I didn't say it" -> the detector needs a slightly higher score on this
/// phone; "Yes, me" gives back half a step. Capped (the native side caps
/// again: WakeLog.MAX_BIAS) so a few taps can never make it deaf.
class WakeTuning {
  WakeTuning._();
  static const step = 0.006;
  static const max = 0.03;

  static double next(double bias, WakeVerdict v) {
    final b = switch (v) {
      WakeVerdict.notMe => bias + step,
      WakeVerdict.me => bias - step / 2,
      WakeVerdict.none => bias,
    };
    return b.clamp(0.0, max).toDouble();
  }
}

/// Honest battery ESTIMATE (labelled "est." in the UI): the phone does not
/// let an app read its own battery share, so this is listening time today x
/// a typical cost per hour of on-device listening (+ a small cost per
/// wake-up: beep, vibration, screen). Never shown as a measurement.
class WakeBattery {
  WakeBattery._();
  static const pctPerHour = 0.4;
  static const pctPerWake = 0.02;

  static double estimate(int listenMs, int wakes) =>
      listenMs / 3600000.0 * pctPerHour + wakes * pctPerWake;

  /// '0%' (did not listen), '<1%', or '≈N%' (Latin digits; the UI localizes).
  static String label(int listenMs, int wakes) {
    if (listenMs <= 0 && wakes == 0) return '0%';
    final p = estimate(listenMs, wakes);
    if (p < 0.5) return '<1%';
    return '≈${p.round()}%';
  }
}

/// "Test the wake word": 10 tries, each heard / missed.
enum WakeTry { pending, current, heard, missed }

class WakeSelfTestRun {
  static const total = 10;
  final List<WakeTry> slots =
      List<WakeTry>.generate(total, (i) => i == 0 ? WakeTry.current : WakeTry.pending);
  int index = 0;

  bool get done => index >= total;
  int get heard => slots.where((s) => s == WakeTry.heard).length;
  int get missed => slots.where((s) => s == WakeTry.missed).length;

  /// 1-based number of the try now running (total when done).
  int get tryNo => done ? total : index + 1;

  void _resolve(WakeTry r) {
    if (done) return;
    slots[index] = r;
    index++;
    if (!done) slots[index] = WakeTry.current;
  }

  void heardNow() => _resolve(WakeTry.heard);
  void missedNow() => _resolve(WakeTry.missed);

  /// Advice after the run: 'good' (9+), 'ok' (6-8), 'bad'.
  String get grade => heard >= 9 ? 'good' : heard >= 6 ? 'ok' : 'bad';
}

/// The last self-test result (shown on the settings card).
class WakeSelfTestResult {
  final int heard;
  final int total;
  final int meters;
  final DateTime at;
  const WakeSelfTestResult(this.heard, this.total, this.meters, this.at);

  Map<String, Object> toJson() =>
      {'heard': heard, 'total': total, 'm': meters, 'at': at.millisecondsSinceEpoch};

  static WakeSelfTestResult? fromJson(Object? j) {
    if (j is! Map) return null;
    final h = j['heard'], tt = j['total'], m = j['m'], at = j['at'];
    if (h is! int || tt is! int || m is! int || at is! int) return null;
    return WakeSelfTestResult(h, tt, m, DateTime.fromMillisecondsSinceEpoch(at));
  }
}

/// The phone-side store: native detections + this app's notes on them.
class WakeHistory {
  WakeHistory._();

  static const notesKey = 'va_wake_notes_v1';
  static const selfTestKey = 'va_wake_selftest_v1';
  static const keep = Duration(days: 7);

  /// A detection newer than this, not yet followed up, belongs to the
  /// Assisto Voice screen that opens now (the notification tap may be late).
  static const claimWindow = Duration(seconds: 60);

  static Future<Map<String, Map<String, Object?>>> _notes() async {
    try {
      final s = await Settings.getString(notesKey);
      if (s == null || s.isEmpty) return {};
      final m = jsonDecode(s);
      if (m is! Map) return {};
      return {
        for (final e in m.entries)
          if (e.value is Map) '${e.key}': (e.value as Map).cast<String, Object?>()
      };
    } catch (_) {
      return {};
    }
  }

  static Future<void> _save(Map<String, Map<String, Object?>> n, DateTime now) async {
    final cutoff = now.subtract(keep).millisecondsSinceEpoch;
    n.removeWhere((k, _) => (int.tryParse(k) ?? 0) < cutoff);
    await Settings.setString(notesKey, jsonEncode(n));
  }

  /// Pure merge (tested): native rows + notes -> events, 7-day window.
  static List<WakeEvent> merge(List<Map<Object?, Object?>> native,
      Map<String, Map<String, Object?>> notes, DateTime now) {
    final cutoff = now.subtract(keep);
    final out = <WakeEvent>[];
    for (final r in native) {
      final id = r['id'], t = r['t'];
      if (id is! int || t is! int) continue;
      final at = DateTime.fromMillisecondsSinceEpoch(t);
      if (at.isBefore(cutoff)) continue;
      final n = notes['$id'] ?? const {};
      out.add(WakeEvent(id, at,
          said: '${n['s'] ?? ''}',
          done: '${n['d'] ?? ''}',
          verdict: switch (n['v']) {
            'not_me' => WakeVerdict.notMe,
            'me' => WakeVerdict.me,
            _ => WakeVerdict.none,
          }));
    }
    out.sort((a, b) => b.at.compareTo(a.at));
    return out;
  }

  static Future<List<WakeEvent>> load({DateTime? now}) async {
    final n = now ?? DateTime.now();
    final native = await VaNative.wakeLog();
    return merge(native, await _notes(), n);
  }

  /// The newest detection within [claimWindow] that has no note yet.
  static Future<int?> claimRecent({DateTime? now}) async {
    try {
      final n = now ?? DateTime.now();
      final notes = await _notes();
      for (final e in await load(now: n)) {
        if (n.difference(e.at) > claimWindow) break;
        if (!notes.containsKey('${e.id}')) return e.id;
      }
    } catch (_) {}
    return null;
  }

  static Future<void> _note(int id, Map<String, Object?> patch, {bool onlyIfNew = false}) async {
    try {
      final now = DateTime.now();
      final notes = await _notes();
      final cur = notes['$id'];
      if (onlyIfNew && cur != null) return;
      notes['$id'] = {...?cur, ...patch};
      await _save(notes, now);
    } catch (_) {}
  }

  /// Assisto Voice heard a command after this wake-up.
  static Future<void> saidAfter(int id, String said, {String done = ''}) {
    final s = said.trim();
    final short = s.length > 120 ? '${s.substring(0, 119)}…' : s;
    return _note(id, {'s': short, 'd': done});
  }

  /// Assisto Voice closed and nothing was said after this wake-up.
  static Future<void> nothingAfter(int id) => _note(id, {'s': ''}, onlyIfNew: true);

  /// "I didn't say it" / "Yes, me": saved, and the local threshold nudged.
  static Future<double> answer(int id, WakeVerdict v, {double? currentBias}) async {
    await _note(id, {'v': v == WakeVerdict.notMe ? 'not_me' : 'me'});
    final cur = currentBias ?? (await VaNative.wakeStatus())?['bias'];
    final before = cur is num ? cur.toDouble() : 0.0;
    final want = WakeTuning.next(before, v);
    final got = await VaNative.wakeSetBias(want);
    return got ?? want;
  }

  /// "Clear history": the native log + every note. Tuning stays (a setting).
  static Future<void> clear() async {
    await VaNative.wakeLogClear();
    try {
      await Settings.removePrefixed(const [notesKey]);
    } catch (_) {}
  }

  /// Sign-out: nothing of this account's wake history stays behind.
  static Future<void> signOut() async {
    try {
      await clear();
      await Settings.removePrefixed(const [selfTestKey]);
      await VaNative.wakeSetBias(0);
    } catch (_) {}
  }

  static Future<WakeSelfTestResult?> lastSelfTest() async {
    try {
      final s = await Settings.getString(selfTestKey);
      if (s == null || s.isEmpty) return null;
      return WakeSelfTestResult.fromJson(jsonDecode(s));
    } catch (_) {
      return null;
    }
  }

  static Future<void> saveSelfTest(WakeSelfTestResult r) =>
      Settings.setString(selfTestKey, jsonEncode(r.toJson()));

  /// What Assisto did, for the "(you called)" tail of a history row.
  static String doneFor(VaAction a, bool ok) {
    if (!ok) return '';
    return switch (a) {
      VaAction.call => 'call',
      VaAction.alarm => 'alarm',
      VaAction.timer => 'timer',
      _ => '',
    };
  }
}

/// The wake-up the open Assisto Voice screen belongs to (set by VaLaunch).
class WakeSession {
  WakeSession._();
  static int? _id;

  static Future<void> begin(int? id) async {
    await end();
    _id = id;
  }

  /// The first command after the wake-up is what the history shows.
  static Future<void> said(String said, VaAction action, bool ok) async {
    final id = _id;
    if (id == null) return;
    _id = null;
    await WakeHistory.saidAfter(id, said, done: WakeHistory.doneFor(action, ok));
  }

  /// The voice screen closed: no command -> "woke but heard nothing".
  static Future<void> end() async {
    final id = _id;
    if (id == null) return;
    _id = null;
    await WakeHistory.nothingAfter(id);
  }
}
