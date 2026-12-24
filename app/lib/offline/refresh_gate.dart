import 'dart:async';

import 'package:clock/clock.dart';

/// rel-05 (quality board row 5): one refresh of a home section at a time.
///
/// The home refreshes its badges / Discover cards from many triggers that
/// often fire together (app resume + "back online" + a badges push + the
/// return from a screen). Before, each trigger sent its own request (a
/// small retry storm on every resume) and whichever answer landed LAST was
/// painted — a slow, older answer could paint over a newer one. Through the
/// gate:
///   * a trigger while a refresh started less than [joinWindow] ago joins it
///     (no second request);
///   * [changed] = "the server's data changed after that refresh was sent"
///     (a badges push, a chat just read): it cannot use the answer already on
///     the way, so ONE follow-up round runs after it (any number of such
///     triggers -> one follow-up);
///   * a joined refresh that failed (e.g. sent into a dead network just
///     before it came back) runs once more, so the joiner is not left with
///     nothing;
///   * a refresh older than [joinWindow] (a hung request on a black-holed
///     network) is not waited on: a new round starts, and the old one's
///     answer is dropped when it lands — [run] gets `isLatest` and must not
///     paint when it returns false.
///
/// [run] returns true when it got a usable answer.
class RefreshGate {
  RefreshGate(this._run, {this.joinWindow = const Duration(seconds: 8)});

  final Future<bool> Function(bool Function() isLatest) _run;
  final Duration joinWindow;

  /// At most this many back-to-back rounds per burst (never a loop).
  static const maxRounds = 3;

  int _gen = 0;
  DateTime? _startedAt;
  Future<void>? _inFlight;
  bool _again = false;
  bool _joined = false;
  bool _closed = false;

  bool get busy => _inFlight != null;

  Future<void> call({bool changed = false}) {
    if (_closed) return Future<void>.value();
    final f = _inFlight;
    final at = _startedAt;
    if (f != null && at != null && clock.now().difference(at) < joinWindow) {
      if (changed) {
        _again = true;
      } else {
        _joined = true;
      }
      return f;
    }
    return _start();
  }

  Future<void> _start() {
    final gen = ++_gen;
    _startedAt = clock.now();
    _again = false;
    _joined = false;
    late final Future<void> f;
    f = _loop(gen).whenComplete(() {
      if (identical(_inFlight, f)) {
        _inFlight = null;
        _startedAt = null;
      }
    });
    _inFlight = f;
    return f;
  }

  Future<void> _loop(int gen) async {
    bool latest() => !_closed && gen == _gen;
    for (var round = 1; ; round++) {
      var ok = false;
      try {
        ok = await _run(latest);
      } catch (_) {
        ok = false;
      }
      if (!latest()) return; // a newer round took over
      final again = _again || (!ok && _joined);
      if (!again || round >= maxRounds) return;
      _again = false;
      _joined = false;
      _startedAt = clock.now();
    }
  }

  /// The section left the screen: nothing paints any more.
  void close() {
    _closed = true;
    _gen++;
  }
}
