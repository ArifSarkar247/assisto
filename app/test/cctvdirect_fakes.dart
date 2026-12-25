// cctvdirect (row 60): a FAKE Hikvision ISAPI / Dahua HTTP-API recorder on
// 127.0.0.1 for the engine tests. It checks real RFC 7616 Digest answers
// (MD5, qop=auth) against its own password, keeps a lock-out counter like
// the real firmware, and records every request (to prove the password is
// never sent in clear). Answers are shaped after the vendors' public API
// documents (see lib/cctvdirect/direct_engine.dart); no vendor code.
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:crypto/crypto.dart' as c;

class FakeRecorder {
  final String brand; // 'hikvision' | 'dahua'
  final String user;
  final String pass;
  int channels;
  bool nvr;

  /// Old firmware: no ISAPI / magicBox page (404).
  bool oldFirmware = false;

  /// HTTP API switched off (403 on everything).
  bool apiOff = false;

  /// Wrong tries before the lock (Hikvision default 7; small for tests).
  int lockAfter = 3;
  int _wrong = 0;
  int rtspPort = 554;

  /// Expire the nonce after this many accepted answers (0 = never). The
  /// next answer gets a plain 401 with a NEW nonce (Hikvision behaviour).
  int expireNonceAfter = 0;
  int _accepted = 0;
  int _nonceN = 0;

  final requests = <String>[]; // "METHOD path?query"
  final rawHeaders = <String>[];
  final bodies = <String>[];
  late HttpServer _srv;

  FakeRecorder(this.brand, {this.user = 'admin', this.pass = 'Secret#123', this.channels = 4, this.nvr = false});

  String get host => '127.0.0.1:${_srv.port}';

  Future<FakeRecorder> start() async {
    _srv = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    _srv.listen(_handle);
    return this;
  }

  Future<void> stop() => _srv.close(force: true);

  String get _realm => brand == 'dahua' ? 'Login to 6J0ABCDPAZ12345' : 'DS-7604NI-K1';
  String _nonce() => 'n${_nonceN}abc';

  void _challenge(HttpResponse rs, {String body = ''}) {
    rs.statusCode = 401;
    rs.headers.set('WWW-Authenticate', 'Digest realm="$_realm", qop="auth", nonce="${_nonce()}", opaque="op1"');
    rs.write(body);
  }

  String _md5(String s) => c.md5.convert(utf8.encode(s)).toString();

  /// null = no Authorization; true/false = the digest answer checks out.
  bool? _authOk(HttpRequest rq) {
    final a = rq.headers.value('authorization');
    if (a == null) return null;
    if (!a.startsWith('Digest ')) return false;
    final p = <String, String>{};
    for (final m in RegExp(r'(\w+)=(?:"([^"]*)"|([^,\s]+))').allMatches(a)) {
      p[m.group(1)!] = m.group(2) ?? m.group(3) ?? '';
    }
    if (p['nonce'] != _nonce()) return false;
    final ha1 = _md5('${p['username']}:$_realm:$pass');
    final ha2 = _md5('${rq.method}:${p['uri']}');
    final want = _md5('$ha1:${p['nonce']}:${p['nc']}:${p['cnonce']}:${p['qop']}:$ha2');
    return p['username'] == user && p['response'] == want;
  }

  Future<void> _handle(HttpRequest rq) async {
    final pq = rq.uri.hasQuery ? '${rq.uri.path}?${rq.uri.query}' : rq.uri.path;
    requests.add('${rq.method} $pq');
    rawHeaders.add(rq.headers.toString());
    bodies.add(await utf8.decodeStream(rq));
    final rs = rq.response;
    if (brand == 'hikvision') rs.headers.set('Server', 'App-webs/');
    try {
      if (apiOff) {
        rs.statusCode = 403;
        return;
      }
      final known = _route(rq.method, rq.uri) != null;
      if (!known) {
        rs.statusCode = 404;
        return;
      }
      final ok = _authOk(rq);
      if (ok == null) return _challenge(rs);
      if (_wrong >= lockAfter) {
        return _challenge(rs, body: brand == 'hikvision'
            ? '<userCheck><statusValue>401</statusValue><statusString>Unauthorized</statusString>'
                '<lockStatus>lock</lockStatus><unlockTime>1800</unlockTime></userCheck>'
            : 'Error\r\nUser is locked\r\n');
      }
      if (ok == false) {
        // a stale nonce is not a wrong password
        final a = rq.headers.value('authorization') ?? '';
        if (!a.contains('nonce="${_nonce()}"')) return _challenge(rs);
        _wrong++;
        if (_wrong >= lockAfter) {
          return _challenge(rs, body: brand == 'hikvision'
              ? '<userCheck><lockStatus>lock</lockStatus><unlockTime>1800</unlockTime></userCheck>'
              : 'Error\r\nUser is locked\r\n');
        }
        return _challenge(rs,
            body: brand == 'hikvision'
                ? '<userCheck><statusValue>401</statusValue><lockStatus>unlock</lockStatus>'
                    '<retryLoginTime>${lockAfter - _wrong}</retryLoginTime></userCheck>'
                : 'Error\r\nInvalid Authority!\r\n');
      }
      _accepted++;
      if (expireNonceAfter > 0 && _accepted % expireNonceAfter == 0) _nonceN++;
      final (status, type, body) = _route(rq.method, rq.uri)!();
      rs.statusCode = status;
      rs.headers.set('Content-Type', type);
      rs.add(body);
    } finally {
      await rs.close();
    }
  }

  static final jpeg = Uint8List.fromList([0xff, 0xd8, 0xff, 0xe0, 1, 2, 3, 0xff, 0xd9]);

  (int, String, List<int>) Function()? _route(String method, Uri u) {
    (int, String, List<int>) xml(String s) => (200, 'application/xml', utf8.encode(s));
    (int, String, List<int>) txt(String s) => (200, 'text/plain', utf8.encode(s));
    if (brand == 'hikvision') {
      if (oldFirmware) return null;
      switch (u.path) {
        case '/ISAPI/System/deviceInfo':
          return () => xml('<?xml version="1.0"?><DeviceInfo version="2.0" xmlns="http://www.isapi.org/ver20/XMLSchema">'
              '<deviceName>Shop &amp; Home</deviceName><model>DS-7604NI-K1</model>'
              '<serialNumber>DS-7604NI-K10420201234</serialNumber><firmwareVersion>V4.30.085</firmwareVersion>'
              '<firmwareReleasedDate>build 200828</firmwareReleasedDate><deviceType>${nvr ? 'NVR' : 'DVR'}</deviceType></DeviceInfo>');
        case '/ISAPI/Security/adminAccesses':
          return () => xml('<AdminAccessProtocolList><AdminAccessProtocol><id>1</id><enabled>true</enabled>'
              '<protocol>HTTP</protocol><portNo>80</portNo></AdminAccessProtocol><AdminAccessProtocol><id>4</id>'
              '<enabled>true</enabled><protocol>RTSP</protocol><portNo>$rtspPort</portNo></AdminAccessProtocol></AdminAccessProtocolList>');
        case '/ISAPI/Streaming/channels':
          return () => xml('<StreamingChannelList version="2.0">${[
                for (var ch = 1; ch <= channels; ch++) ...[
                  '<StreamingChannel><id>${ch}01</id><channelName>Camera ${ch.toString().padLeft(2, '0')}</channelName><enabled>true</enabled></StreamingChannel>',
                  '<StreamingChannel><id>${ch}02</id><channelName>Camera ${ch.toString().padLeft(2, '0')}</channelName><enabled>${ch != 2}</enabled></StreamingChannel>',
                ]
              ].join()}</StreamingChannelList>');
        case '/ISAPI/ContentMgmt/InputProxy/channels/status':
          return () => xml('<InputProxyChannelStatusList>${[
                for (var ch = 1; ch <= channels; ch++)
                  '<InputProxyChannelStatus><id>$ch</id><online>${ch != 3}</online></InputProxyChannelStatus>'
              ].join()}</InputProxyChannelStatusList>');
        case '/ISAPI/Event/notification/httpHosts/1':
          if (method != 'PUT') return null;
          return () => xml('<ResponseStatus><statusCode>1</statusCode><statusString>OK</statusString></ResponseStatus>');
      }
      final m = RegExp(r'^/ISAPI/Streaming/channels/(\d+)0([12])/picture$').firstMatch(u.path);
      if (m != null) {
        final ch = int.parse(m.group(1)!);
        return () => ch == 4 ? (500, 'text/plain', utf8.encode('no signal')) : (200, 'image/jpeg', jpeg);
      }
      return null;
    }
    // dahua
    if (oldFirmware) return null;
    final a = u.queryParameters['action'], n = u.queryParameters['name'];
    switch (u.path) {
      case '/cgi-bin/magicBox.cgi':
        return switch (a) {
          'getSystemInfo' => () => txt('appAutoStart=true\r\ndeviceType=DH-XVR5104HS-I3\r\nprocessor=ST3500\r\n'
              'serialNumber=6J0ABCDPAZ12345\r\nupdateSerial=XVR5104HS-I3\r\n'),
          'getSoftwareVersion' => () => txt('version=4.001.0000000.3.R,build:2022-03-11\r\n'),
          'getMachineName' => () => txt('name=Dokan XVR\r\n'),
          _ => null,
        };
      case '/cgi-bin/configManager.cgi':
        if (a != 'getConfig') return null;
        return switch (n) {
          'ChannelTitle' => () => txt([for (var i = 0; i < channels; i++) 'table.ChannelTitle[$i].Name=CAM ${i + 1}'].join('\r\n')),
          'Encode' => () => txt([
                for (var i = 0; i < channels; i++) 'table.Encode[$i].ExtraFormat[0].VideoEnable=${i != 1}'
              ].join('\r\n')),
          'RTSP' => () => txt('table.RTSP.Enable=true\r\ntable.RTSP.Port=$rtspPort\r\n'),
          _ => null,
        };
      case '/cgi-bin/snapshot.cgi':
        final ch = int.tryParse(u.queryParameters['channel'] ?? '') ?? 0;
        return () => ch >= 1 && ch <= channels ? (200, 'image/jpeg', jpeg) : (400, 'text/plain', utf8.encode('Error'));
    }
    return null;
  }
}
