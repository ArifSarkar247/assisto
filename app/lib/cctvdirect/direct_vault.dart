// cctvdirect (row 60) — the DVR logins, kept ONLY in this phone's secure
// storage (Android Keystore-backed flutter_secure_storage). Nothing here
// talks to the network; [DirectLogin.publicJson] is the only shape that may
// ever leave the phone (e.g. a camera count for the plan), and it holds no
// user name, password or stream URL.
import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import 'direct_engine.dart';

/// Key-value secret store (injectable: tests use a map).
abstract class SecretBox {
  Future<String?> read(String key);
  Future<void> write(String key, String value);
  Future<void> delete(String key);
}

class SecureSecretBox implements SecretBox {
  static const _s = FlutterSecureStorage(); // same options as lan_grid_v1 / ipcam (proven on BD phones)
  const SecureSecretBox();
  @override
  Future<String?> read(String key) => _s.read(key: key);
  @override
  Future<void> write(String key, String value) => _s.write(key: key, value: value);
  @override
  Future<void> delete(String key) => _s.delete(key: key);
}

/// One saved recorder: where it is, how to log in, which channels to show.
class DirectLogin {
  final DirectDeviceInfo info;
  final String user;
  final String pass;
  final List<DirectChannel> chosen;
  const DirectLogin(this.info, this.user, this.pass, this.chosen);

  /// Stable id: the serial, else brand + IP.
  String get id => info.serial.isNotEmpty ? info.serial : '${info.brand}@${info.host}';

  List<DirectStreams> streams() => [for (final c in chosen) streamsFor(info, c, user, pass)];

  Map<String, dynamic> _secretJson() => {
        'info': info.toJson(),
        'user': user,
        'pass': pass,
        'chosen': [for (final c in chosen) c.toJson()],
      };

  /// What may leave the phone: brand, model, kind, channel count. No IP,
  /// no serial, no user, no password, no URL.
  Map<String, dynamic> publicJson() => {
        'brand': info.brand,
        'model': info.model,
        'kind': info.kind,
        'channels': chosen.length,
      };

  static DirectLogin? _from(Object? d) {
    if (d is! Map) return null;
    final i = d['info'];
    if (i is! Map) return null;
    final info = DirectDeviceInfo(
      brand: (i['brand'] ?? '').toString(),
      host: (i['host'] ?? '').toString(),
      model: (i['model'] ?? '').toString(),
      serial: (i['serial'] ?? '').toString(),
      firmware: (i['firmware'] ?? '').toString(),
      name: (i['name'] ?? '').toString(),
      kind: (i['kind'] ?? '').toString(),
      rtspPort: (i['rtsp_port'] as num?)?.toInt() ?? 554,
    );
    if (info.host.isEmpty || (info.brand != 'hikvision' && info.brand != 'dahua')) return null;
    return DirectLogin(info, (d['user'] ?? '').toString(), (d['pass'] ?? '').toString(), [
      for (final c in (d['chosen'] as List? ?? const []))
        if (c is Map && c['no'] is num)
          DirectChannel((c['no'] as num).toInt(), (c['name'] ?? '').toString(),
              hasSub: c['sub'] != false, online: c['online'] is bool ? c['online'] as bool : null),
    ]);
  }

  @override
  String toString() => 'DirectLogin($id, ${info.brand}, ${chosen.length} ch)';
}

class DirectVault {
  static const key = 'cctv_direct_v1';
  final SecretBox _box;
  DirectVault({SecretBox? box}) : _box = box ?? const SecureSecretBox();

  Future<List<DirectLogin>> all() async {
    try {
      final raw = await _box.read(key);
      if (raw == null || raw.isEmpty) return const [];
      final d = jsonDecode(raw);
      if (d is! Map || d['v'] != 1) return const [];
      return [
        for (final x in (d['devices'] as List? ?? const []))
          if (DirectLogin._from(x) case final DirectLogin l) l
      ];
    } catch (_) {
      return const [];
    }
  }

  Future<void> _put(List<DirectLogin> list) =>
      _box.write(key, jsonEncode({'v': 1, 'devices': [for (final l in list) l._secretJson()]}));

  /// Add or replace (same [DirectLogin.id]).
  Future<void> save(DirectLogin l) async {
    final list = [for (final x in await all()) if (x.id != l.id) x, l];
    await _put(list);
  }

  Future<void> remove(String id) async {
    final list = [for (final x in await all()) if (x.id != id) x];
    if (list.isEmpty) {
      await _box.delete(key);
    } else {
      await _put(list);
    }
  }

  /// Open a session for a saved login (the password goes from the vault to
  /// the device only).
  Future<DirectSession> open(DirectLogin l) =>
      DirectSession.connect(l.info.host, l.user, l.pass, brand: l.info.brand);
}
