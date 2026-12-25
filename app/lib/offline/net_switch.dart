import 'dart:async';
import 'dart:io';

import 'package:http/http.dart' as http;

import 'net_status.dart';

/// netswitch (e2e9b_offline_sos_retry run 51688951212: an SOS POST hung 75 s
/// right as the phone moved mobile data -> Wi-Fi) — ONE app-wide answer to
/// "the phone's default network just changed".
///
/// Fed by the native default-network callback for the whole time the app
/// runs (not only during a call). On every new network:
///   * every app HTTP pool drops the keep-alive sockets of the old network
///     ([NetWatchClient.resetAll]) — requests already running finish;
///   * [epoch] moves on and [changes] fires, so a safety request in flight on
///     the old network is sent again at once on a fresh connection
///     ([safetyRetry]).
class NetSwitch {
  NetSwitch._();
  static final NetSwitch instance = NetSwitch._();

  /// Bumped on every new default network (not on 'lost').
  int epoch = 0;
  String? lastKind;
  final _changes = StreamController<String>.broadcast();

  /// A new default network ('wifi' | 'cellular' | 'other').
  Stream<String> get changes => _changes.stream;

  StreamSubscription<String>? _sub;

  /// Listen to the platform's network events for the life of the app.
  void attach(Stream<String> events) {
    if (_sub != null) return;
    _sub = events.listen(report, onError: (_) {});
  }

  /// One platform event: 'wifi' | 'cellular' | 'other' | 'lost'.
  void report(String kind) {
    // the old network's sockets are dead either way
    NetWatchClient.resetAll();
    if (kind == 'lost') {
      lastKind = kind;
      return;
    }
    epoch++;
    lastKind = kind;
    _changes.add(kind);
  }

  /// Tests only.
  void debugReset() {
    unawaited(_sub?.cancel());
    _sub = null;
    epoch = 0;
    lastKind = null;
  }
}

/// A request is "network-failed" (worth sending again on a new network)
/// when it got no HTTP answer at all.
bool _netFailure(Object e) =>
    e is TimeoutException ||
    e is SocketException ||
    e is HandshakeException ||
    e is HttpException ||
    e is http.ClientException;

enum _Why { done, switched, timeout }

/// netswitch: send a SAFETY request (SOS raise / resolve, Safe Journey
/// arrive / "I'm OK", anti-theft escalate) so it never waits on a dead
/// socket:
///   * each try gets at most [perTry];
///   * a new default network while a try is in flight -> that try is left
///     behind and the request goes again AT ONCE on a fresh connection;
///   * a try with no answer in [perTry] -> the pools are dropped and it goes
///     again; an HTTP answer (any status) is final and never retried.
/// [send] MUST be idempotent (the same client id / the same state change on
/// every try): a try left behind can still reach the server, which then
/// answers the repeat as a duplicate — the family is never rung twice.
Future<T> safetyRetry<T>(Future<T> Function() send,
    {Duration perTry = const Duration(seconds: 10),
    int tries = 3,
    NetSwitch? net}) async {
  final ns = net ?? NetSwitch.instance;
  Object? last;
  StackTrace? lastSt;
  for (var i = 0; i < tries; i++) {
    final epoch0 = ns.epoch;
    final f = send();
    final done = Completer<_Why>();
    T? value;
    Object? err;
    StackTrace? errSt;
    f.then((v) {
      value = v;
      if (!done.isCompleted) done.complete(_Why.done);
    }, onError: (Object e, StackTrace st) {
      err = e;
      errSt = st;
      if (!done.isCompleted) done.complete(_Why.done);
    });
    final sub = ns.changes.listen((_) {
      if (!done.isCompleted) done.complete(_Why.switched);
    });
    final timer = Timer(perTry, () {
      if (!done.isCompleted) done.complete(_Why.timeout);
    });
    final why = await done.future;
    timer.cancel();
    // not awaited: a broadcast cancel answers with a root-zone future that a
    // fake clock (widget tests) never completes — the request would hang
    unawaited(sub.cancel());
    if (why == _Why.done) {
      final e = err;
      if (e == null) return value as T;
      // an HTTP answer (a refusal) is final; a failure on the network we
      // still have is the caller's offline path (its own retry / SMS steps)
      if (!_netFailure(e) || ns.epoch == epoch0) {
        Error.throwWithStackTrace(e, errSt ?? StackTrace.current);
      }
      last = e;
      lastSt = errSt;
      continue; // failed, but a new network came meanwhile: go again now
    }
    if (why == _Why.timeout) {
      NetWatchClient.resetAll();
      last = TimeoutException('no answer in time', perTry);
      lastSt = StackTrace.current;
    }
    // switched: the pools were already dropped by [NetSwitch.report]
  }
  Error.throwWithStackTrace(
      last ?? TimeoutException('no answer in time', perTry),
      lastSt ?? StackTrace.current);
}
