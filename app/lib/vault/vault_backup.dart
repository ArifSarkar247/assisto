// vault-phone-first (owner decision 017) — the OPTIONAL encrypted backup.
//
// OFF until the user turns it on. While off, nothing about a document ever
// leaves the phone: [VaultBackup.sync] returns before touching the network.
//
// When on — the same passphrase model as the encrypted key backup / linked
// devices (crypto/key_backup.dart, mockup 54):
//   BK       32 random bytes, made on the phone (the backup key)
//   KEK      HKDF(scrypt(passphrase, salt, N=2^15, r=8, p=1),
//                 "assisto-vault-backup-kek-v1")          -> never sent
//   wrap     base64(JSON{v, alg:"scrypt-c20p", salt, n, r, p, nonce,
//                 ct = ChaCha20-Poly1305(KEK, BK)})        -> server, kind=backup
//   document "AVB1" box = sealBox(BK, {title, note, details, expiry, doc_type,
//                 fk, fn, mime}); file "AVE1" || ChaCha20-Poly1305(fk, file)
// The server receives doc_type "other", no expiry date and no title: it
// learns only that a sealed blob of some size exists. A new phone restores
// with the passphrase; forget it and the backup cannot be opened — by anyone.
import 'dart:convert';
import 'dart:isolate';
import 'dart:math';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import '../api.dart';
import '../config.dart';
import '../crypto/e2e.dart' show ChaCha20Poly1305, Hkdf;
import '../crypto/key_backup.dart' show KdfParams;
import '../crypto/scrypt.dart';
import '../messaging/media/media_crypto.dart' show randomBytes, sealBytes;
import 'vault_e2e.dart';
import 'vault_e2e_api.dart';
import 'vault_local.dart';
import 'vault_lock.dart' show SecretKv, VaultKv;
import 'vault_share_sheet.dart' show sniffMime;

const kVaultPassphraseMin = 8;

/// The server half the backup needs (tests inject a fake).
abstract class VaultBackupBackend {
  Future<void> putKey(String wrap);
  Future<String?> getKey();
  Future<void> deleteKey();
  Future<int> uploadSealed(String box, Uint8List? file);
  Future<void> deleteDoc(int id);
  Future<List<Map<String, dynamic>>> sealedDocs();
  Future<List<int>> download(int id);
}

class ApiVaultBackupBackend implements VaultBackupBackend {
  ApiVaultBackupBackend(this.api) : _e2e = ApiVaultE2EBackend(api);
  final ApiClient api;
  final ApiVaultE2EBackend _e2e;

  Map<String, String> get _auth => {
    if (api.token != null) 'Authorization': 'Token ${api.token}',
    'Accept-Language': api.lang ?? 'bn',
  };

  @override
  Future<void> putKey(String wrap) async {
    final r = await http.put(
      AppConfig.api('/vault/e2e/backup-key'),
      headers: {..._auth, 'Content-Type': 'application/json'},
      body: jsonEncode({'blob': wrap}),
    );
    if (r.statusCode < 200 || r.statusCode >= 300) {
      throw ApiException('HTTP ${r.statusCode}', r.statusCode);
    }
  }

  @override
  Future<String?> getKey() async {
    final r = await http.get(AppConfig.api('/vault/e2e/backup-key'), headers: _auth);
    if (r.statusCode == 404) return null;
    if (r.statusCode != 200) throw ApiException('HTTP ${r.statusCode}', r.statusCode);
    return (jsonDecode(r.body) as Map<String, dynamic>)['blob'] as String?;
  }

  @override
  Future<void> deleteKey() async {
    await api.deleteJson('/vault/e2e/backup-key');
  }

  @override
  Future<int> uploadSealed(String box, Uint8List? file) async {
    final j = await _e2e.uploadSealed(docType: 'other', expiryDate: null, expiryAlerts: false, box: box, file: file);
    return (j['id'] as num).toInt();
  }

  @override
  Future<void> deleteDoc(int id) => api.deleteDocument(id);

  @override
  Future<List<Map<String, dynamic>>> sealedDocs() async => [
    for (final d in await api.listDocuments())
      if (d['e2e'] == true) d,
  ];

  @override
  Future<List<int>> download(int id) => api.getBytes('/documents/$id/file');
}

enum VaultRestoreOutcome { restored, wrongPassphrase, noBackup, failed }

class VaultBackup {
  VaultBackup({
    VaultKv? kv,
    this.params = KdfParams.standard,
    List<int> Function(String, Uint8List, KdfParams)? derive,
    Random? rng,
  }) : _kv = kv ?? const SecretKv(),
       _derive = derive,
       _rng = rng ?? Random.secure();

  static VaultBackup instance = VaultBackup();

  static const onSlot = 'vault_backup_on';
  static const keySlot = 'vault_backup_key';
  static const pendingDeleteSlot = 'vault_backup_pending_delete';
  static const _kekInfo = 'assisto-vault-backup-kek-v1';

  final VaultKv _kv;
  final KdfParams params;
  final List<int> Function(String, Uint8List, KdfParams)? _derive;
  final Random _rng;

  Future<bool> isOn() async => (await _kv.read(onSlot)) == '1';

  static List<int> _scryptKek(String pass, Uint8List salt, KdfParams p) {
    final master = Scrypt.derive(utf8.encode(pass), salt, n: p.n, r: p.r, p: p.p, dkLen: 32);
    return Hkdf.derive(master, Uint8List.fromList(utf8.encode(_kekInfo)), 32);
  }

  Future<Uint8List> _kek(String pass, Uint8List salt, KdfParams p) async {
    final d = _derive;
    if (d != null) return Uint8List.fromList(d(pass, salt, p));
    return Uint8List.fromList(await Isolate.run(() => _scryptKek(pass, salt, p)));
  }

  Future<Uint8List?> _bk() async {
    final raw = await _kv.read(keySlot);
    if (raw == null) return null;
    try {
      final k = base64Decode(raw);
      return k.length == 32 ? k : null;
    } catch (_) {
      return null;
    }
  }

  /// The wrap the server stores (never the passphrase, never BK).
  Future<String> wrapFor(Uint8List bk, String pass) async {
    final salt = randomBytes(16, _rng), nonce = randomBytes(12, _rng);
    final kek = await _kek(pass, salt, params);
    final ct = ChaCha20Poly1305.encrypt(kek, nonce, bk);
    return base64Encode(
      utf8.encode(
        jsonEncode({
          'v': 1,
          'alg': 'scrypt-c20p',
          'salt': base64Encode(salt),
          'n': params.n,
          'r': params.r,
          'p': params.p,
          'nonce': base64Encode(nonce),
          'ct': base64Encode(ct),
        }),
      ),
    );
  }

  Future<Uint8List?> openWrap(String wrap, String pass) async {
    try {
      final j = jsonDecode(utf8.decode(base64Decode(wrap))) as Map<String, dynamic>;
      if (j['alg'] != 'scrypt-c20p') return null;
      final p = KdfParams((j['n'] as num).toInt(), (j['r'] as num).toInt(), (j['p'] as num).toInt());
      final kek = await _kek(pass, base64Decode('${j['salt']}'), p);
      return ChaCha20Poly1305.decrypt(kek, base64Decode('${j['nonce']}'), base64Decode('${j['ct']}'));
    } catch (_) {
      return null;
    }
  }

  /// Turn the backup ON with a passphrase (>= 8 characters). Throws
  /// ArgumentError for a short passphrase; server errors propagate and leave
  /// the backup OFF.
  Future<void> turnOn(String passphrase, VaultBackupBackend backend) async {
    if (passphrase.trim().length < kVaultPassphraseMin) {
      throw ArgumentError('passphrase too short');
    }
    final bk = await _bk() ?? randomBytes(32, _rng);
    await backend.putKey(await wrapFor(bk, passphrase));
    await _kv.write(keySlot, base64Encode(bk));
    await _kv.write(onSlot, '1');
  }

  /// Turn the backup OFF. With [deleteServerCopies] (the user confirmed it)
  /// every backup copy and the key wrap are deleted from the server too.
  Future<void> turnOff(VaultLocal local, VaultBackupBackend backend, {required bool deleteServerCopies}) async {
    await _kv.write(onSlot, '0');
    if (!deleteServerCopies) return;
    for (final d in await local.list()) {
      final b = d['backup_id'];
      if (b is int) {
        await backend.deleteDoc(b);
        await local.update(d['id'] as int, {'backup_id': null, 'backup_stale': null});
      }
    }
    await backend.deleteKey();
    await _kv.delete(keySlot);
  }

  /// Seal one local document for the server.
  Future<SealedDoc> seal(Uint8List bk, Map<String, dynamic> doc, Uint8List? file) async {
    final meta = <String, dynamic>{
      'title': doc['title'] ?? '',
      'note': doc['note'] ?? '',
      'details': doc['details'] is Map ? doc['details'] : <String, dynamic>{},
      'doc_type': doc['doc_type'] ?? 'other',
      if (doc['expiry_date'] != null) 'expiry': doc['expiry_date'],
      'expiry_alerts': doc['expiry_alerts'] != false,
    };
    Uint8List? out;
    if (file != null) {
      final fk = randomBytes(32, _rng), fn = randomBytes(12, _rng);
      final ct = file.length > 256 * 1024 ? await Isolate.run(() => sealBytes(fk, fn, file)) : sealBytes(fk, fn, file);
      out = Uint8List.fromList([...VaultE2E.fileMagic, ...ct]);
      meta['fk'] = base64Encode(fk);
      meta['fn'] = base64Encode(fn);
      meta['mime'] = sniffMime(file);
    }
    return SealedDoc(VaultE2E.sealBox(bk, meta, _rng), out);
  }

  /// Remember a backup copy to delete later (the user deleted the document
  /// while offline).
  Future<void> queueDelete(int backupId) async {
    final have = await _pending();
    have.add(backupId);
    await _kv.write(pendingDeleteSlot, jsonEncode(have.toList()));
  }

  Future<Set<int>> _pending() async {
    try {
      final raw = await _kv.read(pendingDeleteSlot);
      if (raw == null) return {};
      return {for (final x in jsonDecode(raw) as List) (x as num).toInt()};
    } catch (_) {
      return {};
    }
  }

  /// Upload what is new or changed. Backup OFF -> returns 0 at once and
  /// makes NO call at all. Never throws (a failed document waits for the
  /// next sync). Returns the number of documents uploaded.
  Future<int> sync(VaultLocal local, VaultBackupBackend backend) async {
    if (!await isOn()) return 0;
    final bk = await _bk();
    if (bk == null) return 0;
    var n = 0;
    final pending = await _pending();
    for (final id in pending.toList()) {
      try {
        await backend.deleteDoc(id);
        pending.remove(id);
      } catch (_) {}
    }
    await _kv.write(pendingDeleteSlot, jsonEncode(pending.toList()));
    for (final d in await local.list()) {
      final id = d['id'] as int;
      final old = d['backup_id'];
      if (old is int && d['backup_stale'] != true) continue;
      try {
        final file = d['has_file'] == true ? await local.openFile(id) : null;
        if (d['has_file'] == true && file == null) continue; // never upload a broken copy
        final s = await seal(bk, d, file);
        final newId = await backend.uploadSealed(s.box, s.file);
        await local.update(id, {'backup_id': newId, 'backup_stale': null});
        if (old is int) {
          try {
            await backend.deleteDoc(old);
          } catch (_) {
            await queueDelete(old);
          }
        }
        n++;
      } catch (_) {}
    }
    return n;
  }

  /// A new phone: passphrase -> backup key -> every sealed copy back into
  /// the phone's store (skips the ones already here).
  Future<({VaultRestoreOutcome outcome, int restored})> restore(
    String passphrase,
    VaultLocal local,
    VaultBackupBackend backend,
  ) async {
    String? wrap;
    try {
      wrap = await backend.getKey();
    } catch (_) {
      return (outcome: VaultRestoreOutcome.failed, restored: 0);
    }
    if (wrap == null) return (outcome: VaultRestoreOutcome.noBackup, restored: 0);
    final bk = await openWrap(wrap, passphrase);
    if (bk == null) return (outcome: VaultRestoreOutcome.wrongPassphrase, restored: 0);
    await _kv.write(keySlot, base64Encode(bk));
    await _kv.write(onSlot, '1');
    final have = {for (final d in await local.list()) d['backup_id']};
    var n = 0;
    try {
      for (final s in await backend.sealedDocs()) {
        final sid = s['id'];
        if (sid is! int || have.contains(sid)) continue;
        final det = s['details'];
        final meta = VaultE2E.openBox(bk, det is Map ? '${det['box'] ?? ''}' : '');
        if (meta == null) continue; // not a backup copy (other lock)
        Uint8List? file;
        if (s['file_url'] != null) {
          file = await VaultE2E.openDocFile(meta, await backend.download(sid));
          if (file == null) continue;
        }
        final saved = await local.add(
          {
            'title': meta['title'] ?? '',
            'note': meta['note'] ?? '',
            'details': meta['details'] is Map ? meta['details'] : <String, dynamic>{},
            'doc_type': meta['doc_type'] ?? 'other',
            'expiry_date': meta['expiry'],
            'expiry_alerts': meta['expiry_alerts'] != false,
          },
          file,
          backupId: sid,
        );
        if (saved != null) n++;
      }
    } catch (_) {
      return (outcome: VaultRestoreOutcome.failed, restored: n);
    }
    return (outcome: VaultRestoreOutcome.restored, restored: n);
  }
}
