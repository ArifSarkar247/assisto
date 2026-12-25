// cctvdirect (row 60, P2 #14): the Hikvision / Dahua DIRECT engine against
// a fake recorder on 127.0.0.1 (test/cctvdirect_fakes.dart): identity,
// channels, main/sub RTSP URLs, snapshot, the honest error codes (wrong
// password, locked, old firmware, API off, not on this Wi-Fi, offline),
// LAN discovery (SADP fake responder, HTTP fingerprint, merge) and the
// password-stays-on-the-phone rules. No screen: the screens wait for the
// owner's yes (owner_actions/mockups 03_cctv_direct_*).
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/cashguard/guard_box_net.dart' show DiscoveredCamera;
import 'package:assisto/cctvdirect/direct_discovery.dart';
import 'package:assisto/cctvdirect/direct_engine.dart';
import 'package:assisto/cctvdirect/direct_vault.dart';
import 'package:assisto/ipcam/lan_grid_logic.dart';

import 'cctvdirect_fakes.dart';

Future<List<String>> _sameLan() async => ['127.0.0.5'];
Future<List<String>> _otherLan() async => ['192.168.1.20'];

Future<DirectFailure> _fails(Future<Object?> f) async {
  try {
    await f;
  } on DirectFailure catch (e) {
    return e;
  }
  fail('expected a DirectFailure');
}

class _MapBox implements SecretBox {
  final m = <String, String>{};
  @override
  Future<String?> read(String key) async => m[key];
  @override
  Future<void> write(String key, String value) async => m[key] = value;
  @override
  Future<void> delete(String key) async => m.remove(key);
}

void main() {
  group('Hikvision ISAPI', () {
    late FakeRecorder dev;
    setUp(() async => dev = await FakeRecorder('hikvision', nvr: true, channels: 4).start());
    tearDown(() => dev.stop());

    test('connect: identity, RTSP port, channels with sub + online, URLs, snapshot', () async {
      dev.rtspPort = 10554;
      final s = await DirectSession.connect(dev.host, 'admin', 'Secret#123', localIps: _sameLan);
      expect(s, isA<HikSession>());
      expect(s.info.brand, 'hikvision');
      expect(s.info.model, 'DS-7604NI-K1');
      expect(s.info.name, 'Shop & Home');
      expect(s.info.kind, 'NVR');
      expect(s.info.serial, 'DS-7604NI-K10420201234');
      expect(s.info.rtspPort, 10554);

      final ch = await s.channels();
      expect(ch.map((c) => c.no), [1, 2, 3, 4]);
      expect(ch.first.name, 'Camera 01');
      expect(ch[1].hasSub, isFalse); // its 102 stream is disabled
      expect(ch[2].online, isFalse); // NVR says camera 3 is offline
      expect(ch[0].online, isTrue);

      final st = streamsFor(s.info, ch[0], 'admin', 'Secret#123');
      expect(st.main, 'rtsp://admin:Secret%23123@127.0.0.1:10554/Streaming/Channels/101');
      expect(st.sub, 'rtsp://admin:Secret%23123@127.0.0.1:10554/Streaming/Channels/102');
      final noSub = streamsFor(s.info, ch[1], 'admin', 'Secret#123');
      expect(noSub.sub, noSub.main);
      expect(st.toString(), isNot(contains('Secret')));
      expect(st.redactedMain, contains('***'));

      final jpg = await s.snapshot(1);
      expect(jpg.sublist(0, 2), [0xff, 0xd8]);
      expect(dev.requests, contains('GET /ISAPI/Streaming/channels/101/picture'));
      final sub = await s.snapshot(2, sub: true);
      expect(sub.length, FakeRecorder.jpeg.length);
      expect((await _fails(s.snapshot(4))).code, DirectError.snapshotFailed);
      s.close();

      // the password never travels: Digest only
      final wire = [...dev.requests, ...dev.rawHeaders, ...dev.bodies].join('\n');
      expect(wire, isNot(contains('Secret#123')));
      expect(wire, isNot(contains(base64Encode(utf8.encode('admin:Secret#123')))));
    });

    test('wrong password -> wrongPassword with tries left, then accountLocked', () async {
      dev.lockAfter = 3;
      final e1 = await _fails(DirectSession.connect(dev.host, 'admin', 'nope', localIps: _sameLan));
      expect(e1.code, DirectError.wrongPassword);
      expect(e1.attemptsLeft, 2);
      // exactly one wrong try per connect (each try counts to the lock)
      expect(dev.requests.where((r) => r.contains('deviceInfo')).length, 2);
      await _fails(DirectSession.connect(dev.host, 'admin', 'nope', localIps: _sameLan));
      final e3 = await _fails(DirectSession.connect(dev.host, 'admin', 'nope', localIps: _sameLan));
      expect(e3.code, DirectError.accountLocked);
      expect(e3.retryAfter, 1800);
      // the right password while locked is still "locked", not "wrong"
      final e4 = await _fails(DirectSession.connect(dev.host, 'admin', 'Secret#123', localIps: _sameLan));
      expect(e4.code, DirectError.accountLocked);
      expect(e4.toString(), isNot(contains('Secret')));
    });

    test('old firmware (no ISAPI) -> unsupportedFirmware; API off -> apiDisabled', () async {
      dev.oldFirmware = true;
      expect((await _fails(DirectSession.connect(dev.host, 'admin', 'Secret#123', localIps: _sameLan))).code,
          DirectError.unsupportedFirmware);
      dev.oldFirmware = false;
      dev.apiOff = true;
      expect((await _fails(DirectSession.connect(dev.host, 'admin', 'Secret#123', localIps: _sameLan))).code,
          DirectError.apiDisabled);
    });

    test('an expired nonce after a good login is re-answered, not reported as wrong password', () async {
      dev.expireNonceAfter = 2;
      final s = await DirectSession.connect(dev.host, 'admin', 'Secret#123', localIps: _sameLan);
      for (var i = 0; i < 4; i++) {
        expect((await s.channels()).length, 4);
      }
      s.close();
    });

    test('alarm push points the recorder at our camera webhook', () async {
      final s = await DirectSession.connect(dev.host, 'admin', 'Secret#123', localIps: _sameLan);
      await s.setAlarmPush(Uri.parse('https://lifeassisto.com/api/v1/shop/hook/hikvision/tok123'));
      final i = dev.requests.indexOf('PUT /ISAPI/Event/notification/httpHosts/1');
      expect(i, greaterThanOrEqualTo(0));
      final xml = dev.bodies.lastWhere((b) => b.contains('HttpHostNotification'));
      expect(xml, contains('<url>/api/v1/shop/hook/hikvision/tok123</url>'));
      expect(xml, contains('<protocolType>HTTPS</protocolType>'));
      expect(xml, contains('<hostName>lifeassisto.com</hostName><portNo>443</portNo>'));
      expect(xml, isNot(contains('Secret')));
      s.close();
    });
  });

  group('Dahua HTTP API', () {
    late FakeRecorder dev;
    setUp(() async => dev = await FakeRecorder('dahua', channels: 4).start());
    tearDown(() => dev.stop());

    test('connect (auto brand): info, RTSP port, channels, URLs, snapshot', () async {
      dev.rtspPort = 8554;
      final s = await DirectSession.connect(dev.host, 'admin', 'Secret#123', localIps: _sameLan);
      expect(s, isA<DahuaSession>());
      expect(s.info.model, 'DH-XVR5104HS-I3');
      expect(s.info.kind, 'DVR');
      expect(s.info.serial, '6J0ABCDPAZ12345');
      expect(s.info.firmware, startsWith('4.001'));
      expect(s.info.name, 'Dokan XVR');
      expect(s.info.rtspPort, 8554);
      final ch = await s.channels();
      expect(ch.map((c) => c.no), [1, 2, 3, 4]); // config index 0 = channel 1
      expect(ch.first.name, 'CAM 1');
      expect(ch[1].hasSub, isFalse);
      final st = streamsFor(s.info, ch[0], 'admin', 'Secret#123');
      expect(st.main, 'rtsp://admin:Secret%23123@127.0.0.1:8554/cam/realmonitor?channel=1&subtype=0');
      expect(st.sub, 'rtsp://admin:Secret%23123@127.0.0.1:8554/cam/realmonitor?channel=1&subtype=1');
      expect((await s.snapshot(1)).sublist(0, 2), [0xff, 0xd8]);
      expect((await _fails(s.snapshot(9))).code, DirectError.snapshotFailed);
      expect((await _fails(s.setAlarmPush(Uri.parse('https://x/y')))).code, DirectError.notSupported);
      s.close();
      final wire = [...dev.requests, ...dev.rawHeaders, ...dev.bodies].join('\n');
      expect(wire, isNot(contains('Secret#123')));
    });

    test('wrong password then locked', () async {
      dev.lockAfter = 2;
      final e1 = await _fails(DirectSession.connect(dev.host, 'admin', 'x', brand: 'dahua', localIps: _sameLan));
      expect(e1.code, DirectError.wrongPassword);
      final e2 = await _fails(DirectSession.connect(dev.host, 'admin', 'x', brand: 'dahua', localIps: _sameLan));
      expect(e2.code, DirectError.accountLocked);
    });

    test('old firmware when we know it is a Dahua -> unsupportedFirmware', () async {
      dev.oldFirmware = true;
      expect((await _fails(DirectSession.connect(dev.host, 'admin', 'Secret#123', brand: 'dahua', localIps: _sameLan))).code,
          DirectError.unsupportedFirmware);
      // auto brand: nothing we know answers -> honest "not a Hik/Dahua"
      expect((await _fails(DirectSession.connect(dev.host, 'admin', 'Secret#123', localIps: _sameLan))).code,
          DirectError.notHikDahua);
    });
  });

  group('network', () {
    test('nothing listening: other Wi-Fi -> notOnThisWifi; same Wi-Fi -> deviceOffline', () async {
      final s = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
      final port = s.port;
      await s.close(); // a port nobody listens on
      expect((await _fails(DirectSession.connect('127.0.0.1:$port', 'admin', 'p', localIps: _otherLan))).code,
          DirectError.notOnThisWifi);
      expect((await _fails(DirectSession.connect('127.0.0.1:$port', 'admin', 'p', localIps: _sameLan))).code,
          DirectError.deviceOffline);
      expect((await _fails(DirectSession.connect('127.0.0.1:$port', 'admin', 'p', localIps: () async => []))).code,
          DirectError.notOnThisWifi);
    });

    test('sameSubnet / isPrivateIpv4', () {
      expect(sameSubnet('192.168.1.64', ['192.168.1.20']), isTrue);
      expect(sameSubnet('192.168.1.64:8080', ['192.168.1.20']), isTrue);
      expect(sameSubnet('192.168.0.64', ['192.168.1.20']), isFalse);
      expect(sameSubnet('dvr.local', ['192.168.1.20']), isTrue);
      expect(isPrivateIpv4('10.0.0.3'), isTrue);
      expect(isPrivateIpv4('172.20.1.1'), isTrue);
      expect(isPrivateIpv4('100.64.1.1'), isFalse);
    });

    test('error mapping table', () {
      DirectReply r(int s, String b) => DirectReply(s, const {}, Uint8List.fromList(utf8.encode(b)));
      expect(mapFailure('hikvision', r(401, '<userCheck><retryLoginTime>4</retryLoginTime></userCheck>')).attemptsLeft, 4);
      expect(mapFailure('hikvision', r(401, '<lockStatus>unlock</lockStatus>')).code, DirectError.wrongPassword);
      expect(mapFailure('hikvision', r(403, '<subStatusCode>userLocked</subStatusCode>')).code, DirectError.accountLocked);
      expect(mapFailure('hikvision', r(403, '')).code, DirectError.apiDisabled);
      expect(mapFailure('hikvision', r(404, '')).code, DirectError.unsupportedFirmware);
      expect(mapFailure('hikvision', r(400, '<statusString>Invalid Operation</statusString>')).code,
          DirectError.unsupportedFirmware);
      expect(mapFailure('dahua', r(401, 'Error\r\nUser is locked')).code, DirectError.accountLocked);
      expect(mapFailure('dahua', r(500, 'x')).code, DirectError.badReply);
    });
  });

  group('parsers', () {
    test('Hikvision analog DVR inputs fallback + online map', () {
      final v = parseHikVideoInputs('<VideoInputChannelList><VideoInputChannel><id>1</id><name>Gate</name>'
          '</VideoInputChannel><VideoInputChannel><id>2</id><name>Cash</name></VideoInputChannel></VideoInputChannelList>');
      expect(v.map((c) => '${c.no}:${c.name}'), ['1:Gate', '2:Cash']);
      expect(parseHikRtspPort('<AdminAccessProtocolList/>'), 554);
    });

    test('Dahua channel count fallback when ChannelTitle is missing', () {
      expect(parseDahuaChannels('', fallbackCount: 8).length, 8);
      expect(parseDahuaChannels('').isEmpty, isTrue);
    });

    test('channels feed the existing Wi-Fi live grid (main | sub per line)', () {
      const info = DirectDeviceInfo(brand: 'hikvision', host: '192.168.1.64');
      final g = toLanGrid(info, const [DirectChannel(1, 'A'), DirectChannel(3, 'C')], 'admin', 'pw');
      final cams = g.cams();
      expect(cams.length, 2);
      expect(cams[1].main, 'rtsp://admin:pw@192.168.1.64/Streaming/Channels/301');
      expect(cams[1].sub, 'rtsp://admin:pw@192.168.1.64/Streaming/Channels/302');
      expect(g.brand, 'rtsp');
      expect(LanGridConfig.fromJson(jsonEncode(g.toJson()))!.cams().length, 2);
    });

    test('ISAPI httpHost XML for an HTTP hook with a port', () {
      final x = HikSession.httpHostXml(Uri.parse('http://10.0.0.2:8700/api/v1/shop/hook/hikvision/t'), slot: 2);
      expect(x, contains('<id>2</id>'));
      expect(x, contains('<protocolType>HTTP</protocolType>'));
      expect(x, contains('<portNo>8700</portNo>'));
    });
  });

  group('discovery', () {
    test('SADP: inquiry is answered by a fake recorder', () async {
      final fake = await RawDatagramSocket.bind(InternetAddress.loopbackIPv4, 0);
      String? probe;
      fake.listen((ev) {
        if (ev != RawSocketEvent.read) return;
        final d = fake.receive();
        if (d == null) return;
        probe = utf8.decode(d.data);
        fake.send(
            utf8.encode('<?xml version="1.0" encoding="UTF-8"?><ProbeMatch><Uuid>X</Uuid><Types>inquiry</Types>'
                '<DeviceType>139281</DeviceType><DeviceDescription>DS-7104HGHI-F1</DeviceDescription>'
                '<DeviceSN>DS-7104HGHI-F10120190101CCWR123</DeviceSN><CommandPort>8000</CommandPort>'
                '<HttpPort>8080</HttpPort><IPv4Address>192.168.1.64</IPv4Address><Activated>false</Activated></ProbeMatch>'),
            d.address,
            d.port);
      });
      final found = await discoverSadp(
          target: InternetAddress.loopbackIPv4, port: fake.port, wait: const Duration(milliseconds: 400), listenGroup: false);
      fake.close();
      expect(probe, contains('<Types>inquiry</Types>'));
      expect(found.length, 1);
      expect(found.first.host, '192.168.1.64:8080');
      expect(found.first.brand, 'hikvision');
      expect(found.first.model, 'DS-7104HGHI-F1');
      expect(found.first.activated, isFalse);
      expect(activationProblem(found.first)?.code, DirectError.notActivated);
    });

    test('HTTP fingerprint tells Hikvision from Dahua without a password', () async {
      final hik = await FakeRecorder('hikvision').start();
      final dah = await FakeRecorder('dahua').start();
      try {
        expect((await probeHttp(hik.host))?.brand, 'hikvision');
        expect((await probeHttp(dah.host))?.brand, 'dahua');
        // no Authorization header was ever sent
        expect([...hik.rawHeaders, ...dah.rawHeaders].join(), isNot(contains('authorization')));
      } finally {
        await hik.stop();
        await dah.stop();
      }
      expect(fingerprint('/', 200, const {}, '<html>router</html>'), '');
    });

    test('sweep checks only open hosts, bounded parallel', () async {
      final hosts = subnetHosts('192.168.1.20');
      expect(hosts.length, 253);
      expect(hosts, isNot(contains('192.168.1.20')));
      var probed = 0;
      final f = await sweepHttp(hosts,
          parallel: 8,
          open: (h) async => h.endsWith('.64') || h.endsWith('.108'),
          probe: (h) async {
            probed++;
            return h.endsWith('.64') ? FoundDevice(h, brand: 'dahua', via: 'http') : null;
          });
      expect(probed, 2);
      expect(f.single.host, '192.168.1.64');
    });

    test('scanLan merges ONVIF + SADP + sweep by IP; no Wi-Fi -> notOnThisWifi', () async {
      final r = await scanLan(
        sweep: true,
        localIps: () async => ['192.168.1.20'],
        onvif: () async => const [
          DiscoveredCamera('192.168.1.64', 'http://192.168.1.64/onvif/device_service', 'HIKVISION DS-7104'),
          DiscoveredCamera('192.168.1.90', 'http://192.168.1.90/onvif/device_service', 'Generic cam'),
          DiscoveredCamera('10.8.0.4', 'http://10.8.0.4/onvif/device_service', 'VPN echo'),
        ],
        sadp: () async => const [FoundDevice('192.168.1.64:8080', brand: 'hikvision', serial: 'SN1', via: 'sadp')],
        httpSweep: (_) async => const [FoundDevice('192.168.1.108', brand: 'dahua', via: 'http')],
      );
      expect(r.error, isNull);
      expect(r.devices.map((d) => d.host), ['192.168.1.64:8080', '192.168.1.108', '192.168.1.90']);
      expect(r.devices.first.via, 'onvif+sadp');
      expect(r.devices.first.serial, 'SN1');
      expect(r.devices[2].brand, '');
      final none = await scanLan(localIps: () async => const []);
      expect(none.error, DirectError.notOnThisWifi);
    });
  });

  group('vault: the password stays on the phone', () {
    test('save / load / replace / remove; public shape has no secrets', () async {
      final box = _MapBox();
      final v = DirectVault(box: box);
      const info = DirectDeviceInfo(brand: 'dahua', host: '192.168.1.108', serial: 'SN9', model: 'XVR', kind: 'DVR');
      await v.save(const DirectLogin(info, 'admin', 'Pw!1', [DirectChannel(1, 'Gate'), DirectChannel(2, 'Cash', hasSub: false)]));
      var all = await v.all();
      expect(all.single.pass, 'Pw!1');
      expect(all.single.chosen[1].hasSub, isFalse);
      expect(all.single.streams().first.main, contains('channel=1&subtype=0'));
      await v.save(const DirectLogin(info, 'admin', 'Pw!2', [DirectChannel(1, 'Gate')]));
      all = await v.all();
      expect(all.length, 1);
      expect(all.single.pass, 'Pw!2');

      final pub = jsonEncode(all.single.publicJson());
      for (final secret in ['Pw!2', 'admin', '192.168.1.108', 'SN9', 'rtsp']) {
        expect(pub, isNot(contains(secret)));
      }
      expect(all.single.toString(), isNot(contains('Pw!2')));
      expect(jsonEncode(all.single.info.toJson()), isNot(contains('Pw!2')));

      await v.remove('SN9');
      expect(await v.all(), isEmpty);
      expect(box.m, isEmpty);
    });

    test('a corrupt store reads as empty, never throws', () async {
      final box = _MapBox()..m[DirectVault.key] = '{not json';
      expect(await DirectVault(box: box).all(), isEmpty);
    });

    test('the engine files never call our server or print', () {
      for (final f in ['direct_engine.dart', 'direct_discovery.dart', 'direct_vault.dart']) {
        final src = File('lib/cctvdirect/$f').readAsStringSync();
        expect(src, isNot(contains('AppConfig')), reason: f);
        expect(src, isNot(contains('api.dart')), reason: f);
        expect(RegExp(r'(?<![A-Za-z])print\(').hasMatch(src), isFalse, reason: f);
        expect(src, isNot(contains('debugPrint')), reason: f);
        expect(src, isNot(contains('crash_report')), reason: f);
      }
    });
  });
}
