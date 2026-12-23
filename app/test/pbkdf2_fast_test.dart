// speed4252: Pbkdf2.derive (crypto/e2e.dart) now compresses the HMAC pads
// once and runs each later iteration as two single-block SHA-256
// compressions. Its output must stay bit-for-bit PBKDF2-HMAC-SHA256: every
// vector below was computed with Python's hashlib.pbkdf2_hmac (empty key,
// 64- and 65-byte keys, a 360-byte Bangla passphrase, multi-block lengths,
// and the encrypted backup's own 120 000-iteration case).
import 'dart:convert';
import 'dart:typed_data';

import 'package:assisto/crypto/e2e.dart' show Pbkdf2;
import 'package:flutter_test/flutter_test.dart';

String _hex(List<int> b) => b.map((x) => x.toRadixString(16).padLeft(2, '0')).join();

void main() {
  final cases = <(List<int>, List<int>, int, int, String)>[
    (utf8.encode('password'), utf8.encode('salt'), 1, 32,
        '120fb6cffcf8b32c43e7225256c4f837a86548c92ccc35480805987cb70be17b'),
    (utf8.encode('password'), utf8.encode('salt'), 2, 32,
        'ae4d0c95af6b46d32d0adff928f06dd02a303f8ef3c251dfd6e2d85a95474c43'),
    (utf8.encode('password'), utf8.encode('salt'), 4096, 32,
        'c5e478d59288c841aa530db6845c4c8d962893a001ce4e11a4963873aa98134a'),
    (const <int>[], const <int>[], 1, 32,
        'f7ce0b653d2d72a4108cf5abe912ffdd777616dbbb27a70e8204f3ae2d0f6fad'),
    (List<int>.filled(64, 0x78), List<int>.generate(16, (i) => i), 3, 64,
        'dd8291ebd0a6836172ecafd382ceb81667d325856bb2557b4d335db1fb3c1f57'
            '160743d879cba08afeec5aefb71bf66047e0dab8829f3232e7a648cfe31137a0'),
    (List<int>.filled(65, 0x79), List<int>.generate(100, (i) => i), 1000, 33,
        '2d2eae3212f488dcd31658d9abf921a734b378037080b3b98b69ebb569c22d5525'),
    (utf8.encode('পাসওয়ার্ড' * 12), List<int>.filled(16, 0), 777, 100,
        '2edf49fa0334d7bdfd6139e1d75130260796963e73494eca94df318aa6489d9e'
            'eca889962bfb97f867f82d658c5d8d851f05167f2b7027c8518f56d1a96e04bf'
            '2847561fc6c0d524f022e70e43886d81276a66dc6878bf85389b23f7fd5cba04'
            '3ff16f18'),
    (utf8.encode('correct horse 42'), List<int>.generate(16, (i) => i * 7 + 1), 120000, 32,
        '83607c54717a5667ca8dc13695287c55f64e4064f43e9ba9129652714a052ad1'),
  ];
  for (final (i, c) in cases.indexed) {
    test('PBKDF2-HMAC-SHA256 vector $i (c=${c.$3}, dkLen=${c.$4})', () {
      final got = Pbkdf2.derive(c.$1, Uint8List.fromList(c.$2), c.$3, c.$4);
      expect(got.length, c.$4);
      expect(_hex(got), c.$5);
    });
  }
}
