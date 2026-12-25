// vault-phone-first (owner decision 017, 25 Dec) — the Documents vault lives
// ON THIS PHONE, encrypted. Nothing here talks to the network.
//
//  * file   <no_backup>/assisto_vault_local/<id>.bin = 12-byte nonce ||
//           ChaCha20-Poly1305 chunks (messaging/media/media_crypto)
//  * key    one random 32-byte key per install in the encrypted SecretStore
//           (slot vault_local_key) — never derived from the vault PIN, so a PIN
//           reset keeps the documents; uninstalling removes key and files.
//  * index  every document's details (title, numbers, expiry, the SHA-256 of
//           the plain file, backup id) in the SecretStore — encrypted at rest.
//  * no_backup dir: never copied to a cloud backup. The OPTIONAL backup is
//           end-to-end (vault_backup.dart) and off until the user turns it on.
//  * opening decrypts into MEMORY only; nothing plaintext is written to disk.
// Every save is read back and checked (SHA-256) before it counts — the move
// flow deletes an old server copy only after this check passed.
// Honest limit: like the offline copies this relies on Android's app sandbox
// + the secret store; it protects against other apps, backups and the server,
// not against a rooted phone.
import 'dart:convert';
import 'dart:io';
import 'dart:isolate';
import 'dart:typed_data';

import 'package:crypto/crypto.dart' as hc;
import 'package:path_provider/path_provider.dart';

import '../messaging/media/media_crypto.dart' show openBytes, randomBytes, sealBytes;
import 'vault_lock.dart' show SecretKv, VaultKv;

String vaultSha256Hex(List<int> bytes) => hc.sha256.convert(bytes).toString();

/// Where the sealed files sit (the app: a no_backup folder; tests: memory).
abstract class VaultBlobStore {
  Future<void> write(String name, List<int> bytes); // atomic
  Future<Uint8List?> read(String name);
  Future<void> delete(String name);
}

class DirBlobStore implements VaultBlobStore {
  DirBlobStore(this._dirFn);
  final Future<Directory> Function() _dirFn;

  Future<Directory> _ready() async {
    final d = await _dirFn();
    if (!await d.exists()) await d.create(recursive: true);
    return d;
  }

  @override
  Future<void> write(String name, List<int> bytes) async {
    final d = await _ready();
    final tmp = File('${d.path}/$name.tmp');
    await tmp.writeAsBytes(bytes, flush: true);
    await tmp.rename('${d.path}/$name');
  }

  @override
  Future<Uint8List?> read(String name) async {
    final f = File('${(await _ready()).path}/$name');
    return await f.exists() ? f.readAsBytes() : null;
  }

  @override
  Future<void> delete(String name) async {
    final d = await _ready();
    for (final n in [name, '$name.tmp']) {
      final f = File('${d.path}/$n');
      if (await f.exists()) await f.delete();
    }
  }
}

class MemoryBlobStore implements VaultBlobStore {
  final Map<String, Uint8List> files = {};
  @override
  Future<void> write(String name, List<int> bytes) async => files[name] = Uint8List.fromList(bytes);
  @override
  Future<Uint8List?> read(String name) async => files[name];
  @override
  Future<void> delete(String name) async => files.remove(name);
}

class VaultLocal {
  VaultLocal({VaultKv? kv, VaultBlobStore? blobs, this.useIsolate = true})
    : _kv = kv ?? const SecretKv(),
      _blobs = blobs ?? DirBlobStore(_defaultDir);

  static VaultLocal instance = VaultLocal();

  static const keySlot = 'vault_local_key';
  static const indexSlot = 'vault_local_index';

  /// Fields the store owns (never taken from a caller's map).
  static const _own = {'id', 'has_file', 'size', 'sha256', 'file_url', 'saved_at'};

  final VaultKv _kv;
  final VaultBlobStore _blobs;
  final bool useIsolate;
  Map<int, Map<String, dynamic>>? _docs;
  int _next = 1;

  static Future<Directory> _defaultDir() async {
    final support = await getApplicationSupportDirectory();
    return Directory('${support.parent.path}/no_backup/assisto_vault_local');
  }

  Future<Uint8List> _key() async {
    final have = await _kv.read(keySlot);
    if (have != null) {
      try {
        final k = base64Decode(have);
        if (k.length == 32) return k;
      } catch (_) {}
    }
    final k = randomBytes(32);
    if (!await _kv.write(keySlot, base64Encode(k))) {
      throw const FileSystemException('vault key store unavailable');
    }
    return k;
  }

  Future<T> _run<T>(T Function() f) => useIsolate ? Isolate.run(f) : Future.value(f());

  Future<Map<int, Map<String, dynamic>>> _index() async {
    final have = _docs;
    if (have != null) return have;
    final out = <int, Map<String, dynamic>>{};
    try {
      final raw = await _kv.read(indexSlot);
      if (raw != null) {
        final j = jsonDecode(raw) as Map<String, dynamic>;
        _next = (j['next'] as num?)?.toInt() ?? 1;
        (j['docs'] as Map? ?? const {}).forEach((k, v) {
          final id = int.tryParse('$k');
          if (id != null && v is Map) out[id] = Map<String, dynamic>.from(v);
        });
      }
    } catch (_) {}
    for (final id in out.keys) {
      if (id >= _next) _next = id + 1;
    }
    return _docs = out;
  }

  Future<bool> _write(Map<int, Map<String, dynamic>> idx) async {
    _docs = idx;
    return _kv.write(
      indexSlot,
      jsonEncode({
        'v': 1,
        'next': _next,
        'docs': {for (final e in idx.entries) '${e.key}': e.value},
      }),
    );
  }

  /// Every document on this phone (details only), soonest expiry first.
  Future<List<Map<String, dynamic>>> list() async {
    final out = [for (final d in (await _index()).values) Map<String, dynamic>.from(d)];
    out.sort((a, b) {
      final ea = '${a['expiry_date'] ?? '9999'}', eb = '${b['expiry_date'] ?? '9999'}';
      final c = ea.compareTo(eb);
      return c != 0 ? c : '${b['saved_at']}'.compareTo('${a['saved_at']}');
    });
    return out;
  }

  Future<Map<String, dynamic>?> get(int id) async {
    final d = (await _index())[id];
    return d == null ? null : Map<String, dynamic>.from(d);
  }

  /// The copy made from server document [serverId] (move flow), or null.
  Future<Map<String, dynamic>?> bySource(int serverId) async {
    for (final d in (await _index()).values) {
      if (d['source_id'] == serverId) return Map<String, dynamic>.from(d);
    }
    return null;
  }

  /// Save a document (+ its file) on this phone. The file is sealed, written
  /// atomically, then READ BACK and compared (SHA-256) — null when anything
  /// failed (nothing half-saved stays). Returns the stored details.
  Future<Map<String, dynamic>?> add(Map<String, dynamic> meta, List<int>? bytes, {int? sourceId, int? backupId}) async {
    try {
      final idx = Map<int, Map<String, dynamic>>.from(await _index());
      final id = _next++;
      final doc = <String, dynamic>{
        for (final e in meta.entries)
          if (!_own.contains(e.key) && !e.key.startsWith('_')) e.key: e.value,
      };
      doc['id'] = id;
      doc['e2e'] = false;
      doc['saved_at'] = DateTime.now().toIso8601String();
      if (sourceId != null) doc['source_id'] = sourceId;
      if (backupId != null) doc['backup_id'] = backupId;
      doc['expiry_alerts'] = meta['expiry_alerts'] != false;
      if (bytes != null) {
        final plain = Uint8List.fromList(bytes);
        final sha = vaultSha256Hex(plain);
        final key = await _key();
        final nonce = randomBytes(12);
        final sealed = await _run(() => sealBytes(key, nonce, plain));
        await _blobs.write('$id.bin', [...nonce, ...sealed]);
        final back = await _openFile(id, key);
        if (back == null || vaultSha256Hex(back) != sha) {
          await _deleteFiles(id);
          return null;
        }
        doc['has_file'] = true;
        doc['size'] = plain.length;
        doc['sha256'] = sha;
        doc['file_url'] = 'local'; // the screens' "has a file" test
      } else {
        doc['has_file'] = false;
        doc['file_url'] = null;
      }
      idx[id] = doc;
      if (!await _write(idx)) {
        await _deleteFiles(id);
        idx.remove(id);
        _docs = idx;
        return null;
      }
      return Map<String, dynamic>.from(doc);
    } catch (_) {
      return null;
    }
  }

  /// Change details (title, expiry, alerts, backup id …). The file never
  /// changes (add the document again for a new file, like the server rule).
  Future<bool> update(int id, Map<String, dynamic> changes) async {
    final idx = Map<int, Map<String, dynamic>>.from(await _index());
    final d = idx[id];
    if (d == null) return false;
    final next = Map<String, dynamic>.from(d);
    changes.forEach((k, v) {
      if (_own.contains(k) || k.startsWith('_')) return;
      if (v == null) {
        next.remove(k);
      } else {
        next[k] = v;
      }
    });
    idx[id] = next;
    return _write(idx);
  }

  Future<Uint8List?> _openFile(int id, Uint8List key) async {
    try {
      final blob = await _blobs.read('$id.bin');
      if (blob == null || blob.length < 12 + 16) return null;
      final nonce = Uint8List.fromList(blob.sublist(0, 12));
      final ct = Uint8List.fromList(blob.sublist(12));
      return await _run(() => openBytes(key, nonce, ct));
    } catch (_) {
      return null;
    }
  }

  /// The decrypted file (memory only), or null (no file / tampered).
  Future<Uint8List?> openFile(int id) async {
    try {
      return await _openFile(id, await _key());
    } catch (_) {
      return null;
    }
  }

  /// True when the phone still holds an intact copy whose plain bytes hash
  /// to the recorded SHA-256 (the move flow asks before any server delete).
  Future<String?> verifiedSha(int id) async {
    final d = await get(id);
    if (d == null) return null;
    if (d['has_file'] != true) return '';
    final b = await openFile(id);
    if (b == null) return null;
    final sha = vaultSha256Hex(b);
    return sha == d['sha256'] ? sha : null;
  }

  Future<void> _deleteFiles(int id) async {
    try {
      await _blobs.delete('$id.bin');
    } catch (_) {}
  }

  Future<void> remove(int id) async {
    await _deleteFiles(id);
    final idx = Map<int, Map<String, dynamic>>.from(await _index())..remove(id);
    await _write(idx);
  }

  /// The raw stored bytes of a file (tests: prove it is ciphertext).
  Future<Uint8List?> rawFileForTest(int id) => _blobs.read('$id.bin');

  /// TESTS: forget the in-memory index cache.
  void resetCache() => _docs = null;
}
