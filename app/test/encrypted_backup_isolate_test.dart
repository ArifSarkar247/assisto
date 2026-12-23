// speed4252: the encrypted backup's key derivation + seal / open run in a
// background isolate (the screen no longer freezes). This pins that the work
// done there is unchanged: PBKDF2-HMAC-SHA256 at 120 000 iterations with a
// 32-byte output and ChaCha20-Poly1305 sealing. The bundle opens with the
// right passphrase only, a tampered bundle never opens, and the manifest
// still says 120k.
import 'dart:convert';
import 'dart:typed_data';

import 'package:assisto/crypto/e2e.dart' show ChaCha20Poly1305, Pbkdf2;
import 'package:assisto/screens/encrypted_backup_screen.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final salt = Uint8List.fromList(List<int>.generate(16, (i) => i * 7 + 1));
  final nonce = Uint8List.fromList(List<int>.generate(12, (i) => 200 - i));
  const raw = '{"user":{"name":"Sumi"},"memories":[1,2,3],"audit":[{"a":1}]}';
  const created = '2026-12-23T06:00:00.000Z';

  test('seal in the isolate = the same primitives and cost; opens back', () async {
    final s = await debugSealBackup(raw, 'correct horse 42', salt, nonce, created);
    final obj = jsonDecode(utf8.decode(base64Decode(s.bundleText))) as Map<String, dynamic>;
    final m = obj['manifest'] as Map<String, dynamic>;
    expect(m['kdf'], 'pbkdf2-hmac-sha256');
    expect(m['kdf_iters'], 120000); // never weakened for speed
    expect(m['aead'], 'chacha20-poly1305');
    expect(m['created_at'], created);
    expect(m['item_count'], 4);
    expect(s.items, 4);
    // the ciphertext is exactly what the UI-thread code produced before
    final key = Pbkdf2.derive(utf8.encode('correct horse 42'), salt, 120000, 32);
    final want = ChaCha20Poly1305.encrypt(key, nonce, Uint8List.fromList(utf8.encode(raw)));
    expect(obj['ct'], base64Encode(want));
    expect(s.cipherLen, want.length);
    expect(RegExp(r'^[A-Z2-9]{4}-[A-Z2-9]{4}-[A-Z2-9]{4}$').hasMatch(s.code), isTrue);

    final ok = await debugOpenBackup(s.bundleText, 'correct horse 42');
    expect(ok.error, isNull);
    expect(ok.preview, raw);
    expect(ok.items, 4);
  });

  test('wrong passphrase / tampered / weak-KDF bundles never open', () async {
    final s = await debugSealBackup(raw, 'correct horse 42', salt, nonce, created);
    expect((await debugOpenBackup(s.bundleText, 'wrong pass')).error, 'wrong_pass');
    expect((await debugOpenBackup('not a bundle', 'x')).error, 'bad');
    final obj = jsonDecode(utf8.decode(base64Decode(s.bundleText))) as Map<String, dynamic>;
    (obj['manifest'] as Map<String, dynamic>)['kdf_iters'] = 1000;
    final weak = base64Encode(utf8.encode(jsonEncode(obj)));
    expect((await debugOpenBackup(weak, 'correct horse 42')).error, 'bad_format');
  });
}
