// cctvdirect (row 60, P2 #14) — "Hikvision / Dahua direct": the INVISIBLE
// engine that talks to a DVR / NVR / IP camera on the home or shop Wi-Fi
// with NO cloud account (no Hik-Connect, no DMSS / Imou). Pure Dart
// (dart:io + package:http + package:crypto); no Flutter widgets. The screens
// (mockups 03_cctv_direct_scan / _channels / _result, owner yes 24 Dec) are
// direct_screens.dart; this file gives them data + honest error codes.
//
// PRIVACY: the DVR password lives only in this phone's secure storage
// (direct_vault.dart). It is used for HTTP Digest answers (the password
// itself never crosses the wire: RFC 7616) and inside the RTSP URLs handed
// to the on-phone player. No method here sends it to the Assisto server,
// and every toString / toJson / log helper leaves it out.
//
// Public protocol references (no vendor SDK code is used or copied):
//   * Hikvision ISAPI — "Hikvision ISAPI Core Protocol" / "Intelligent
//     Security API (General)" published by Hikvision for integrators:
//     GET /ISAPI/System/deviceInfo (DeviceInfo XML), GET
//     /ISAPI/Streaming/channels (StreamingChannelList; id = channel*100 +
//     stream, 01 = main, 02 = sub), GET /ISAPI/Streaming/channels/<id>/picture
//     (JPEG), GET /ISAPI/Security/adminAccesses (RTSP port), GET
//     /ISAPI/ContentMgmt/InputProxy/channels/status (NVR channel online),
//     PUT /ISAPI/Event/notification/httpHosts/<id> (alarm server / HTTP
//     listening), the <userCheck> lock answer (lockStatus / unlockTime /
//     retryLoginTime) and RTSP rtsp://host:554/Streaming/Channels/<id>.
//   * Dahua — "Dahua HTTP API for IPC & NVR/XVR" (HTTP API v2.x/3.x, public
//     integrator document): /cgi-bin/magicBox.cgi?action=getSystemInfo |
//     getSoftwareVersion | getMachineName (key=value text),
//     /cgi-bin/configManager.cgi?action=getConfig&name=ChannelTitle | Encode
//     | RTSP, /cgi-bin/devVideoInput.cgi?action=getCollect, /cgi-bin/
//     snapshot.cgi?channel=<n> (channel starts at 1) and RTSP
//     rtsp://host:554/cam/realmonitor?channel=<n>&subtype=0|1.
//   * HTTP Digest — RFC 7616 (MD5, qop=auth) via guard_box_net.digestHeader.
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import '../cashguard/guard_box_net.dart' show digestHeader;
import '../ipcam/ipcam_presets.dart' show brandUrls;
import '../ipcam/lan_grid_logic.dart' show LanGridConfig;
import '../ipcam/rtsp_client.dart' show RtspUrl;

// ------------------------------------------------------------------ errors
/// Error codes the future screen shows (each maps to one ARB line later).
enum DirectError {
  /// The DVR refused the user name / password ([DirectFailure.attemptsLeft]
  /// when the DVR says how many tries remain).
  wrongPassword,

  /// Too many wrong passwords: the DVR locked the account (or this phone's
  /// IP) for a while ([DirectFailure.retryAfter] when the DVR says).
  accountLocked,

  /// The DVR answers but its firmware has no ISAPI / HTTP API we can use
  /// (very old firmware, PSIA-only, or the page is missing).
  unsupportedFirmware,

  /// The DVR's HTTP API is switched off in its settings (Hikvision "Enable
  /// ISAPI" / Dahua "CGI" off) — the screen says where to turn it on.
  apiDisabled,

  /// The address is not on the Wi-Fi this phone is on (other network, or
  /// the phone is on mobile data).
  notOnThisWifi,

  /// Same Wi-Fi, but nothing answers at that address (DVR off / cable out /
  /// wrong IP / wrong HTTP port).
  deviceOffline,

  /// Something answered but it is not a Hikvision / Dahua recorder/camera.
  notHikDahua,

  /// A Hikvision device that was never activated (no password set yet) —
  /// it must be activated once with its own tool / screen first.
  notActivated,

  /// The DVR answered but lists no channel.
  noChannels,

  /// No picture from that channel (camera unplugged / no signal).
  snapshotFailed,

  /// The device does not support the asked action (e.g. Dahua alarm push).
  notSupported,

  /// An answer we could not read.
  badReply,
}

class DirectFailure implements Exception {
  final DirectError code;

  /// Seconds until the DVR unlocks the account (accountLocked), when known.
  final int? retryAfter;

  /// Password tries the DVR still allows (wrongPassword), when known.
  final int? attemptsLeft;

  /// Short technical detail for support (never holds the password).
  final String detail;
  const DirectFailure(this.code, {this.retryAfter, this.attemptsLeft, this.detail = ''});

  @override
  String toString() => 'DirectFailure(${code.name}'
      '${retryAfter == null ? '' : ', retryAfter=$retryAfter'}'
      '${attemptsLeft == null ? '' : ', attemptsLeft=$attemptsLeft'}'
      '${detail.isEmpty ? '' : ', $detail'})';
}

// ------------------------------------------------------------------ network
/// Is [host] (an IPv4, maybe with ":port") inside the /[prefix] of one of
/// [localIps]? Non-IPv4 hosts (names) are given the benefit of the doubt.
bool sameSubnet(String host, List<String> localIps, {int prefix = 24}) {
  final h = _ipv4(_hostOnly(host));
  if (h == null) return true;
  final mask = prefix == 0 ? 0 : (0xffffffff << (32 - prefix)) & 0xffffffff;
  for (final l in localIps) {
    final v = _ipv4(l);
    if (v != null && (v & mask) == (h & mask)) return true;
  }
  return false;
}

int? _ipv4(String s) {
  final p = s.split('.');
  if (p.length != 4) return null;
  var v = 0;
  for (final x in p) {
    final n = int.tryParse(x);
    if (n == null || n < 0 || n > 255) return null;
    v = (v << 8) | n;
  }
  return v;
}

String _hostOnly(String host) {
  final i = host.lastIndexOf(':');
  return i > 0 && int.tryParse(host.substring(i + 1)) != null ? host.substring(0, i) : host;
}

bool isPrivateIpv4(String ip) {
  final v = _ipv4(ip);
  if (v == null) return false;
  final a = v >> 24, b = (v >> 16) & 0xff;
  return a == 10 || (a == 172 && b >= 16 && b <= 31) || (a == 192 && b == 168);
}

/// This phone's private IPv4 addresses (Wi-Fi / hotspot). Empty = not on a
/// local network (mobile data only).
Future<List<String>> localIpv4s() async {
  try {
    final ifs = await NetworkInterface.list(type: InternetAddressType.IPv4, includeLoopback: false);
    return [
      for (final i in ifs)
        for (final a in i.addresses)
          if (isPrivateIpv4(a.address)) a.address
    ];
  } catch (_) {
    return const [];
  }
}

class DirectReply {
  final int status;
  final Map<String, String> headers;
  final Uint8List body;
  DirectReply(this.status, this.headers, this.body);
  String get text => utf8.decode(body, allowMalformed: true);
}

/// One HTTP session with one device, answering Basic / Digest challenges
/// (the Digest challenge is kept, so each later call costs one round trip).
/// Never throws anything but [DirectFailure].
class DirectHttp {
  final String host; // "192.168.1.64" or "192.168.1.64:8080"
  final String user;
  final String _pass;
  final http.Client _c;
  final Duration timeout;
  final Future<List<String>> Function() _localIps;
  String? _challenge;
  int _nc = 0;
  bool _authOk = false; // one answer was accepted in this session
  static const maxBytes = 4 * 1024 * 1024;

  DirectHttp(this.host, this.user, String pass,
      {http.Client? client, this.timeout = const Duration(seconds: 6), Future<List<String>> Function()? localIps})
      : _pass = pass,
        _c = client ?? http.Client(),
        _localIps = localIps ?? localIpv4s;

  Uri uri(String pathQuery) => Uri.parse('http://$host$pathQuery');

  Map<String, String> _auth(String method, Uri u) {
    final ch = _challenge;
    if (ch == null) return const {};
    if (ch.toLowerCase().startsWith('digest')) {
      _nc++;
      return {'Authorization': digestHeader(ch, method, u, user, _pass, nc: _nc)};
    }
    return {'Authorization': 'Basic ${base64Encode(utf8.encode('$user:$_pass'))}'};
  }

  /// A raw request; 401 is answered once (twice when the nonce went stale).
  /// Network problems become notOnThisWifi / deviceOffline.
  Future<DirectReply> send(String method, String pathQuery, {String? body, String contentType = 'application/xml'}) async {
    final u = uri(pathQuery);
    DirectReply? last;
    for (var attempt = 0; attempt < 3; attempt++) {
      final hadAuth = _challenge != null;
      try {
        final rq = http.Request(method, u)..headers.addAll(_auth(method, u));
        if (body != null) {
          rq.headers['Content-Type'] = contentType;
          rq.body = body;
        }
        final rs = await _c.send(rq).timeout(timeout);
        final bytes = BytesBuilder(copy: false);
        await for (final chunk in rs.stream.timeout(timeout)) {
          bytes.add(chunk);
          if (bytes.length > maxBytes) throw const DirectFailure(DirectError.badReply, detail: 'too_big');
        }
        last = DirectReply(rs.statusCode, rs.headers, bytes.takeBytes());
      } on DirectFailure {
        rethrow;
      } catch (e) {
        final local = await _localIps();
        if (local.isEmpty || !sameSubnet(host, local)) {
          throw const DirectFailure(DirectError.notOnThisWifi);
        }
        throw DirectFailure(DirectError.deviceOffline, detail: e is TimeoutException ? 'timeout' : 'no_answer');
      }
      if (last.status != 401) {
        if (hadAuth) _authOk = true;
        return last;
      }
      final ch = last.headers['www-authenticate'];
      if (ch == null || ch.isEmpty) return last;
      // A nonce the device expired: "stale=true" (RFC 7616), or — Hikvision
      // does this without the flag — a new nonce after the password already
      // worked in this session. Never retry a first refusal: each wrong try
      // counts towards the device's lock-out.
      final stale = RegExp(r'stale="?true', caseSensitive: false).hasMatch(ch) ||
          (_authOk && _nonce(ch) != _nonce(_challenge ?? ''));
      if (hadAuth && (!stale || attempt > 0)) return last; // refused: the caller maps it
      _challenge = ch;
      _nc = 0;
    }
    return last!;
  }

  static String _nonce(String ch) => RegExp(r'nonce="([^"]*)"').firstMatch(ch)?.group(1) ?? '';

  Future<DirectReply> get(String pathQuery) => send('GET', pathQuery);

  void close() => _c.close();

  @override
  String toString() => 'DirectHttp($host, $user)';
}

// ------------------------------------------------------------------ models
class DirectChannel {
  /// 1-based channel number (camera 1 = 1).
  final int no;
  final String name;
  final bool hasSub;

  /// false = the NVR says this IP camera is offline; null = unknown.
  final bool? online;
  const DirectChannel(this.no, this.name, {this.hasSub = true, this.online});

  Map<String, dynamic> toJson() => {'no': no, 'name': name, 'sub': hasSub, if (online != null) 'online': online};
}

/// What the device says about itself. Holds NO password.
class DirectDeviceInfo {
  final String brand; // 'hikvision' | 'dahua'
  final String host; // as dialled, maybe with :httpPort
  final String model;
  final String serial;
  final String firmware;
  final String name;

  /// 'DVR' | 'NVR' | 'IPC' | '' (unknown)
  final String kind;
  final int rtspPort;
  const DirectDeviceInfo({
    required this.brand,
    required this.host,
    this.model = '',
    this.serial = '',
    this.firmware = '',
    this.name = '',
    this.kind = '',
    this.rtspPort = 554,
  });

  DirectDeviceInfo withRtspPort(int p) => DirectDeviceInfo(
      brand: brand, host: host, model: model, serial: serial, firmware: firmware, name: name, kind: kind, rtspPort: p);

  /// Safe to show / store / log: no credentials.
  Map<String, dynamic> toJson() => {
        'brand': brand,
        'host': host,
        'model': model,
        'serial': serial,
        'firmware': firmware,
        'name': name,
        'kind': kind,
        'rtsp_port': rtspPort,
      };
}

/// Main + sub RTSP URL of one channel (credentials inside: for the on-phone
/// player only; use [redactedMain] / [redactedSub] anywhere else).
class DirectStreams {
  final String main;
  final String sub;
  const DirectStreams(this.main, this.sub);
  String get redactedMain => RtspUrl.parse(main)?.redacted ?? '';
  String get redactedSub => RtspUrl.parse(sub)?.redacted ?? '';
  @override
  String toString() => 'DirectStreams($redactedMain | $redactedSub)';
}

String _rtspHost(DirectDeviceInfo d) {
  final h = _hostOnly(d.host);
  return d.rtspPort == 554 ? h : '$h:${d.rtspPort}';
}

/// RTSP URLs of [ch] (presets: Hikvision /Streaming/Channels/<n>01|<n>02,
/// Dahua /cam/realmonitor?channel=<n>&subtype=0|1).
DirectStreams streamsFor(DirectDeviceInfo d, DirectChannel ch, String user, String pass) {
  final urls = brandUrls(d.brand, _rtspHost(d), user, pass, channel: ch.no); // [sub, main]
  final main = urls.last;
  return DirectStreams(main, ch.hasSub ? urls.first : main);
}

/// The existing Wi-Fi live grid (lan_grid_screen) plays these directly:
/// one "main | sub" line per chosen channel.
LanGridConfig toLanGrid(DirectDeviceInfo d, List<DirectChannel> chosen, String user, String pass) => LanGridConfig(
      brand: 'rtsp',
      lines: [
        for (final c in chosen.take(LanGridConfig.maxCams))
          () {
            final s = streamsFor(d, c, user, pass);
            return '${s.main} | ${s.sub}';
          }()
      ],
    );

// ------------------------------------------------------------------ xml/kv
String? _tag(String xml, String tag) {
  final m = RegExp('<(?:[A-Za-z0-9]+:)?$tag(?:\\s[^>]*)?>([^<]*)</(?:[A-Za-z0-9]+:)?$tag>').firstMatch(xml);
  return m?.group(1)?.trim();
}

Iterable<String> _blocks(String xml, String tag) => RegExp(
        '<(?:[A-Za-z0-9]+:)?$tag(?:\\s[^>]*)?>(.*?)</(?:[A-Za-z0-9]+:)?$tag>',
        dotAll: true)
    .allMatches(xml)
    .map((m) => m.group(1)!);

String _unesc(String s) =>
    s.replaceAll('&lt;', '<').replaceAll('&gt;', '>').replaceAll('&quot;', '"').replaceAll('&apos;', "'").replaceAll('&amp;', '&');

String _esc(String v) =>
    v.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');

/// Dahua "key=value" lines -> map (keys as sent, e.g. "table.RTSP.Port").
Map<String, String> parseKv(String text) {
  final out = <String, String>{};
  for (final raw in const LineSplitter().convert(text)) {
    final i = raw.indexOf('=');
    if (i <= 0) continue;
    out[raw.substring(0, i).trim()] = raw.substring(i + 1).trim();
  }
  return out;
}

/// Hikvision DeviceInfo XML -> info (null when it is not a DeviceInfo).
DirectDeviceInfo? parseHikDeviceInfo(String xml, String host) {
  if (!xml.contains('DeviceInfo')) return null;
  final t = (_tag(xml, 'deviceType') ?? '').toUpperCase();
  final kind = t.contains('NVR')
      ? 'NVR'
      : (t.contains('DVR') || t.contains('DVS'))
          ? 'DVR'
          : (t.contains('IPC') || t.contains('CAMERA') || t.contains('IPDOME'))
              ? 'IPC'
              : '';
  return DirectDeviceInfo(
    brand: 'hikvision',
    host: host,
    model: _unesc(_tag(xml, 'model') ?? ''),
    serial: _unesc(_tag(xml, 'serialNumber') ?? ''),
    firmware: [_tag(xml, 'firmwareVersion'), _tag(xml, 'firmwareReleasedDate')].whereType<String>().join(' ').trim(),
    name: _unesc(_tag(xml, 'deviceName') ?? ''),
    kind: kind,
  );
}

/// Hikvision StreamingChannelList -> channels (channel = id ~/ 100;
/// stream 01 = main, 02 = sub). Disabled main streams are left out.
List<DirectChannel> parseHikChannels(String xml) {
  final names = <int, String>{};
  final mains = <int>{}, subs = <int>{};
  for (final b in _blocks(xml, 'StreamingChannel')) {
    final id = int.tryParse(_tag(b, 'id') ?? '');
    if (id == null || id < 100) continue;
    final enabled = (_tag(b, 'enabled') ?? 'true').toLowerCase() != 'false';
    final ch = id ~/ 100, st = id % 100;
    if (st == 1 && enabled) {
      mains.add(ch);
      names[ch] = _unesc(_tag(b, 'channelName') ?? '');
    } else if (st == 2 && enabled) {
      subs.add(ch);
    }
  }
  final out = [
    for (final ch in mains.toList()..sort()) DirectChannel(ch, names[ch] ?? '', hasSub: subs.contains(ch)),
  ];
  return out;
}

/// Hikvision analog inputs (/ISAPI/System/Video/inputs/channels) — used when
/// the streaming list is missing on old DVR firmware.
List<DirectChannel> parseHikVideoInputs(String xml) => [
      for (final b in _blocks(xml, 'VideoInputChannel'))
        if (int.tryParse(_tag(b, 'id') ?? '') case final int id)
          DirectChannel(id, _unesc(_tag(b, 'name') ?? ''), hasSub: true),
    ];

/// NVR: InputProxyChannelStatusList -> channel -> online.
Map<int, bool> parseHikOnline(String xml) => {
      for (final b in _blocks(xml, 'InputProxyChannelStatus'))
        if (int.tryParse(_tag(b, 'id') ?? '') case final int id) id: (_tag(b, 'online') ?? '').toLowerCase() == 'true',
    };

/// Hikvision RTSP port from AdminAccessProtocolList (554 when not listed).
int parseHikRtspPort(String xml) {
  for (final b in _blocks(xml, 'AdminAccessProtocol')) {
    if ((_tag(b, 'protocol') ?? '').toUpperCase() == 'RTSP') {
      final p = int.tryParse(_tag(b, 'portNo') ?? '');
      if (p != null && p > 0 && p < 65536) return p;
    }
  }
  return 554;
}

/// Dahua ChannelTitle (+ Encode for the sub stream) -> channels.
/// Config indexes are 0-based; channel numbers (RTSP, snapshot) are 1-based.
List<DirectChannel> parseDahuaChannels(String titles, {String encode = '', int fallbackCount = 0}) {
  final names = <int, String>{};
  for (final e in parseKv(titles).entries) {
    final m = RegExp(r'ChannelTitle\[(\d+)\]\.Name$').firstMatch(e.key);
    if (m != null) names[int.parse(m.group(1)!)] = e.value;
  }
  final enc = parseKv(encode);
  bool sub(int i) {
    if (enc.isEmpty) return true; // unknown: every Dahua DVR/NVR has subtype=1
    final v = enc['table.Encode[$i].ExtraFormat[0].VideoEnable'] ?? enc['table.Encode[$i].ExtraFormat[0].Video.Enable'];
    return v == null ? true : v.toLowerCase() == 'true';
  }

  final idx = names.keys.toList()..sort();
  if (idx.isEmpty && fallbackCount > 0) {
    return [for (var i = 0; i < fallbackCount && i < 64; i++) DirectChannel(i + 1, '', hasSub: sub(i))];
  }
  return [for (final i in idx) DirectChannel(i + 1, names[i]!, hasSub: sub(i))];
}

/// Dahua system info + version + name -> info.
DirectDeviceInfo parseDahuaInfo(String sys, String host, {String version = '', String name = ''}) {
  final kv = parseKv(sys);
  final t = (kv['deviceType'] ?? kv['type'] ?? '').toUpperCase();
  final kind = t.contains('NVR')
      ? 'NVR'
      : (t.contains('XVR') || t.contains('HCVR') || t.contains('DVR'))
          ? 'DVR'
          : (t.contains('IPC') || t.contains('SD'))
              ? 'IPC'
              : '';
  return DirectDeviceInfo(
    brand: 'dahua',
    host: host,
    model: kv['deviceType'] ?? '',
    serial: kv['serialNumber'] ?? '',
    firmware: parseKv(version)['version'] ?? '',
    name: parseKv(name)['name'] ?? '',
    kind: kind,
  );
}

// ------------------------------------------------------------------ errors
/// The honest error for a refused / failed answer. [brand] picks the
/// vendor's lock wording.
DirectFailure mapFailure(String brand, DirectReply r) {
  final body = r.text;
  final low = body.toLowerCase();
  // Hikvision <userCheck>: lockStatus=lock + unlockTime (s); or a
  // ResponseStatus subStatusCode such as userLocked / ipLocked.
  final locked = low.contains('<lockstatus>lock<') ||
      RegExp(r'(user|ip|device|account)\s*locked', caseSensitive: false).hasMatch(body) ||
      (brand == 'dahua' && (r.status == 401 || r.status == 403) && low.contains('lock'));
  if (locked) {
    return DirectFailure(DirectError.accountLocked, retryAfter: int.tryParse(_tag(body, 'unlockTime') ?? ''));
  }
  if (r.status == 401) {
    final left = int.tryParse(_tag(body, 'retryLoginTime') ?? '');
    return DirectFailure(DirectError.wrongPassword, attemptsLeft: left);
  }
  if (r.status == 403) return const DirectFailure(DirectError.apiDisabled, detail: 'http_403');
  if (r.status == 404 || r.status == 405 || r.status == 501) {
    return DirectFailure(DirectError.unsupportedFirmware, detail: 'http_${r.status}');
  }
  if (low.contains('notsupport') || low.contains('not support') || low.contains('invalid operation')) {
    return const DirectFailure(DirectError.unsupportedFirmware, detail: 'not_support');
  }
  return DirectFailure(DirectError.badReply, detail: 'http_${r.status}');
}

bool _isJpeg(Uint8List b) => b.length > 3 && b[0] == 0xff && b[1] == 0xd8;

// ------------------------------------------------------------------ clients
/// One connected recorder / camera. Make it with [DirectSession.connect].
abstract class DirectSession {
  DirectDeviceInfo get info;
  Future<List<DirectChannel>> channels();

  /// One JPEG still of [channel] ([sub] = the small picture, cheaper).
  Future<Uint8List> snapshot(int channel, {bool sub = false});

  /// Point the device's own event push at our existing camera webhook
  /// (backend shop/hook/<vendor>/<token>, core/logic/camera_hooks.py), so
  /// its line-crossing / intrusion / motion alerts reach the app even when
  /// no phone is at home. Only when the user taps it on the future screen.
  Future<void> setAlarmPush(Uri hookUrl, {int slot = 1});
  void close();

  /// Probe [host] as [brand] ('hikvision' | 'dahua' | '' = try both) and
  /// read its identity + RTSP port. Throws [DirectFailure].
  static Future<DirectSession> connect(String host, String user, String pass,
      {String brand = '', http.Client? client, Future<List<String>> Function()? localIps}) async {
    final h = host.trim();
    final net = DirectHttp(h, user, pass, client: client, localIps: localIps);
    if (brand != 'dahua') {
      try {
        return await HikSession._open(net, sure: brand == 'hikvision');
      } on DirectFailure catch (e) {
        // only "this is not a Hikvision" moves on to the Dahua probe
        if (brand == 'hikvision' || e.code != DirectError.notHikDahua) {
          net.close();
          rethrow;
        }
      }
    }
    try {
      return await DahuaSession._open(net, sure: brand == 'dahua');
    } on DirectFailure {
      net.close();
      rethrow;
    }
  }
}

class HikSession implements DirectSession {
  final DirectHttp _n;
  @override
  final DirectDeviceInfo info;
  HikSession._(this._n, this.info);

  /// [sure] = the scan already knows it is a Hikvision: a missing page then
  /// means old firmware, not "some other device".
  static Future<HikSession> _open(DirectHttp n, {bool sure = false}) async {
    final r = await n.get('/ISAPI/System/deviceInfo');
    if (r.status == 200) {
      final info = parseHikDeviceInfo(r.text, n.host);
      if (info == null) throw const DirectFailure(DirectError.notHikDahua, detail: 'not_deviceinfo');
      var port = 554;
      try {
        final a = await n.get('/ISAPI/Security/adminAccesses');
        if (a.status == 200) port = parseHikRtspPort(a.text);
      } on DirectFailure {
        // optional: keep 554
      }
      return HikSession._(n, info.withRtspPort(port));
    }
    // A Hikvision answer says so: an ISAPI <userCheck>/<ResponseStatus> body
    // or its web servers (App-webs / DNVRS-Webs / Hikvision-Webs).
    final server = (r.headers['server'] ?? '').toLowerCase();
    final hik = r.text.contains('userCheck') ||
        r.text.contains('isapi.org') ||
        r.text.contains('ResponseStatus') ||
        server.contains('webs') ||
        server.contains('hikvision');
    if (r.status == 401 || (hik && r.status != 404)) {
      // a 401 from a page named /ISAPI/... is Hikvision unless the challenge
      // is Dahua's "Login to <serial>" realm
      final ch = r.headers['www-authenticate'] ?? '';
      if (!hik && ch.contains('Login to')) throw const DirectFailure(DirectError.notHikDahua, detail: 'dahua_realm');
      throw mapFailure('hikvision', r);
    }
    if (r.status == 404 && (hik || sure)) throw const DirectFailure(DirectError.unsupportedFirmware, detail: 'no_isapi');
    if (r.status == 404) {
      // PSIA-only Hikvision firmware (pre-2014)
      try {
        final p = await n.get('/PSIA/System/deviceInfo');
        if (p.status == 200 || p.status == 401) {
          throw const DirectFailure(DirectError.unsupportedFirmware, detail: 'psia_only');
        }
      } on DirectFailure catch (e) {
        if (e.code == DirectError.unsupportedFirmware) rethrow;
      }
    }
    throw DirectFailure(DirectError.notHikDahua, detail: 'http_${r.status}');
  }

  @override
  Future<List<DirectChannel>> channels() async {
    var list = <DirectChannel>[];
    final r = await _n.get('/ISAPI/Streaming/channels');
    if (r.status == 200) {
      list = parseHikChannels(r.text);
    } else if (r.status == 401 || r.status == 403) {
      throw mapFailure('hikvision', r);
    }
    if (list.isEmpty) {
      final v = await _n.get('/ISAPI/System/Video/inputs/channels');
      if (v.status == 200) list = parseHikVideoInputs(v.text);
    }
    if (list.isEmpty) {
      if (r.status == 404) throw const DirectFailure(DirectError.unsupportedFirmware, detail: 'no_streaming');
      throw const DirectFailure(DirectError.noChannels);
    }
    if (info.kind == 'NVR') {
      try {
        final s = await _n.get('/ISAPI/ContentMgmt/InputProxy/channels/status');
        if (s.status == 200) {
          final on = parseHikOnline(s.text);
          list = [for (final c in list) DirectChannel(c.no, c.name, hasSub: c.hasSub, online: on[c.no])];
        }
      } on DirectFailure {
        // optional
      }
    }
    return list;
  }

  @override
  Future<Uint8List> snapshot(int channel, {bool sub = false}) async {
    final r = await _n.get('/ISAPI/Streaming/channels/$channel${sub ? '02' : '01'}/picture');
    if (r.status == 200 && _isJpeg(r.body)) return r.body;
    if (r.status == 401 || r.status == 403) throw mapFailure('hikvision', r);
    throw DirectFailure(DirectError.snapshotFailed, detail: 'http_${r.status}');
  }

  /// ISAPI HttpHostNotification XML for [hookUrl] (pure, unit-tested).
  static String httpHostXml(Uri hookUrl, {int slot = 1}) {
    final https = hookUrl.scheme == 'https';
    final port = hookUrl.hasPort ? hookUrl.port : (https ? 443 : 80);
    final path = hookUrl.hasQuery ? '${hookUrl.path}?${hookUrl.query}' : hookUrl.path;
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<HttpHostNotification version="2.0" xmlns="http://www.isapi.org/ver20/XMLSchema">'
        '<id>$slot</id><url>${_esc(path)}</url>'
        '<protocolType>${https ? 'HTTPS' : 'HTTP'}</protocolType>'
        '<parameterFormatType>XML</parameterFormatType>'
        '<addressingFormatType>hostname</addressingFormatType>'
        '<hostName>${_esc(hookUrl.host)}</hostName><portNo>$port</portNo>'
        '<httpAuthenticationMethod>none</httpAuthenticationMethod>'
        '</HttpHostNotification>';
  }

  @override
  Future<void> setAlarmPush(Uri hookUrl, {int slot = 1}) async {
    final r = await _n.send('PUT', '/ISAPI/Event/notification/httpHosts/$slot', body: httpHostXml(hookUrl, slot: slot));
    if (r.status == 200) {
      final code = _tag(r.text, 'statusCode');
      if (code == null || code == '1') return;
    }
    throw mapFailure('hikvision', r);
  }

  @override
  void close() => _n.close();
}

class DahuaSession implements DirectSession {
  final DirectHttp _n;
  @override
  final DirectDeviceInfo info;
  DahuaSession._(this._n, this.info);

  static Future<DahuaSession> _open(DirectHttp n, {bool sure = false}) async {
    final r = await n.get('/cgi-bin/magicBox.cgi?action=getSystemInfo');
    if (r.status == 200) {
      final kv = parseKv(r.text);
      if (!kv.containsKey('deviceType') && !kv.containsKey('serialNumber')) {
        throw const DirectFailure(DirectError.notHikDahua, detail: 'not_systeminfo');
      }
      Future<String> opt(String q) async {
        try {
          final x = await n.get(q);
          return x.status == 200 ? x.text : '';
        } on DirectFailure {
          return '';
        }
      }

      final info = parseDahuaInfo(r.text, n.host,
          version: await opt('/cgi-bin/magicBox.cgi?action=getSoftwareVersion'),
          name: await opt('/cgi-bin/magicBox.cgi?action=getMachineName'));
      final rtsp = int.tryParse(parseKv(await opt('/cgi-bin/configManager.cgi?action=getConfig&name=RTSP'))['table.RTSP.Port'] ?? '');
      return DahuaSession._(n, rtsp != null && rtsp > 0 && rtsp < 65536 ? info.withRtspPort(rtsp) : info);
    }
    if (r.status == 401 || r.status == 403) throw mapFailure('dahua', r);
    if (r.status == 404 || r.status == 501) {
      throw DirectFailure(sure ? DirectError.unsupportedFirmware : DirectError.notHikDahua, detail: 'http_${r.status}');
    }
    throw mapFailure('dahua', r);
  }

  @override
  Future<List<DirectChannel>> channels() async {
    final t = await _n.get('/cgi-bin/configManager.cgi?action=getConfig&name=ChannelTitle');
    if (t.status == 401 || t.status == 403) throw mapFailure('dahua', t);
    var enc = '';
    try {
      final e = await _n.get('/cgi-bin/configManager.cgi?action=getConfig&name=Encode');
      if (e.status == 200) enc = e.text;
    } on DirectFailure {
      // optional
    }
    var count = 0;
    if (t.status != 200) {
      final c = await _n.get('/cgi-bin/devVideoInput.cgi?action=getCollect');
      // a device reply (ASCII key=value), not a typed number field
      final kv = c.status == 200 ? parseKv(c.text) : const <String, String>{};
      count = int.tryParse(kv['result'] ?? '') ?? 0;
    }
    final list = parseDahuaChannels(t.status == 200 ? t.text : '', encode: enc, fallbackCount: count);
    if (list.isEmpty) {
      if (t.status == 404 || t.status == 501) {
        throw const DirectFailure(DirectError.unsupportedFirmware, detail: 'no_channeltitle');
      }
      throw const DirectFailure(DirectError.noChannels);
    }
    return list;
  }

  @override
  Future<Uint8List> snapshot(int channel, {bool sub = false}) async {
    // snapshot.cgi gives the channel's configured still; [sub] has no
    // portable Dahua equivalent and is ignored.
    final r = await _n.get('/cgi-bin/snapshot.cgi?channel=$channel');
    if (r.status == 200 && _isJpeg(r.body)) return r.body;
    if (r.status == 401 || r.status == 403) throw mapFailure('dahua', r);
    throw DirectFailure(DirectError.snapshotFailed, detail: 'http_${r.status}');
  }

  /// Dahua recorders push events through their own platform protocols, not a
  /// generic HTTP host setting on most XVR/NVR firmware: say so honestly.
  @override
  Future<void> setAlarmPush(Uri hookUrl, {int slot = 1}) async =>
      throw const DirectFailure(DirectError.notSupported, detail: 'dahua_alarm_push');

  @override
  void close() => _n.close();
}
