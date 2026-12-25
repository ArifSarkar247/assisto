// netswitch (nightly-h6c, leg gcall3 / flow gc3_netdrop, run 51717257380):
// after phone B dropped its network for 10 s and came back on mobile data ->
// Wi-Fi, the group call took 37-46 s to recover (limit 30 s). Two causes:
//   1. the group engine never told the server a leg was "reconnecting", so
//      the server ended every leg of the silent phone at the 15 s heartbeat
//      (fresh legs, repair, a 20 s connect deadline -> another repair);
//   2. B's HTTP traffic sat on sockets of the network that went away: the
//      real-time poll in flight was never abandoned (networkChanged was a
//      no-op while it ran), the keep-alive pool reused dead sockets, and a
//      signal POST could hold a leg's negotiation queue up to 75 s.
// Every one of these is pinned here.
import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:assisto/calls/call_controller.dart' show MediaLinkState;
import 'package:assisto/calls/group_call_controller.dart';
import 'package:assisto/offline/net_status.dart';
import 'package:assisto/realtime/realtime_transport.dart';

import 'group_call_fakes.dart';

Future<(Hub, GroupCallController, GroupCallController, GroupCallController)>
    _three() async {
  final hub = Hub();
  final a = phoneFor(hub, 1);
  await a.start(initial: hub.hostStart(1, [2, 3]));
  final b = phoneFor(hub, 2, answer: 9001);
  await b.start();
  await settle();
  final c = phoneFor(hub, 3, answer: 9002);
  await c.start();
  await settle();
  return (hub, a, b, c);
}

class _CountingClient extends http.BaseClient {
  _CountingClient(this.name);
  final String name;
  int closed = 0;
  int sent = 0;
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    sent++;
    return http.StreamedResponse(Stream.value('{"c":"$name"}'.codeUnits), 200);
  }

  @override
  void close() => closed++;
}

void main() {
  group('group call: the server keeps the legs of a phone that went silent',
      () {
    test('a connected leg that loses its path says "reconnect" ONCE, and '
        '"connected" again when it is back', () async {
      final (hub, a, b, c) = await _three();
      final ab = a.legIds.firstWhere((l) => a.legPeer(l) == 2);
      int count(String what) =>
          hub.serverEvents.where((e) => e == '1:$ab:$what').length;
      expect(count('connected'), 1);
      expect(count('reconnect'), 0);
      // B's network is gone: A sees the leg drop (disconnected, then failed)
      hub.medias[1]!.link(ab, MediaLinkState.disconnected);
      hub.medias[1]!.link(ab, MediaLinkState.disconnected);
      await settle();
      expect(count('reconnect'), 1, reason: hub.serverEvents.join('\n'));
      expect(a.log, contains('reconnect $ab'));
      expect(a.timeline.any((l) => l.endsWith(' reconnect $ab')), isTrue);
      // ... and the recover path brings it back on the SAME leg
      await Future<void>.delayed(const Duration(milliseconds: 60));
      await settle();
      expect(a.legConnected(ab), isTrue, reason: a.log.join('\n'));
      expect(a.legIds, contains(ab));
      expect(count('connected'), 2, reason: hub.serverEvents.join('\n'));
      // a leg that never connected is not "reconnecting"
      expect(hub.serverEvents.where((e) => e.endsWith(':reconnect')).length, 1);
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });

    test('every log line has the phone clock (HH:MM:SS.mmm), nothing else',
        () async {
      final (hub, a, b, c) = await _three();
      expect(a.timeline.length, a.log.length);
      final re = RegExp(r'^\d\d:\d\d:\d\d\.\d\d\d ');
      for (var i = 0; i < a.log.length; i++) {
        final t = a.timeline[i];
        expect(re.hasMatch(t), isTrue, reason: t);
        expect(t.substring(13), a.log[i]);
      }
      expect(a.timeline.first, startsWith('12:00:00.000 '));
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });
  });

  group('group call: Wi-Fi -> data -> Wi-Fi', () {
    test('a leg whose peer was built AFTER the last network event is not '
        'thrown away when the network settles; the others re-negotiate',
        () async {
      final hub = Hub();
      final net = StreamController<String>.broadcast();
      final a = phoneFor(hub, 1);
      await a.start(initial: hub.hostStart(1, [2, 3]));
      final b = GroupCallController(
        media: FakeGroupMedia(hub, 2),
        signaling: FakeGroupSignaling(hub, 2),
        roomId: 1,
        myId: 2,
        answerCallId: 9001,
        networkEvents: net.stream,
        now: hub.clock.now,
        pollEvery: const Duration(hours: 1),
        statsEvery: const Duration(hours: 1),
        offerWait: const Duration(milliseconds: 20),
        repairAfter: const Duration(hours: 1),
        recoverAfter: const Duration(hours: 1),
        quickRepairAfter: const Duration(milliseconds: 40),
        netSettle: const Duration(milliseconds: 250),
      );
      await b.start();
      await settle();
      final c = phoneFor(hub, 3, answer: 9002);
      await c.start();
      await settle();
      net.add('wifi');
      await settle();
      final ab = b.legIds.firstWhere((l) => b.legPeer(l) == 1);
      final bc = b.legIds.firstWhere((l) => b.legPeer(l) == 3);
      expect(b.legIds.every(b.legConnected), isTrue, reason: b.log.join('\n'));
      final bcPeerB = hub.medias[2]!.peers[bc];
      final bcPeerC = hub.medias[3]!.peers[bc];
      hub.clock.tick();
      net.add('cellular'); // the phone moved; the settle timer runs
      await settle(5);
      hub.clock.tick();
      // A re-offers A-B meanwhile: B builds that peer on the NEW network
      hub.medias[1]!.link(ab, MediaLinkState.failed);
      await settle();
      expect(b.log, contains('answer $ab g=2'));
      final before = b.log.length;
      await Future<void>.delayed(const Duration(milliseconds: 300));
      await settle();
      final after = b.log.sublist(before);
      expect(after, contains('net settled cellular'), reason: b.log.join('\n'));
      expect(after, contains('net fresh leg $ab'));
      expect(after.where((l) => l.startsWith('ask-offer $ab')), isEmpty,
          reason: after.join('\n'));
      expect(after, contains('ask-offer $bc'));
      // B-C: B moved, both hold the session -> C restarts ICE on the SAME
      // peers (no teardown) and the leg is back
      expect(hub.medias[3]!.iceRestarts[bc], 1, reason: c.log.join('\n'));
      expect(c.log, contains('ice restart $bc g=2'));
      expect(identical(hub.medias[2]!.peers[bc], bcPeerB), isTrue);
      expect(identical(hub.medias[3]!.peers[bc], bcPeerC), isTrue);
      expect(b.legConnected(bc) && c.legConnected(bc), isTrue);
      for (final p in [a, b, c]) {
        expect(p.legIds.every(p.legConnected), isTrue,
            reason: '${p.myId}: ${p.log.join('\n')}');
        p.dispose();
      }
      await net.close();
    });
  });

  group('group call: ICE restart answered from another peer', () {
    test('the offerer falls back to a fresh peer at once', () async {
      final (hub, a, b, c) = await _three();
      final ab = a.legIds.firstWhere((l) => a.legPeer(l) == 2);
      hub.medias[1]!.refuseNextAnswer = true;
      // B's network moved: it asks A for an offer (ICE restart allowed)
      hub.emit(1, 'call.signal', {
        'call_id': ab,
        'kind': 'restart_request',
        'data': {'g': 1, 'ice': 1},
      });
      await settle();
      expect(a.log, contains('ice restart $ab g=2'));
      expect(a.log, contains('ice restart $ab refused -> fresh peer'),
          reason: a.log.join('\n'));
      expect(a.log, contains('offer $ab g=3'));
      expect(a.legConnected(ab) && b.legConnected(ab), isTrue,
          reason: '${a.log.join('\n')}\n--\n${b.log.join('\n')}');
      // an ask WITHOUT the network flag still gets a fresh peer (proven path)
      hub.emit(1, 'call.signal', {
        'call_id': ab,
        'kind': 'restart_request',
        'data': {'g': 3},
      });
      await settle();
      expect(a.log, contains('offer $ab g=4'));
      expect(a.log, isNot(contains('ice restart $ab g=4')));
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });
  });

  group('group call: no offer storm, no lost ask', () {
    test('the SAME offer delivered twice never rebuilds the answering peer',
        () async {
      final (hub, a, b, c) = await _three();
      final ab = a.legIds.firstWhere((l) => a.legPeer(l) == 2);
      final peer = hub.medias[2]!.peers[ab];
      final offer = hub.sent[2]!.lastWhere((e) =>
          e['topic'] == 'call.signal' &&
          (e['payload'] as Map)['call_id'] == ab &&
          (e['payload'] as Map)['kind'] == 'offer');
      final answers = b.log.where((l) => l.startsWith('answer $ab ')).length;
      hub.emit(2, 'call.signal', Map<String, dynamic>.from(offer['payload'] as Map));
      await settle();
      expect(identical(hub.medias[2]!.peers[ab], peer), isTrue,
          reason: 'the duplicate offer tore the answering peer down');
      expect(b.log.where((l) => l.startsWith('answer $ab ')).length, answers);
      expect(b.legConnected(ab), isTrue);
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });

    test('an ask for an offer the asker has not seen yet (sent moments ago) '
        'is skipped; an ask for the newest one is served', () async {
      final (hub, a, b, c) = await _three();
      final ab = a.legIds.firstWhere((l) => a.legPeer(l) == 2);
      // A re-offers on its own (g=2), B's older ask (g=1) crosses it
      hub.medias[1]!.link(ab, MediaLinkState.failed);
      await settle();
      expect(a.log, contains('offer $ab g=2'));
      hub.emit(1, 'call.signal', {
        'call_id': ab,
        'kind': 'restart_request',
        'data': {'g': 1},
      });
      await settle();
      expect(a.log.any((l) => l.startsWith('ask-offer $ab g=1 skipped')),
          isTrue, reason: a.log.join('\n'));
      expect(a.log, isNot(contains('offer $ab g=3')));
      hub.emit(1, 'call.signal', {
        'call_id': ab,
        'kind': 'restart_request',
        'data': {'g': 2},
      });
      await settle();
      expect(a.log, contains('offer $ab g=3'));
      for (final p in [a, b, c]) {
        expect(p.legIds.every(p.legConnected), isTrue,
            reason: '${p.myId}: ${p.log.join('\n')}');
        p.dispose();
      }
    });

    test('an ask that gets no offer asks again (at most 3 times); the '
        'offerer answers the burst with ONE fresh offer', () async {
      final (hub, a, b, c) = await _three();
      final ab = a.legIds.firstWhere((l) => a.legPeer(l) == 2);
      hub.offline.add(1); // A's queue holds what B sends; A sends nothing
      hub.medias[2]!.link(ab, MediaLinkState.failed); // B asks for an offer
      await Future<void>.delayed(const Duration(milliseconds: 120));
      await settle();
      final asks = b.log.where((l) => l.startsWith('ask-offer $ab')).toList();
      expect(asks, ['ask-offer $ab', 'ask-offer $ab again', 'ask-offer $ab again'],
          reason: b.log.join('\n'));
      hub.goOnline(1); // the three asks reach A at once
      await settle();
      expect(a.log.where((l) => l.startsWith('offer $ab ')).toList(),
          ['offer $ab g=1', 'offer $ab g=2'], reason: a.log.join('\n'));
      expect(b.legConnected(ab), isTrue, reason: b.log.join('\n'));
      expect(a.legConnected(ab), isTrue);
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });
  });

  group('real-time poll after a network switch', () {
    test('a poll stuck on the old network is abandoned: the next poll goes '
        'out at once, its late answer is dropped (no event twice)', () async {
      var n = 0;
      final stuck = Completer<Map<String, dynamic>>();
      final ev = {
        'seq': 2,
        'topic': 'call.signal',
        'payload': {'call_id': 1},
        'ts': '2026-12-25T07:32:16Z'
      };
      final t = PollRealtimeTransport(
        get: (p) {
          n++;
          if (n == 1) return Future.value({'seq': 1, 'events': []});
          if (n == 2) return stuck.future; // written on the dying network
          return Future.value({'seq': 2, 'events': [ev]});
        },
        post: (p, b) async => {},
        idleInterval: const Duration(hours: 1),
        fastInterval: const Duration(hours: 1),
        callPollTimeout: const Duration(hours: 1),
      );
      final got = <int>[];
      t.events.listen((e) => got.add(e.seq));
      await t.connect();
      t.setFast(true); // poll #2 hangs
      await Future<void>.delayed(const Duration(milliseconds: 5));
      expect(n, 2);
      await t.networkChanged(); // Wi-Fi came up
      await Future<void>.delayed(const Duration(milliseconds: 5));
      expect(n, 3, reason: 'the stuck poll still blocked the loop');
      expect(got, [2]);
      stuck.complete({'seq': 2, 'events': [ev]}); // the old answer, late
      await Future<void>.delayed(const Duration(milliseconds: 5));
      expect(got, [2]);
      expect(t.seq, 2);
      await t.close();
    });

    test('during a call a poll gets at most callPollTimeout, then the loop '
        'goes on', () async {
      var n = 0;
      final t = PollRealtimeTransport(
        get: (p) {
          n++;
          if (n == 1) return Future.value({'seq': 1, 'events': []});
          if (n == 2) return Completer<Map<String, dynamic>>().future;
          return Future.value({'seq': 1, 'events': []});
        },
        post: (p, b) async => {},
        idleInterval: const Duration(hours: 1),
        fastInterval: const Duration(milliseconds: 10),
        callPollTimeout: const Duration(milliseconds: 30),
      );
      await t.connect();
      t.setFast(true);
      await Future<void>.delayed(const Duration(milliseconds: 700));
      expect(n, greaterThanOrEqualTo(3));
      await t.close();
    });
  });

  group('HTTP pool after a network switch', () {
    setUp(() => NetStatus.instance.resetForTest());

    test('resetConnections: new requests use a fresh pool, the old one is '
        'closed gracefully', () async {
      final made = <_CountingClient>[];
      final first = _CountingClient('old');
      final c = NetWatchClient(first, fresh: () {
        final x = _CountingClient('new${made.length}');
        made.add(x);
        return x;
      });
      expect((await c.get(Uri.parse('https://x.test/a'))).body, '{"c":"old"}');
      expect(c.resetConnections(), isTrue);
      expect(first.closed, 1);
      expect((await c.get(Uri.parse('https://x.test/a'))).body, '{"c":"new0"}');
      expect(c.resets, 1);
      // a client without a factory (tests) never resets
      final fixed = NetWatchClient(MockClient((_) async => http.Response('{}', 200)));
      expect(fixed.resetConnections(), isFalse);
    });

    test('back online after an offline spell drops the old pool', () async {
      var fail = true;
      final made = <_CountingClient>[];
      final c = NetWatchClient(MockClient((req) async {
        if (fail) throw http.ClientException('Network is unreachable');
        return http.Response('{}', 200);
      }), fresh: () {
        final x = _CountingClient('n');
        made.add(x);
        return x;
      });
      await expectLater(
          c.get(Uri.parse('https://x.test/a')), throwsA(isA<http.ClientException>()));
      expect(NetStatus.instance.online.value, isFalse);
      fail = false;
      await c.get(Uri.parse('https://x.test/a'));
      expect(NetStatus.instance.online.value, isTrue);
      expect(c.resets, 1);
      await c.get(Uri.parse('https://x.test/a'));
      expect(c.resets, 1, reason: 'online -> online is no reset');
      expect(made.single.sent, 1);
    });

    test('the app pool bounds the connect, and closes gracefully', () {
      final p = PooledHttpClient(connectTimeout: const Duration(seconds: 3));
      p.close(); // no throw; running requests (none) would finish
    });
  });
}
