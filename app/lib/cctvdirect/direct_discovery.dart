// cctvdirect (row 60) — find Hikvision / Dahua recorders and cameras on THIS
// Wi-Fi with no cloud account. Three probes, merged by IP:
//   1. ONVIF WS-Discovery (reused from cashguard/guard_box_net.dart);
//   2. Hikvision SADP "inquiry" (UDP 37020, multicast 239.255.255.250) —
//      the XML probe the vendor's own SADP tool sends; documented publicly
//      in Hikvision's SADP / device-network notes and by open-source
//      integrators. It also says whether the device was ever ACTIVATED;
//   3. a /24 HTTP sweep (fallback for recorders with ONVIF + SADP off, e.g.
//      many Dahua XVRs): an unauthenticated GET of the ISAPI / magicBox page
//      tells the vendor from the 401 challenge ("Login to <serial>" = Dahua)
//      or the Hikvision web server / ISAPI body. No password is sent.
// Dahua's own binary discovery (DHIP, UDP 37810) is not used: it is not in
// Dahua's public HTTP API document.
//
// Android note for the future screen: SADP answers go to the multicast
// group; receiving them needs a WifiManager.MulticastLock held while
// scanning (ONVIF answers come back unicast and need none).
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:http/http.dart' as http;

import '../cashguard/guard_box_net.dart' show discoverOnvif, DiscoveredCamera;
import '../ipcam/ipcam_presets.dart' show guessBrand;
import 'direct_engine.dart' show DirectError, DirectFailure, isPrivateIpv4, localIpv4s;

class FoundDevice {
  final String host; // IP, with ":port" when HTTP is not on 80
  final String brand; // 'hikvision' | 'dahua' | '' (unknown, ONVIF only)
  final String model;
  final String serial;

  /// false = a Hikvision that still needs activation (SADP); null = unknown.
  final bool? activated;

  /// How it was found: 'sadp' | 'onvif' | 'http' (merged: joined by '+').
  final String via;
  const FoundDevice(this.host, {this.brand = '', this.model = '', this.serial = '', this.activated, this.via = ''});

  String get ip {
    final i = host.lastIndexOf(':');
    return i > 0 ? host.substring(0, i) : host;
  }

  FoundDevice merge(FoundDevice o) => FoundDevice(
        host.contains(':') || !o.host.contains(':') ? host : o.host,
        brand: brand.isNotEmpty ? brand : o.brand,
        model: model.isNotEmpty ? model : o.model,
        serial: serial.isNotEmpty ? serial : o.serial,
        activated: activated ?? o.activated,
        via: {...via.split('+'), ...o.via.split('+')}.where((e) => e.isNotEmpty).join('+'),
      );

  Map<String, dynamic> toJson() => {
        'host': host,
        'brand': brand,
        'model': model,
        'serial': serial,
        if (activated != null) 'activated': activated,
        'via': via,
      };
}

// ------------------------------------------------------------------ SADP
String sadpProbe(String uuid) =>
    '<?xml version="1.0" encoding="utf-8"?><Probe><Uuid>${uuid.toUpperCase()}</Uuid><Types>inquiry</Types></Probe>';

String? _x(String xml, String tag) => RegExp('<$tag>([^<]*)</$tag>').firstMatch(xml)?.group(1)?.trim();

/// One SADP ProbeMatch -> device (null for our own probe echoed back or
/// anything else).
FoundDevice? parseSadp(String xml) {
  if (!xml.contains('<ProbeMatch')) return null;
  final ip = _x(xml, 'IPv4Address');
  if (ip == null || ip.isEmpty || ip == '0.0.0.0') return null;
  final port = int.tryParse(_x(xml, 'HttpPort') ?? '') ?? 80;
  final act = _x(xml, 'Activated')?.toLowerCase();
  return FoundDevice(
    port == 80 ? ip : '$ip:$port',
    brand: 'hikvision',
    model: _x(xml, 'DeviceDescription') ?? _x(xml, 'DeviceType') ?? '',
    serial: _x(xml, 'DeviceSN') ?? '',
    activated: act == null ? null : act == 'true',
    via: 'sadp',
  );
}

/// Send one SADP inquiry and collect answers for [wait]. Never throws.
/// [target]/[port] are injectable for tests (default: the SADP group).
Future<List<FoundDevice>> discoverSadp(
    {Duration wait = const Duration(seconds: 3), InternetAddress? target, int port = 37020, bool listenGroup = true}) async {
  final found = <String, FoundDevice>{};
  final socks = <RawDatagramSocket>[];
  final group = InternetAddress('239.255.255.250');
  void onRead(RawDatagramSocket s) {
    final d = s.receive();
    if (d == null) return;
    final f = parseSadp(utf8.decode(d.data, allowMalformed: true));
    if (f != null) found.update(f.ip, (o) => o.merge(f), ifAbsent: () => f);
  }

  try {
    final s = await RawDatagramSocket.bind(InternetAddress.anyIPv4, 0);
    socks.add(s);
    s.listen((ev) {
      if (ev == RawSocketEvent.read) onRead(s);
    });
    if (listenGroup && target == null) {
      try {
        final g = await RawDatagramSocket.bind(InternetAddress.anyIPv4, port, reuseAddress: true);
        g.joinMulticast(group);
        socks.add(g);
        g.listen((ev) {
          if (ev == RawSocketEvent.read) onRead(g);
        });
      } catch (_) {
        // port taken / multicast not allowed: unicast answers still count
      }
    }
    final r = Random.secure();
    String hex(int n) => List.generate(n, (_) => r.nextInt(16).toRadixString(16)).join();
    s.send(utf8.encode(sadpProbe('${hex(8)}-${hex(4)}-4${hex(3)}-8${hex(3)}-${hex(12)}')), target ?? group, port);
    await Future<void>.delayed(wait);
  } catch (_) {
    // no network: honest empty result
  } finally {
    for (final s in socks) {
      s.close();
    }
  }
  return found.values.toList();
}

// ------------------------------------------------------------------ HTTP
/// The vendor told by an UNAUTHENTICATED answer of [path] (no password is
/// sent). '' = not a Hikvision / Dahua.
String fingerprint(String path, int status, Map<String, String> headers, String body) {
  final realm = (headers['www-authenticate'] ?? '');
  final server = (headers['server'] ?? '').toLowerCase();
  if (realm.contains('Login to')) return 'dahua';
  if (path.startsWith('/ISAPI')) {
    if (status == 200 && body.contains('<DeviceInfo')) return 'hikvision';
    if (body.contains('userCheck') || body.contains('isapi.org')) return 'hikvision';
    if (server.contains('app-webs') || server.contains('dnvrs-webs') || server.contains('hikvision')) {
      return 'hikvision';
    }
    if (status == 401 && RegExp(r'realm="(DS-|IP Camera|HIK|DVR|NVR)', caseSensitive: false).hasMatch(realm)) {
      return 'hikvision';
    }
  }
  if (path.contains('magicBox')) {
    if (status == 200 && (body.contains('deviceType=') || body.contains('serialNumber='))) return 'dahua';
  }
  return '';
}

/// Probe one address (host or host:port) over HTTP without credentials.
Future<FoundDevice?> probeHttp(String host, {http.Client? client, Duration timeout = const Duration(milliseconds: 1500)}) async {
  final c = client ?? http.Client();
  try {
    for (final path in const ['/ISAPI/System/deviceInfo', '/cgi-bin/magicBox.cgi?action=getSystemInfo']) {
      try {
        final r = await c.get(Uri.parse('http://$host$path')).timeout(timeout);
        final b = fingerprint(path, r.statusCode, r.headers, r.body.length > 65536 ? '' : r.body);
        if (b.isNotEmpty) return FoundDevice(host, brand: b, via: 'http');
      } on TimeoutException {
        return null;
      } on SocketException {
        return null;
      } catch (_) {
        // try the next page
      }
    }
    return null;
  } finally {
    if (client == null) c.close();
  }
}

/// The 253 other addresses of [ip]'s /24.
List<String> subnetHosts(String ip) {
  final p = ip.split('.');
  if (p.length != 4) return const [];
  final base = '${p[0]}.${p[1]}.${p[2]}';
  return [
    for (var i = 1; i < 255; i++)
      if ('$base.$i' != ip) '$base.$i'
  ];
}

/// Sweep [hosts] on HTTP port 80: a quick TCP connect first (most addresses
/// are empty), then [probe] on the ones that answer. [parallel] keeps a
/// 2 GB phone and the home router calm.
Future<List<FoundDevice>> sweepHttp(List<String> hosts,
    {int parallel = 24,
    Duration connectTimeout = const Duration(milliseconds: 500),
    Future<bool> Function(String host)? open,
    Future<FoundDevice?> Function(String host)? probe}) async {
  Future<bool> tcp(String h) async {
    try {
      final s = await Socket.connect(h, 80, timeout: connectTimeout);
      s.destroy();
      return true;
    } catch (_) {
      return false;
    }
  }

  final isOpen = open ?? tcp;
  final doProbe = probe ?? probeHttp;
  final out = <FoundDevice>[];
  var next = 0;
  Future<void> worker() async {
    while (next < hosts.length) {
      final h = hosts[next++];
      if (!await isOpen(h)) continue;
      final f = await doProbe(h);
      if (f != null) out.add(f);
    }
  }

  await Future.wait([for (var i = 0; i < parallel; i++) worker()]);
  return out;
}

// ------------------------------------------------------------------ merged
class ScanResult {
  final List<FoundDevice> devices;

  /// null = scanned; notOnThisWifi = the phone has no Wi-Fi / LAN address.
  final DirectError? error;
  const ScanResult(this.devices, {this.error});
}

FoundDevice fromOnvif(DiscoveredCamera c) {
  // Imou is Dahua's consumer brand: same HTTP API on the LAN
  final b = switch (guessBrand(c.name)) { 'hikvision' => 'hikvision', 'dahua' || 'imou' => 'dahua', _ => '' };
  return FoundDevice(c.host, brand: b, model: c.name, via: 'onvif');
}

/// Merge probe results by IP (SADP's port and serial win).
List<FoundDevice> mergeFound(Iterable<List<FoundDevice>> lists) {
  final m = <String, FoundDevice>{};
  for (final l in lists) {
    for (final f in l) {
      m.update(f.ip, (o) => o.merge(f), ifAbsent: () => f);
    }
  }
  final out = m.values.toList()
    ..sort((a, b) {
      // Hikvision / Dahua first, then by IP
      final ka = a.brand.isEmpty ? 1 : 0, kb = b.brand.isEmpty ? 1 : 0;
      if (ka != kb) return ka - kb;
      return _ipKey(a.ip).compareTo(_ipKey(b.ip));
    });
  return out;
}

int _ipKey(String ip) => ip.split('.').fold(0, (v, p) => (v << 8) | (int.tryParse(p) ?? 0));

/// Everything on this Wi-Fi. [sweep] adds the slower /24 HTTP sweep (about
/// 10 s; the screen offers it as "search deeper"). Probes are injectable.
Future<ScanResult> scanLan({
  bool sweep = false,
  Future<List<String>> Function()? localIps,
  Future<List<DiscoveredCamera>> Function()? onvif,
  Future<List<FoundDevice>> Function()? sadp,
  Future<List<FoundDevice>> Function(List<String> hosts)? httpSweep,
}) async {
  final ips = (await (localIps ?? localIpv4s)()).where(isPrivateIpv4).toList();
  if (ips.isEmpty) return const ScanResult([], error: DirectError.notOnThisWifi);
  final results = await Future.wait([
    (onvif ?? discoverOnvif)().then((l) => [for (final c in l) fromOnvif(c)]).catchError((_) => <FoundDevice>[]),
    (sadp ?? discoverSadp)().catchError((_) => <FoundDevice>[]),
    if (sweep) (httpSweep ?? sweepHttp)(subnetHosts(ips.first)).catchError((_) => <FoundDevice>[]),
  ]);
  // keep only this Wi-Fi's addresses (a VPN / second interface can echo)
  final mine = {for (final ip in ips) ip.substring(0, ip.lastIndexOf('.'))};
  final merged = mergeFound(results).where((f) => mine.contains(f.ip.substring(0, max(0, f.ip.lastIndexOf('.'))))).toList();
  return ScanResult(merged);
}

/// A device SADP says was never activated cannot be logged into yet.
DirectFailure? activationProblem(FoundDevice f) =>
    f.activated == false ? const DirectFailure(DirectError.notActivated) : null;
