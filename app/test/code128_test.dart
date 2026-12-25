// tracker-wizard: the pure-Dart CODE 128 reader behind "Scan the barcode"
// (tracker labels print the IMEI / device ID as a 1-D barcode).
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/widgets/code128.dart';
import 'package:assisto/widgets/qr_scan_view.dart';

/// A scan line: quiet zone, the modules at [px] pixels each, quiet zone,
/// with a little sensor noise and a soft edge.
List<int> _line(List<int> widths, {double px = 3, int noise = 18}) {
  final out = <int>[];
  void put(int v, int n) {
    for (var i = 0; i < n; i++) {
      out.add((v + ((out.length * 7919) % (2 * noise + 1)) - noise).clamp(0, 255));
    }
  }

  put(225, 40);
  var dark = true;
  var acc = 0.0;
  for (final w in widths) {
    final start = acc.round();
    acc += w * px;
    put(dark ? 30 : 225, acc.round() - start);
    dark = !dark;
  }
  put(225, 40);
  return out;
}

void main() {
  test('the table is the standard one: 107 unique patterns, 11 modules, even bars', () {
    expect(kCode128Patterns.length, 107);
    expect(kCode128Patterns.toSet().length, 107);
    for (final p in kCode128Patterns.take(106)) {
      final w = p.split('').map(int.parse).toList();
      expect(w.reduce((a, b) => a + b), 11, reason: p);
      expect((w[0] + w[2] + w[4]) % 2, 0, reason: p);
    }
    expect(kCode128Patterns.last, '2331112');
  });

  test('reads a SinoTrack 10-digit ID and a long digit run (set C)', () {
    expect(decodeCode128Line(_line(code128EncodeDigitsForTest('9170012345'))), '9170012345');
    expect(decodeCode128Line(_line(code128EncodeDigitsForTest('3593390770039150'))),
        '3593390770039150');
  });

  test('a 15-digit IMEI: 14 digits in set C, CODE B, the last digit in set B', () {
    // start C, 7 pairs, CODE B (100), '5' in set B (= 53 - 32 = 21), check, stop
    final codes = [105, 35, 93, 39, 7, 70, 3, 91, 100, 21];
    var sum = codes.first;
    for (var k = 1; k < codes.length; k++) {
      sum += k * codes[k];
    }
    final widths = <int>[];
    for (final c in [...codes, sum % 103, 106]) {
      widths.addAll(kCode128Patterns[c].split('').map(int.parse));
    }
    expect(decodeCode128Line(_line(widths)), '359339077003915');
  });

  test('reads upside down and at another scale', () {
    final w = code128EncodeDigitsForTest('8160528336');
    expect(decodeCode128Line(_line(w, px: 2.4).reversed.toList()), '8160528336');
    expect(decodeCode128Line(_line(w, px: 5)), '8160528336');
  });

  test('a corrupted symbol fails the checksum (never a wrong ID)', () {
    final w = code128EncodeDigitsForTest('9170012345');
    // swap one data symbol (positions 6..11 = the first data pair) for another
    final bad = [...w];
    final other = kCode128Patterns[18].split('').map(int.parse).toList();
    bad.replaceRange(6, 12, other);
    expect(decodeCode128Line(_line(bad)), isNull);
    expect(decodeCode128Line(List<int>.filled(300, 200)), isNull);
  });

  test('a camera frame: the barcode is found on a middle line, either direction', () {
    const width = 400, height = 300;
    final row = _line(code128EncodeDigitsForTest('9170012345'), px: 3);
    final bytes = Uint8List(width * height)..fillRange(0, width * height, 225);
    for (var y = 100; y < 200; y++) {
      for (var x = 0; x < row.length && x < width; x++) {
        bytes[y * width + x] = row[x];
      }
    }
    expect(decodeBarcodeFrame(YFrame(bytes, width, height, width)), '9170012345');
    // rotated 90 degrees (portrait phone, sideways sensor)
    final rot = Uint8List(height * width)..fillRange(0, height * width, 225);
    for (var x = 120; x < 180; x++) {
      for (var y = 0; y < row.length && y < width; y++) {
        rot[y * height + x] = row[y];
      }
    }
    expect(decodeBarcodeFrame(YFrame(rot, height, width, height)), '9170012345');
  });
}
