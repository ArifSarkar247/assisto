// gcall-net (21 Dec): ApiGroupSignaling.signal() must return a real
// Future<void>. It returned transport.send()'s Future<Map> typed as
// Future<void>, so the controller's `.catchError((_) {})` threw
// "The error handler of Future.catchError must return a value of the
// future's type" whenever a signal failed (calls2emu 50923749207: an
// uncaught ArgumentError while one phone had no network).
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/api.dart';
import 'package:assisto/calls/group_call_api.dart';
import 'package:assisto/realtime/realtime_transport.dart';

void main() {
  test('a failed signal is caught by catchError((_) {}) — no ArgumentError',
      () async {
    final rt = PollRealtimeTransport(
      get: (_) async => <String, dynamic>{},
      post: (_, __) async => throw StateError('410 leg ended'),
    );
    final s = ApiGroupSignaling(GroupCallApi(ApiClient()), rt);
    Object? leaked;
    await s
        .signal(7, 'ice', {'candidate': 'c'})
        .catchError((_) {})
        .catchError((Object e) {
      leaked = e;
    });
    expect(leaked, isNull);
  });

  // speed-slow3: a failed backlog read must not look like an empty queue
  test('a failed backlog read throws (the controller reads again)', () async {
    final rt = PollRealtimeTransport(
      get: (_) async => throw StateError('network switched'),
      post: (_, __) async => <String, dynamic>{},
    );
    final s = ApiGroupSignaling(GroupCallApi(ApiClient()), rt);
    await expectLater(s.backlog(7), throwsA(isA<StateError>()));
  });
}
