// netswitch — SOS and other safety requests across a network switch
// (e2e9b_offline_sos_retry run 51688951212: an SOS POST hung 75 s right as
// the phone moved mobile data -> Wi-Fi). A safety request caught in flight
// by a new default network is sent again AT ONCE on a fresh connection, with
// the SAME press id — the family is rung once, never twice.
import 'dart:async';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:assisto/api.dart';
import 'package:assisto/family_alerts_api.dart';
import 'package:assisto/family_sos/sos_retry.dart';
import 'package:assisto/offline/net_status.dart';
import 'package:assisto/offline/net_switch.dart';
import 'package:assisto/widgets/journey_api.dart';

/// A tiny "server": every POST is recorded; SOS presses are de-duplicated by
/// client_id exactly like core/family_alerts.sos.
class _Server {
  final posts = <(String, Map<String, dynamic>)>[];
  final rung = <String>{};
  int duplicates = 0;

  Map<String, dynamic> handle(String path, Map<String, dynamic> body) {
    posts.add((path, Map.of(body)));
    if (path == '/family/sos' || path == '/journey/sos') {
      final id = '${body['client_id']}';
      if (!rung.add(id)) {
        duplicates++;
        return {'recipients': 2, 'duplicate': 2};
      }
      return {'recipients': 2, 'sent': 2};
    }
    return {'ok': true};
  }
}

/// [script] decides per call: null = answer now; a Completer = hang until it
/// completes; an Object = throw it.
class _Api extends ApiClient {
  _Api(this.server);
  final _Server server;
  final List<Object? Function(int n)> script = [];
  final sent = <Map<String, dynamic>>[]; // every try, as it leaves the phone
  int calls = 0;

  @override
  Future<Map<String, dynamic>> postJson(String path,
      [Map<String, dynamic> body = const {}]) async {
    final n = calls++;
    sent.add(Map.of(body));
    final s = n < script.length ? script[n](n) : null;
    if (s is Completer<void>) {
      await s.future; // the old network: the answer comes late (or never)
      return server.handle(path, body);
    }
    if (s != null) throw s;
    return server.handle(path, body);
  }
}

Future<void> _spin([int ms = 10]) =>
    Future<void>.delayed(Duration(milliseconds: ms));

void main() {
  setUp(() {
    NetSwitch.instance.debugReset();
    NetStatus.instance.resetForTest();
    SosRetry.stop();
  });

  group('SOS caught in flight by a network switch', () {
    test('a new network re-sends the SOS at once with the SAME press id; '
        'the old try arriving late is a duplicate, never a second ring',
        () async {
      final server = _Server();
      final api = _Api(server);
      final stuck = Completer<void>();
      api.script.add((_) => stuck); // try 1: on the dying mobile network
      final res = api.familySos(source: 'emergency', clientId: 'press-1');
      await _spin();
      expect(api.calls, 1);
      NetSwitch.instance.report('wifi'); // Wi-Fi is the default now
      final r = await res.timeout(const Duration(seconds: 2));
      expect(r['sent'], 2, reason: 'answered by the fresh try');
      expect(api.calls, 2);
      expect(api.sent.map((b) => b['client_id']).toList(), ['press-1', 'press-1']);
      stuck.complete(); // the old try finally reaches the server
      await _spin();
      expect(server.rung, {'press-1'});
      expect(server.duplicates, 1, reason: 'the late try is a duplicate');
    });

    test('Safe Journey SOS carries ONE client id across its tries', () async {
      final server = _Server();
      final api = _Api(server);
      final stuck = Completer<void>();
      api.script.add((_) => stuck);
      final res = api.journeySos(journeyId: 7, lat: 23.7, lng: 90.4);
      await _spin();
      NetSwitch.instance.report('cellular');
      await res.timeout(const Duration(seconds: 2));
      final ids = api.sent.map((b) => b['client_id']).toList();
      expect(ids, hasLength(2));
      expect(ids[0], isNotNull);
      expect(ids[0], ids[1]);
      stuck.complete();
      await _spin();
      expect(server.rung, hasLength(1));
    });

    test('an HTTP answer (a refusal) is final: never retried', () async {
      final api = _Api(_Server());
      api.script.add((_) => ApiException('blocked', 403));
      await expectLater(api.familySosResolve(), throwsA(isA<ApiException>()));
      expect(api.calls, 1);
    });

    test('no network on the SAME network: the caller\'s offline path at '
        'once (no hammering); failed but a new network came: sent again',
        () async {
      final api = _Api(_Server());
      api.script.add((_) => const SocketException('Network is unreachable'));
      await expectLater(api.familySos(source: 's', clientId: 'p2'),
          throwsA(isA<SocketException>()));
      expect(api.calls, 1);

      final api2 = _Api(_Server());
      api2.script.add((n) {
        NetSwitch.instance.report('wifi'); // the switch lands mid-try
        return http.ClientException('Connection reset by peer');
      });
      final r = await api2.familySos(source: 's', clientId: 'p3');
      expect(r['sent'], 2);
      expect(api2.calls, 2);
    });

    test('a try with no answer in time drops the pools and goes again; '
        'bounded', () async {
      final pools = <int>[];
      final c = NetWatchClient(
          http.Client(), fresh: () { pools.add(1); return http.Client(); });
      var n = 0;
      final f = safetyRetry(() {
        n++;
        return Completer<int>().future; // never answers
      }, perTry: const Duration(milliseconds: 30), tries: 3);
      await expectLater(f, throwsA(isA<TimeoutException>()));
      expect(n, 3);
      expect(c.resets, greaterThanOrEqualTo(3));
      expect(pools.length, c.resets);
    });
  });

  group('the app-wide network watcher', () {
    test('a new network drops every app pool and moves the epoch; '
        '"lost" drops the pools only', () {
      final c = NetWatchClient(http.Client(), fresh: http.Client.new);
      final e0 = NetSwitch.instance.epoch;
      NetSwitch.instance.report('lost');
      expect(c.resets, 1);
      expect(NetSwitch.instance.epoch, e0);
      NetSwitch.instance.report('wifi');
      expect(c.resets, 2);
      expect(NetSwitch.instance.epoch, e0 + 1);
      expect(NetSwitch.instance.lastKind, 'wifi');
    });

    test('attach listens to the platform events for the life of the app',
        () async {
      final src = StreamController<String>.broadcast();
      NetSwitch.instance.attach(src.stream);
      final seen = <String>[];
      final sub = NetSwitch.instance.changes.listen(seen.add);
      src.add('cellular');
      src.add('lost');
      src.add('wifi');
      await _spin();
      expect(seen, ['cellular', 'wifi']);
      await sub.cancel();
      await src.close();
    });
  });

  group('SosRetry (the offline SOS that keeps trying)', () {
    test('a new network sends the pending SOS now, not at the next 15 s '
        'tick — same press id, delivered once', () async {
      final server = _Server();
      var offline = true;
      Map<String, dynamic>? sent;
      SosRetry.start(
        clientId: 'press-9',
        every: const Duration(hours: 1),
        send: () async {
          if (offline) throw const SocketException('no network');
          return server.handle('/family/sos', {'client_id': 'press-9'});
        },
        onSent: (r) => sent = r,
      );
      expect(SosRetry.trying.value, isTrue);
      offline = false;
      NetSwitch.instance.report('wifi'); // airplane mode off
      await Future<void>.delayed(
          SosRetry.afterNetwork + const Duration(milliseconds: 100));
      expect(sent, isNotNull, reason: 'not sent within moments of the network');
      expect(server.rung, {'press-9'});
      expect(SosRetry.trying.value, isFalse);
      // a second network event after delivery sends nothing more
      NetSwitch.instance.report('cellular');
      await Future<void>.delayed(
          SosRetry.afterNetwork + const Duration(milliseconds: 100));
      expect(server.posts, hasLength(1));
    });
  });
}
