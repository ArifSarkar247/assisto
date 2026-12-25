// group-calls: the mesh engine on the phone, against an in-memory server
// with the same rules as core/views_group_calls.py (group_call_fakes.dart).
// Every pair of people must end up with ONE connected leg and media flowing
// both ways (the strict proof of the 1:1 release gate), through joins, late
// joins, leaves, a failed leg, and a handed-over 1:1 call.
import 'dart:async';

import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/calls/call_controller.dart' show MediaLinkState;
import 'package:assisto/calls/group_call_controller.dart';

import 'group_call_fakes.dart';

Future<void> proveAll(Hub hub, List<GroupCallController> phones) async {
  for (var i = 0; i < 8; i++) {
    hub.clock.tick();
    for (final p in phones) {
      await p.sampleStatsNow();
    }
  }
}

void main() {
  group('pure rules', () {
    LegStats st(int p, {int v = 0}) =>
        LegStats(audioPacketsIn: p, audioBytesIn: p * 80, videoFramesDecoded: v);
    final t0 = DateTime(2026, 11, 17);
    List<(DateTime, LegStats)> run(List<int> pk, {int v = 0}) => [
          for (var i = 0; i < pk.length; i++)
            (t0.add(Duration(seconds: i)), st(pk[i], v: v))
        ];

    test('media proof: audio grows for >= 6 s at every step', () {
      expect(mediaFlowProven(run([0, 50, 100, 150, 200, 250, 300])), isTrue);
      // only 5 s of samples
      expect(mediaFlowProven(run([0, 50, 100, 150, 200, 250])), isFalse);
      // stalled for one second -> not proven
      expect(mediaFlowProven(run([0, 50, 100, 100, 200, 250, 300])), isFalse);
      // nothing received
      expect(mediaFlowProven(run([0, 0, 0, 0, 0, 0, 0])), isFalse);
      expect(mediaFlowProven(const []), isFalse);
    });

    test('media proof: video expected needs decoded AND growing frames',
        () {
      final a = run([0, 50, 100, 150, 200, 250, 300]);
      expect(mediaFlowProven(a, expectVideo: true), isFalse);
      // frames decoded once, then frozen -> not proven (gatefix bar)
      final b = run([0, 50, 100, 150, 200, 250, 300], v: 30);
      expect(mediaFlowProven(b, expectVideo: true), isFalse);
      final c = [
        for (var i = 0; i < 7; i++)
          (t0.add(Duration(seconds: i)), st(i * 50, v: i * 15))
      ];
      expect(mediaFlowProven(c, expectVideo: true), isTrue);
    });

    test('weak-leg rule: > 8 % audio lost or > 600 ms round trip', () {
      LegStats w(int inn, int lost, {double rtt = 50}) => LegStats(
          audioPacketsIn: inn, audioPacketsLost: lost, rttMs: rtt);
      List<(DateTime, LegStats)> s(List<LegStats> xs) => [
            for (var i = 0; i < xs.length; i++)
              (t0.add(Duration(seconds: i)), xs[i])
          ];
      expect(legIsWeak(s([w(0, 0), w(50, 0), w(100, 0), w(150, 0)])), isFalse);
      expect(legIsWeak(s([w(0, 0), w(50, 10), w(100, 20), w(150, 30)])), isTrue);
      expect(legIsWeak(s([w(0, 0), w(50, 2), w(100, 4), w(150, 6)])), isFalse);
      expect(legIsWeak(s([w(0, 0), w(50, 0, rtt: 750)])), isTrue);
      expect(legIsWeak(s([w(0, 0)])), isFalse);
    });

    test('grid shape for 1..8 people', () {
      expect(gridShape(1), (1, 1));
      expect(gridShape(2), (1, 2));
      expect(gridShape(3), (2, 2));
      expect(gridShape(4), (2, 2));
      expect(gridShape(5), (2, 3));
      expect(gridShape(8), (2, 4));
    });
  });

  group('mesh engine', () {
    Future<(Hub, GroupCallController, GroupCallController,
        GroupCallController)> threeInCall() async {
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

    test('3 people: every pair connects; media flows both ways for every '
        'pair (strict proof)', () async {
      final (hub, a, b, c) = await threeInCall();
      for (final p in [a, b, c]) {
        expect(p.isLive, isTrue);
        expect(p.legIds.length, 2, reason: p.log.join('\n'));
        for (final l in p.legIds) {
          expect(p.legConnected(l), isTrue, reason: '${p.myId} leg $l');
        }
        expect(p.inCallCount, 3);
      }
      // each leg was reported connected to the server by both phones
      for (final l in hub.legs.keys) {
        expect(hub.serverEvents.where((e) => e.endsWith(':$l:connected')),
            hasLength(2));
      }
      await proveAll(hub, [a, b, c]);
      for (final p in [a, b, c]) {
        final proof = p.mediaProof;
        expect(proof.length, 2);
        expect(proof.values.every((v) => v), isTrue, reason: '$proof');
      }
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });

    test('VIDEO, 3 people: decoded frames grow both ways for every pair '
        '(gatefix 25f02670 bar)', () async {
      final hub = Hub(kind: 'video');
      final a = phoneFor(hub, 1, video: true);
      await a.start(initial: hub.hostStart(1, [2, 3]));
      final b = phoneFor(hub, 2, video: true);
      await b.start();
      await settle();
      final c = phoneFor(hub, 3, video: true);
      await c.start();
      await settle();
      for (final p in [a, b, c]) {
        await p.refresh(); // every tile knows the others' cameras are on
      }
      expect(hub.camera.values.every((v) => v), isTrue);
      await proveAll(hub, [a, b, c]);
      for (final p in [a, b, c]) {
        expect(p.mediaProof.length, 2);
        expect(p.mediaProof.values.every((v) => v), isTrue,
            reason: '${p.myId}: ${p.mediaProof}');
        expect((await p.evidence()).length, 2);
      }
      // a camera that is on but frozen -> that pair is NOT proven any more
      hub.frozenVideo.add(2);
      await proveAll(hub, [a]);
      expect(a.mediaProof[2], isFalse);
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });

    test('leave: the call goes on; the last two keep talking; the last '
        'one out ends it', () async {
      final (hub, a, b, c) = await threeInCall();
      await b.leave();
      await settle();
      expect(b.isEnded, isTrue);
      expect(b.endReason, GroupEndReason.left);
      for (final p in [a, c]) {
        expect(p.isLive, isTrue);
        expect(p.legIds.length, 1);
        expect(p.legPeer(p.legIds.single), p == a ? 3 : 1);
        expect(p.legConnected(p.legIds.single), isTrue);
        expect(p.tiles.map((t) => t.userId), isNot(contains(2)));
      }
      await proveAll(hub, [a, c]);
      expect(a.mediaProof[3], isTrue);
      expect(c.mediaProof[1], isTrue);
      await c.leave();
      await settle();
      expect(a.isEnded, isTrue);
      expect(a.endReason, GroupEndReason.ended);
      expect(hub.live, isFalse);
      a.dispose();
    });

    test('late join: a 4th person joins a live call and gets a leg with '
        'everyone', () async {
      final (hub, a, b, c) = await threeInCall();
      hub.state[4] = 'declined';
      final d = phoneFor(hub, 4);
      await d.start();
      await settle();
      expect(d.legIds.length, 3);
      for (final p in [a, b, c, d]) {
        expect(p.legIds.length, 3, reason: '${p.myId}: ${p.log}');
        expect(p.legIds.every(p.legConnected), isTrue);
      }
      await proveAll(hub, [a, b, c, d]);
      for (final p in [a, b, c, d]) {
        expect(p.mediaProof.values.every((v) => v), isTrue);
      }
      for (final p in [a, b, c, d]) {
        p.dispose();
      }
    });

    // speed-slow3 (gc3_netdrop): the answer's send failed (network flapping
    // right after it came back) and was dropped silently
    test('a failed answer send is resent; the pair connects with no re-offer',
        () async {
      final hub = Hub();
      final a = phoneFor(hub, 1);
      await a.start(initial: hub.hostStart(1, [2]));
      final sig = _FailFirstAnswer(hub, 2);
      const long = Duration(hours: 1);
      final b = GroupCallController(
        media: FakeGroupMedia(hub, 2),
        signaling: sig,
        roomId: 1,
        myId: 2,
        answerCallId: 9001,
        now: hub.clock.now,
        pollEvery: long,
        statsEvery: long,
        offerWait: long,
        repairAfter: long,
        recoverAfter: long,
        quickRepairAfter: long,
      );
      await b.start();
      await settle();
      expect(sig.failed, 1);
      final ab = a.legIds.single;
      expect(a.legConnected(ab), isFalse);
      await Future<void>.delayed(const Duration(milliseconds: 900));
      await settle();
      expect(b.log.any((l) => l.startsWith('resend answer $ab')), isTrue,
          reason: b.log.join('\n'));
      expect(a.legConnected(ab), isTrue, reason: a.log.join('\n'));
      expect(b.legConnected(ab), isTrue);
      expect(a.log.where((l) => l.startsWith('offer $ab ')).length, 1);
      a.dispose();
      b.dispose();
    });

    // speed-slow3 (gc3_netdrop): the leg's backlog read failed while the
    // network switched — the offer that came before the leg was lost
    test('a failed backlog read is retried', () async {
      final hub = Hub();
      final a = phoneFor(hub, 1);
      await a.start(initial: hub.hostStart(1, [2]));
      final sig = _FailFirstBacklog(hub, 2);
      const long = Duration(hours: 1);
      final b = GroupCallController(
        media: FakeGroupMedia(hub, 2),
        signaling: sig,
        roomId: 1,
        myId: 2,
        answerCallId: 9001,
        now: hub.clock.now,
        pollEvery: long,
        statsEvery: long,
        offerWait: long,
        repairAfter: long,
        recoverAfter: long,
        quickRepairAfter: long,
      );
      await b.start();
      await Future<void>.delayed(const Duration(milliseconds: 700));
      await settle();
      expect(sig.backlogCalls, greaterThanOrEqualTo(2));
      final ab = a.legIds.single;
      expect(b.legConnected(ab), isTrue, reason: b.log.join('\n'));
      a.dispose();
      b.dispose();
    });

    test('a failed leg re-offers (new generation) and reconnects', () async {
      final (hub, a, b, c) = await threeInCall();
      final ab = a.legIds.firstWhere((l) => a.legPeer(l) == 2);
      hub.medias[2]!.link(ab, MediaLinkState.failed);
      await settle();
      expect(b.log, contains('ask-offer $ab'));
      expect(a.log, contains('offer $ab g=2'));
      expect(a.legConnected(ab), isTrue);
      expect(b.legConnected(ab), isTrue);
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });

    test('a handed-over 1:1 call never uses its stale offer', () async {
      final hub = Hub();
      hub.state[1] = 'joined';
      hub.state[2] = 'joined';
      hub.legs[900] = (1, 2);
      hub.sent[2] = [
        {
          'seq': 50,
          'topic': 'call.signal',
          'payload': {
            'call_id': 900,
            'kind': 'offer',
            'data': {'type': 'offer', 'sdp': 'STALE'}
          }
        }
      ];
      hub.seq = 60;
      final b = phoneFor(hub, 2, adopt: 900, since: 60);
      await b.start();
      final a = phoneFor(hub, 1, adopt: 900, since: 60);
      await a.start(initial: hub.snap(1));
      await settle();
      final peer = hub.medias[2]!.peers[900]!;
      expect(peer.lastRemoteSdp, startsWith('o-1-900'));
      expect(b.legConnected(900), isTrue);
      expect(a.legConnected(900), isTrue);
      a.dispose();
      b.dispose();
    });

    test('gcall3: a room event while the mic is still opening never makes '
        'a leg without the mic (CI 49631759857: B answered recvonly)',
        () async {
      final hub = Hub();
      hub.state[1] = 'joined';
      hub.state[2] = 'joined';
      hub.legs[900] = (1, 2);
      hub.seq = 60;
      final b = phoneFor(hub, 2, adopt: 900, since: 60);
      final m = hub.medias[2]!;
      final gate = Completer<void>();
      m.openGate = gate;
      final started = b.start();
      await settle();
      hub.emit(2, 'group.state', {'room_id': 1}); // e.g. A added someone
      await settle();
      gate.complete();
      await started;
      final a = phoneFor(hub, 1, adopt: 900, since: 60);
      await a.start(initial: hub.snap(1));
      await settle();
      expect(m.peersBeforeOpen, isEmpty, reason: b.log.join('\n'));
      expect(b.legConnected(900), isTrue, reason: b.log.join('\n'));
      expect(a.legConnected(900), isTrue);
      a.dispose();
      b.dispose();
    });

    test('full call -> clear end reason; mic refused -> honest reason',
        () async {
      final hub = Hub();
      hub.hostStart(1, [2]);
      hub.joinError = 'full';
      final b = phoneFor(hub, 2);
      await b.start();
      expect(b.endReason, GroupEndReason.full);
      final hub2 = Hub();
      hub2.hostStart(1, [2]);
      final c = phoneFor(hub2, 2, denyMic: true);
      await c.start();
      expect(c.endReason, GroupEndReason.mediaDenied);
    });

    test('add person: results per person, ringing tile, blocked refused',
        () async {
      final (hub, a, b, c) = await threeInCall();
      hub.blocked.add(6);
      final res = await a.invite([5, 6]);
      expect(res.firstWhere((r) => r['user_id'] == 5)['ok'], isTrue);
      expect(res.firstWhere((r) => r['user_id'] == 6)['code'], 'unavailable');
      expect(a.tiles.firstWhere((t) => t.userId == 5).ringing, isTrue);
      expect(a.seatedUserIds, containsAll([1, 2, 3, 5]));
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });

    // ---- world-class 14 Dec: poor network ---------------------------------
    test('Wi-Fi <-> mobile data: every leg re-negotiates at once and comes '
        'back', () async {
      final hub = Hub();
      final net = StreamController<String>.broadcast();
      final a = phoneFor(hub, 1, net: net.stream);
      await a.start(initial: hub.hostStart(1, [2, 3]));
      final b = phoneFor(hub, 2, answer: 9001);
      await b.start();
      await settle();
      final c = phoneFor(hub, 3, answer: 9002);
      await c.start();
      await settle();
      net.add('wifi'); // the network the call started on
      await settle();
      expect(a.log.where((l) => l.startsWith('offer ') && l.endsWith('g=2')),
          isEmpty);
      net.add('cellular'); // switched mid-call
      await settle();
      // A is the offerer of both legs here (it rang B and C)
      for (final l in a.legIds) {
        expect(a.log, contains('offer $l g=2'), reason: a.log.join('\n'));
        expect(a.legConnected(l), isTrue);
      }
      expect(a.onMobileData, isTrue);
      for (final p in [a, b, c]) {
        expect(p.legIds.every(p.legConnected), isTrue);
        p.dispose();
      }
      await net.close();
    });

    test('network DROP (no Wi-Fi, no data) then back on the SAME Wi-Fi: '
        'every leg re-negotiates, the real-time poll is nudged', () async {
      // gcall-net 21 Dec: the outage spent every restart (nothing could
      // leave the phone) and Wi-Fi -> Wi-Fi was "no change" -> dead legs.
      final hub = Hub();
      final net = StreamController<String>.broadcast();
      final a = phoneFor(hub, 1, net: net.stream);
      await a.start(initial: hub.hostStart(1, [2, 3]));
      final b = phoneFor(hub, 2, answer: 9001);
      await b.start();
      await settle();
      final c = phoneFor(hub, 3, answer: 9002);
      await c.start();
      await settle();
      net.add('wifi');
      await settle();
      expect(a.legIds.every(a.legConnected), isTrue);
      hub.offline.add(1);
      net.add('lost');
      await settle();
      expect(a.log, contains('net lost'));
      for (final l in a.legIds) {
        for (var i = 0; i < 4; i++) {
          hub.medias[1]!.link(l, MediaLinkState.failed);
          await settle();
        }
        expect(a.legConnected(l), isFalse);
      }
      final gens = {
        for (final l in a.legIds)
          l: a.log.where((x) => x.startsWith('offer $l ')).length
      };
      hub.goOnline(1);
      net.add('wifi'); // the same Wi-Fi comes back
      await settle();
      for (final p in [a, b, c]) {
        expect(p.legIds.every(p.legConnected), isTrue,
            reason: '${p.myId}: ${p.log.join('\n')}');
      }
      for (final l in a.legIds) {
        expect(a.log.where((x) => x.startsWith('offer $l ')).length,
            greaterThan(gens[l]!), reason: a.log.join('\n'));
      }
      expect((a.signaling as FakeGroupSignaling).netHints, contains('wifi'));
      await proveAll(hub, [a, b, c]);
      for (final p in [a, b, c]) {
        p.dispose();
      }
      await net.close();
    });

    test('radios coming back one by one (cellular, Wi-Fi, cellular, Wi-Fi '
        'within moments) re-negotiate each leg ONCE, and every leg comes back',
        () async {
      // h1-nightly (calls2emu 51623788349, gc3_netdrop 45.8 s): each of the
      // four reports re-negotiated every leg, each fresh offer killed the
      // one before it, and only the slow full repair brought the call back.
      final hub = Hub();
      final net = StreamController<String>.broadcast();
      final a = phoneFor(hub, 1, net: net.stream);
      await a.start(initial: hub.hostStart(1, [2, 3]));
      final b = phoneFor(hub, 2, answer: 9001);
      await b.start();
      await settle();
      final c = phoneFor(hub, 3, answer: 9002);
      await c.start();
      await settle();
      net.add('wifi');
      await settle();
      expect(a.legIds.every(a.legConnected), isTrue);
      net.add('lost');
      await settle();
      for (final k in ['cellular', 'wifi', 'cellular', 'wifi']) {
        net.add(k); // no pause: the radios flap faster than netSettle
      }
      await settle();
      for (final l in a.legIds) {
        expect(a.log.where((x) => x.startsWith('offer $l ')).toList(),
            ['offer $l g=1', 'offer $l g=2'],
            reason: 'one re-offer per leg after the flapping:\n${a.log.join('\n')}');
      }
      expect(a.log.where((x) => x.startsWith('net settled')).length, 1);
      for (final p in [a, b, c]) {
        expect(p.legIds.every(p.legConnected), isTrue,
            reason: '${p.myId}: ${p.log.join('\n')}');
      }
      await proveAll(hub, [a, b, c]);
      for (final p in [a, b, c]) {
        p.dispose();
      }
      await net.close();
    });

    test('a leg closed while its peer is being rebuilt leaves no live peer '
        'behind (no mic / camera for a gone leg)', () async {
      final hub = Hub();
      final net = StreamController<String>.broadcast();
      final a = phoneFor(hub, 1, net: net.stream);
      await a.start(initial: hub.hostStart(1, [2, 3]));
      final b = phoneFor(hub, 2, answer: 9001);
      await b.start();
      await settle();
      final c = phoneFor(hub, 3, answer: 9002);
      await c.start();
      await settle();
      net.add('wifi');
      await settle();
      final ab = a.legIds.firstWhere((l) => a.legPeer(l) == 2);
      final gate = hub.medias[1]!.addGate = Completer<void>();
      net.add('cellular'); // every leg re-negotiates: a fresh peer each
      await settle();
      // the server ends A-B meanwhile (B's phone gave the leg up)
      hub.ended.add(ab);
      hub.emit(1, 'call.state', {'call_id': ab, 'phase': 'ended'});
      await settle();
      expect(a.legIds, isNot(contains(ab)));
      hub.medias[1]!.addGate = null;
      gate.complete();
      await settle();
      expect(hub.medias[1]!.peers.containsKey(ab), isFalse,
          reason: 'a live peer was left behind for the closed leg $ab');
      for (final p in [a, b, c]) {
        p.dispose();
      }
      await net.close();
    });

    test('a slow (older) snapshot never closes a leg a newer one opened',
        () async {
      // calls2emu 50930311623: "A leg+12 … leg-12 … leg+12" — an older
      // snapshot applied after the invite reply closed the fresh leg.
      final hub = Hub();
      final a = phoneFor(hub, 1);
      await a.start(initial: hub.hostStart(1, [2, 3]));
      final b = phoneFor(hub, 2, answer: 9001);
      await b.start();
      await settle();
      final gate = hub.snapGate[1] = Completer<void>();
      unawaited(a.refresh()); // served now (no leg with 3 yet), delivered late
      await settle();
      final c = phoneFor(hub, 3, answer: 9002);
      await c.start(); // joins -> leg A-C
      await settle();
      await a.invite([5]); // its reply (newer) opens A-C
      await settle();
      final ac = a.legIds.firstWhere((l) => a.legPeer(l) == 3);
      gate.complete();
      await settle();
      expect(a.log, isNot(contains('leg-$ac')), reason: a.log.join('\n'));
      expect(a.log.any((l) => l.startsWith('stale snapshot')), isTrue);
      expect(a.legConnected(ac), isTrue);
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });

    test('the server ends a leg while both are still in the call -> a fresh '
        'leg soon (not after the 10 s repair wait)', () async {
      final (hub, a, b, c) = await threeInCall();
      final ab = a.legIds.firstWhere((l) => a.legPeer(l) == 2);
      hub.ended.add(ab);
      hub.emit(1, 'call.state', {'call_id': ab, 'phase': 'ended'});
      hub.emit(2, 'call.state', {'call_id': ab, 'phase': 'ended'});
      await settle();
      await Future<void>.delayed(const Duration(milliseconds: 80));
      await settle();
      expect(a.log.contains('repair quick') || b.log.contains('repair quick'),
          isTrue, reason: '${a.log.join('\n')}\n--\n${b.log.join('\n')}');
      final nab = a.legIds.where((l) => a.legPeer(l) == 2).toList();
      expect(nab, hasLength(1));
      expect(nab.single, isNot(ab));
      expect(a.legConnected(nab.single), isTrue);
      expect(b.legConnected(nab.single), isTrue);
      await proveAll(hub, [a, b, c]);
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });

    test('a leg stuck "disconnected" recovers fast (no 30 s wait for '
        '"failed")', () async {
      final (hub, a, b, c) = await threeInCall();
      final ab = a.legIds.firstWhere((l) => a.legPeer(l) == 2);
      hub.medias[2]!.link(ab, MediaLinkState.disconnected);
      await settle();
      expect(b.log, contains('recover $ab'));
      expect(a.log, contains('offer $ab g=2'));
      expect(b.legConnected(ab), isTrue);
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });

    test('weak connection: 16 % audio loss from one person -> that tile '
        'says so; the others stay fine', () async {
      final (hub, a, b, c) = await threeInCall();
      hub.lossyFrom.add(2);
      for (var i = 0; i < 4; i++) {
        hub.clock.tick();
        await a.sampleStatsNow();
      }
      expect(a.tiles.firstWhere((t) => t.userId == 2).weak, isTrue);
      expect(a.tiles.firstWhere((t) => t.userId == 3).weak, isFalse);
      hub.lossyFrom.clear();
      for (var i = 0; i < 4; i++) {
        hub.clock.tick();
        await a.sampleStatsNow();
      }
      expect(a.tiles.firstWhere((t) => t.userId == 2).weak, isFalse);
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });

    test('active speaker = the loudest unmuted person', () async {
      final (hub, a, b, c) = await threeInCall();
      hub.medias[1]!.levels[2] = 0.4;
      hub.medias[1]!.levels[3] = 0.1;
      hub.clock.tick();
      await a.sampleStatsNow();
      expect(a.activeSpeakerId, 2);
      await b.toggleMute();
      hub.clock.tick();
      await a.sampleStatsNow();
      expect(a.activeSpeakerId, 3);
      expect(hub.muted[2], isTrue);
      for (final p in [a, b, c]) {
        p.dispose();
      }
    });

    test('low data: 5+ people on mobile data start camera-off', () async {
      final hub = Hub(kind: 'video');
      final a = phoneFor(hub, 1, video: true, mobile: true);
      await a.start(initial: hub.hostStart(1, [2, 3, 4, 5]));
      expect(a.isVideo, isTrue);
      expect(a.cameraOn, isFalse);
      expect(hub.camera[1], isFalse);
      expect(a.videoKbps, 80);
      final hub2 = Hub(kind: 'video');
      final b = phoneFor(hub2, 1, video: true, mobile: false);
      await b.start(initial: hub2.hostStart(1, [2, 3, 4, 5]));
      expect(b.cameraOn, isTrue);
      a.dispose();
      b.dispose();
    });
  });
}

/// speed-slow3: the first 'answer' this phone sends fails (network flap).
class _FailFirstAnswer extends FakeGroupSignaling {
  _FailFirstAnswer(super.hub, super.uid);
  int failed = 0;

  @override
  Future<void> signal(int legId, String kind, Map<String, dynamic> data) async {
    if (kind == 'answer' && failed == 0) {
      failed++;
      throw StateError('network flap');
    }
    return super.signal(legId, kind, data);
  }
}

/// speed-slow3: the first backlog read fails (network switch).
class _FailFirstBacklog extends FakeGroupSignaling {
  _FailFirstBacklog(super.hub, super.uid);
  int backlogCalls = 0;

  @override
  Future<List<Map<String, dynamic>>> backlog(int legId) async {
    backlogCalls++;
    if (backlogCalls == 1) throw StateError('network switched');
    return super.backlog(legId);
  }
}
