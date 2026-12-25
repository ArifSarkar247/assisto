import 'dart:async';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:http/io_client.dart' show IOClient;

/// offline1st — ONE honest answer to "can this phone reach Assisto right
/// now?", fed by every real API call (no extra traffic while online).
///
/// * A call that could not reach the server at all (no network, airplane
///   mode, DNS failure, connection refused / reset) -> [online] = false and a
///   tiny probe (GET /health, ~100 bytes) runs every few seconds while the
///   app is in the foreground, until the server answers again.
/// * ANY HTTP answer (even 4xx/5xx) means the network is up -> online.
/// * Back online fires [onBackOnline] listeners (the outbox flush, a quiet
///   session refresh, the chat list reload) — in registration order.
///
/// Pure Dart (dart:io + package:http) — no native plugin, nothing before the
/// first frame, so it can never block or crash the launch.
class NetStatus {
  NetStatus._();
  static final NetStatus instance = NetStatus._();

  /// true while the last real answer came from the server.
  final ValueNotifier<bool> online = ValueNotifier<bool>(true);

  /// The /health probe (set by AppState; null = no probing, e.g. tests).
  Future<bool> Function()? probe;

  final List<void Function()> _back = [];
  Timer? _timer;
  int _step = 0;
  bool _paused = false;

  static const probeCadence = <Duration>[
    Duration(seconds: 3),
    Duration(seconds: 5),
    Duration(seconds: 8),
    Duration(seconds: 15),
  ];

  /// Called when the server is reachable again (after an offline spell).
  void onBackOnline(void Function() cb) {
    if (!_back.contains(cb)) _back.add(cb);
  }

  void removeBackOnline(void Function() cb) => _back.remove(cb);

  /// True for failures that mean "the server could not be reached" (never
  /// for an HTTP answer: those are reported through [reportAnswer]).
  static bool isNetworkError(Object e) =>
      e is SocketException ||
      e is HandshakeException ||
      e is HttpException ||
      e is http.ClientException;

  /// The server answered (any status) -> online.
  void reportAnswer() {
    if (online.value) return;
    online.value = true;
    _timer?.cancel();
    _timer = null;
    _step = 0;
    for (final cb in List.of(_back)) {
      try {
        cb();
      } catch (_) {}
    }
  }

  /// linkchan (row 50): the server refused a request's sign-in (HTTP 401) —
  /// e.g. the main phone just logged THIS linked phone out. The listener
  /// (AppState) re-checks the session with /me and signs out at once when
  /// the server says it is gone, instead of only at the next app start.
  /// [authorization] = the request's own Authorization header, so a 401 for
  /// an older / other client's token never touches the current session.
  void Function(String authorization)? onAuthRejected;

  void reportAuthRejected(String authorization) {
    final cb = onAuthRejected;
    if (cb == null) return;
    try {
      cb(authorization);
    } catch (_) {}
  }

  /// A request failed before any answer. Only real network errors count.
  void reportFailure(Object e) {
    if (!isNetworkError(e)) return;
    if (online.value) online.value = false;
    _schedule();
  }

  /// App to background: stop probing (no battery / data in the background).
  void pause() {
    _paused = true;
    _timer?.cancel();
    _timer = null;
  }

  /// App to foreground: probe at once when we think we are offline.
  void resume() {
    _paused = false;
    if (!online.value) {
      _step = 0;
      _timer?.cancel();
      _timer = null;
      unawaited(_probeNow());
    }
  }

  void _schedule() {
    if (_paused || _timer != null || probe == null) return;
    final d = probeCadence[_step.clamp(0, probeCadence.length - 1)];
    _step++;
    _timer = Timer(d, () {
      _timer = null;
      unawaited(_probeNow());
    });
  }

  Future<void> _probeNow() async {
    final p = probe;
    if (p == null || online.value) return;
    var ok = false;
    try {
      ok = await p();
    } catch (_) {
      ok = false;
    }
    if (ok) {
      reportAnswer();
    } else {
      _schedule();
    }
  }

  @visibleForTesting
  void resetForTest() {
    _timer?.cancel();
    _timer = null;
    _step = 0;
    _paused = false;
    _back.clear();
    probe = null;
    onAuthRejected = null;
    online.value = true;
  }
}

/// home-slownet: a request that got no answer in time (a black-holed
/// network: weak 2G cell, captive Wi-Fi, a socket left dead by a network
/// switch). It IS a network error ([NetStatus.isNetworkError]), so every
/// screen's existing "offline / not sent" path handles it — never a raw text.
class NetTimeoutException extends http.ClientException {
  NetTimeoutException(String what, Uri? url) : super('No answer in time ($what)', url);
}

/// Wraps the app's HTTP client: every answer / network failure feeds
/// [NetStatus].
///
/// home-slownet: no request waits for ever. Dart's HTTP client has no
/// timeout of its own, so on a black-holed network a request could hang for
/// minutes (or for good): a spinner that never stops, a badge refresh that
/// never runs again (it shares the hung request), a session check that
/// blocks every later one. Two bounds, both reported as a network failure:
///   * the answer (status line) must start within [readHeadTimeout] for a
///     GET / HEAD / DELETE, [writeHeadTimeout] for a small POST / PUT /
///     PATCH (an AI answer is made before the first byte; the server's own
///     worker limit is 60 s). Uploads (multipart, streamed, or a body over
///     [smallBody]) get no such bound — 2G may need minutes to send them;
///   * once the answer started, it may not stall longer than [idleTimeout]
///     between two chunks.
class NetWatchClient extends http.BaseClient {
  /// [fresh] (optional) makes a new inner client for [resetConnections];
  /// without it (tests' fixed clients) a reset does nothing.
  NetWatchClient(this._inner, {NetStatus? status, this.fresh})
      : _status = status ?? NetStatus.instance {
    if (fresh != null) {
      _all.removeWhere((w) => w.target == null);
      _all.add(WeakReference(this));
    }
  }

  /// netswitch: every app pool that can be reset (weak: a dropped ApiClient
  /// is never kept alive by this list).
  static final List<WeakReference<NetWatchClient>> _all = [];

  /// netswitch: the phone's default network changed — every app pool drops
  /// the old network's sockets ([NetSwitch] calls this app-wide).
  static int resetAll() {
    var n = 0;
    for (final w in List.of(_all)) {
      final c = w.target;
      if (c == null) {
        _all.remove(w);
        continue;
      }
      if (c.resetConnections()) n++;
    }
    return n;
  }
  http.Client _inner;
  final NetStatus _status;
  final http.Client Function()? fresh;

  /// netswitch: how many times the connection pool was dropped (tests).
  int resets = 0;

  /// netswitch (nightly-h6c gc3_netdrop run 51717257380, e2e9b run
  /// 51688951212): the phone's default network changed (mobile data <->
  /// Wi-Fi, or back from no network). Keep-alive sockets opened on the old
  /// network look idle-and-fine to Dart, but a request written on one gets
  /// no answer until the 30 s / 75 s bound. New requests now go through a
  /// fresh pool; the old pool closes its IDLE sockets at once and lets the
  /// requests still running finish (an AI answer on the still-lingering old
  /// network is never cut — and never sent twice).
  bool resetConnections() {
    final f = fresh;
    if (f == null) return false;
    final old = _inner;
    _inner = f();
    resets++;
    try {
      old.close();
    } catch (_) {}
    return true;
  }

  static const readHeadTimeout = Duration(seconds: 30);
  static const writeHeadTimeout = Duration(seconds: 75);
  static const idleTimeout = Duration(seconds: 30);
  static const smallBody = 64 * 1024;

  /// The bound on the start of the answer, or null (an upload: unbounded).
  static Duration? headTimeoutFor(http.BaseRequest r) {
    const reads = {'GET', 'HEAD', 'DELETE', 'OPTIONS'};
    if (reads.contains(r.method.toUpperCase())) return readHeadTimeout;
    if (r is! http.Request) return null; // multipart / streamed upload
    if (r.bodyBytes.length > smallBody) return null;
    return writeHeadTimeout;
  }

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    http.StreamedResponse r;
    try {
      final head = headTimeoutFor(request);
      final f = _inner.send(request);
      r = head == null
          ? await f
          : await f.timeout(head,
              onTimeout: () => throw NetTimeoutException('answer', request.url));
      // netswitch: back from an offline spell = most likely a NEW network;
      // sockets pooled before / during it are not trusted any more
      if (!_status.online.value) resetConnections();
      _status.reportAnswer();
      // linkchan (row 50): a 401 on a signed-in request -> AppState checks
      // /me and signs out at once when the server revoked this session
      final auth = request.headers['Authorization'];
      if (r.statusCode == 401 && auth != null && auth.isNotEmpty) {
        _status.reportAuthRejected(auth);
      }
    } catch (e) {
      _status.reportFailure(e);
      rethrow;
    }
    return http.StreamedResponse(_idleBound(r.stream, request.url), r.statusCode,
        contentLength: r.contentLength,
        request: r.request,
        headers: r.headers,
        isRedirect: r.isRedirect,
        persistentConnection: r.persistentConnection,
        reasonPhrase: r.reasonPhrase);
  }

  /// [src], failing with [NetTimeoutException] when no bytes came for
  /// [idleTimeout] (the clock stops while the reader pauses).
  Stream<List<int>> _idleBound(Stream<List<int>> src, Uri url) {
    late final StreamController<List<int>> out;
    StreamSubscription<List<int>>? sub;
    Timer? timer;
    void arm() {
      timer?.cancel();
      timer = Timer(idleTimeout, () {
        final e = NetTimeoutException('stalled', url);
        _status.reportFailure(e);
        out.addError(e);
        unawaited(sub?.cancel());
        sub = null;
        out.close();
      });
    }

    out = StreamController<List<int>>(
      sync: true,
      onListen: () {
        arm();
        sub = src.listen((d) {
          arm();
          out.add(d);
        }, onError: out.addError, onDone: () {
          timer?.cancel();
          sub = null;
          out.close();
        });
      },
      onPause: () {
        timer?.cancel();
        sub?.pause();
      },
      onResume: () {
        arm();
        sub?.resume();
      },
      // The source's cancel is not awaited: nothing here needs the socket's
      // teardown, and the reader's "done" never waits on it.
      onCancel: () {
        timer?.cancel();
        unawaited(sub?.cancel());
        sub = null;
      },
    );
    return out.stream;
  }

  @override
  void close() => _inner.close();
}

/// netswitch: the app's real HTTP pool — dart:io's HttpClient with a
/// bounded CONNECT (a SYN into a dead route fails in [connectTimeout], not
/// after the 30 s / 75 s answer bound), and a GRACEFUL [close]: idle sockets
/// go at once, running requests finish ([IOClient.close] would abort them).
class PooledHttpClient extends http.BaseClient {
  PooledHttpClient({Duration connectTimeout = const Duration(seconds: 12)})
      : _io = HttpClient() {
    try {
      _io.connectionTimeout = connectTimeout;
    } catch (_) {} // a test's stand-in HttpClient may refuse every call
    _c = IOClient(_io);
  }
  final HttpClient _io;
  late final IOClient _c;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) =>
      _c.send(request);

  @override
  void close() {
    try {
      _io.close();
    } catch (_) {}
  }

  /// The app's pool factory, bound to the zone it is made in: a test's
  /// `http.runWithClient` override keeps working (also for the pools made
  /// later by [NetWatchClient.resetConnections]); only the plain default
  /// client is swapped for this one.
  static http.Client Function() factoryForZone() {
    final zone = Zone.current;
    return () {
      final c = zone.run(http.Client.new);
      // the plain default: dropped unused (it opened no socket; closing it
      // would only call into a test's stand-in HttpClient)
      if (c is IOClient) return PooledHttpClient();
      return c;
    };
  }
}
