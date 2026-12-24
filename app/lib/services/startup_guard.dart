import 'dart:async';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Launch-safety breadcrumb + crash log (hotfix after the build-99 ANR).
///
/// How it works:
///  * [markLaunchStart] (first thing in main) reads whether the PREVIOUS launch
///    ever reached the home screen. If it did NOT, this launch enters SAFE MODE.
///  * [isSafeMode] tells the deferred init whether to skip native/optional init.
///  * [markReachedHome] (called once the home screen renders) clears the flag,
///    so a healthy launch resets everything.
///  * [recordError] appends an uncaught error to a local file; [takeError]
///    reads+clears it so the next GOOD launch can upload it to the backend.
///
/// Everything is wrapped in try/catch and never throws — the guard can never be
/// the thing that breaks startup.
class StartupGuard {
  StartupGuard._();

  static const _kInProgress = 'startup_in_progress_v1';
  static const _kBadCount = 'startup_bad_count_v1';
  static const _errFile = 'startup_error.log';

  static bool _prevBad = false;
  static Future<void>? _started;

  /// Call synchronously at the very top of main(). Kicks off the (async) read of
  /// the previous launch's state and marks THIS launch in-progress.
  static void markLaunchStart() {
    _started = _begin();
  }

  static Future<void> _begin() async {
    try {
      final p = await SharedPreferences.getInstance();
      // If the previous launch set in-progress and never cleared it, it crashed
      // or ANR'd before reaching home -> this launch is SAFE MODE.
      _prevBad = p.getBool(_kInProgress) ?? false;
      if (_prevBad) {
        await p.setInt(_kBadCount, (p.getInt(_kBadCount) ?? 0) + 1);
      }
      await p.setBool(_kInProgress, true);
    } catch (_) {
      _prevBad = false; // never let the guard itself cause trouble
    }
  }

  /// True iff the previous launch didn't reach home — skip native/optional init.
  static Future<bool> isSafeMode() async {
    try {
      await _started;
    } catch (_) {}
    return _prevBad;
  }

  /// Consecutive bad launches (0 when healthy). Shown as context if needed.
  static Future<int> badCount() async {
    try {
      final p = await SharedPreferences.getInstance();
      return p.getInt(_kBadCount) ?? 0;
    } catch (_) {
      return 0;
    }
  }

  /// Call once the home screen has actually rendered — clears the bad-launch
  /// flag so the next launch is normal.
  static Future<void> markReachedHome() async {
    try {
      await _started;
      final p = await SharedPreferences.getInstance();
      await p.setBool(_kInProgress, false);
      await p.setInt(_kBadCount, 0);
    } catch (_) {}
  }

  /// Where the error log lives (swappable in tests: no platform plugin there).
  @visibleForTesting
  static Future<Directory> Function() dirProvider = getApplicationDocumentsDirectory;

  /// rel-55: the log is capped. An error that repeats (a timer throwing every
  /// second) used to grow the file without limit — megabytes read on the next
  /// cold start and sent in one report. Past the cap the newest errors are
  /// dropped (the first ones explain the start).
  static const int maxLogBytes = 32 * 1024;
  static const int maxEntryChars = 4000;

  /// Append an uncaught error to the local log (for upload on the next good run).
  static Future<void> recordError(String message) async {
    try {
      final dir = await dirProvider();
      final f = File('${dir.path}/$_errFile');
      if (await f.exists() && await f.length() >= maxLogBytes) return;
      final stamp = DateTime.now().toIso8601String();
      final m = message.length > maxEntryChars ? message.substring(0, maxEntryChars) : message;
      await f.writeAsString('[$stamp] $m\n\n',
          mode: FileMode.append, flush: true);
    } catch (e) {
      if (kDebugMode) debugPrint('StartupGuard.recordError failed: $e');
    }
  }

  /// rel-55: send the previous launch's error log once the session is known.
  /// The app used to decide at the very first frame — before the saved
  /// sign-in was even read (AppState.init is still running then), so
  /// "signed in" was always false there and the log was read, DELETED and
  /// never sent. Now: wait (bounded) until [ready] says start-up finished;
  /// signed out -> the log stays on the phone for a later start; a failed
  /// send puts it back. Never throws.
  static Future<bool> uploadPrevious({
    required bool Function() ready,
    required bool Function() signedIn,
    required Future<void> Function(String log) send,
    Duration maxWait = const Duration(seconds: 20),
    Duration poll = const Duration(milliseconds: 250),
  }) async {
    try {
      final end = DateTime.now().add(maxWait);
      while (!ready() && DateTime.now().isBefore(end)) {
        await Future<void>.delayed(poll);
      }
      if (!ready() || !signedIn()) return false;
      final err = await takeError();
      if (err == null) return false;
      try {
        await send(err);
        return true;
      } catch (_) {
        await _putBack(err);
        return false;
      }
    } catch (_) {
      return false;
    }
  }

  static Future<void> _putBack(String log) async {
    try {
      final dir = await dirProvider();
      final f = File('${dir.path}/$_errFile');
      final now = await f.exists() ? await f.readAsString() : '';
      var all = log + now;
      if (all.length > maxLogBytes) all = all.substring(0, maxLogBytes);
      await f.writeAsString(all, flush: true);
    } catch (_) {}
  }

  /// Read + clear the stored error log (so the next good launch can upload it).
  static Future<String?> takeError() async {
    try {
      final dir = await dirProvider();
      final f = File('${dir.path}/$_errFile');
      if (!await f.exists()) return null;
      final s = await f.readAsString();
      if (s.trim().isEmpty) return null;
      await f.delete();
      return s;
    } catch (_) {
      return null;
    }
  }
}
