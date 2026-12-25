// tracker-wizard: a small pure-Dart CODE 128 reader for the 1-D barcode on
// GPS-tracker labels (IMEI / device ID). zxing2 (already in the app) reads QR
// only, and the owner rule is no new native scanner plugin — so the camera
// frames QrScanView already streams are also read here, a few lines at a
// time. Patterns = the standard Code 128 table (identical to zxing's
// Code128Reader.CODE_PATTERNS, checked 24 Dec 2026). Pure: unit-tested.

/// Bar/space module widths of symbols 0..105, then STOP (106, 7 elements).
const List<String> kCode128Patterns = [
  '212222', '222122', '222221', '121223', '121322', '131222', '122213', '122312', '132212', '221213', //
  '221312', '231212', '112232', '122132', '122231', '113222', '123122', '123221', '223211', '221132',
  '221231', '213212', '223112', '312131', '311222', '321122', '321221', '312212', '322112', '322211',
  '212123', '212321', '232121', '111323', '131123', '131321', '112313', '132113', '132311', '211313',
  '231113', '231311', '112133', '112331', '132131', '113123', '113321', '133121', '313121', '211331',
  '231131', '213113', '213311', '213131', '311123', '311321', '331121', '312113', '312311', '332111',
  '314111', '221411', '431111', '111224', '111422', '121124', '121421', '141122', '141221', '112214',
  '112412', '122114', '122411', '142112', '142211', '241211', '221114', '413111', '241112', '134111',
  '111242', '121142', '121241', '114212', '124112', '124211', '411212', '421112', '421211', '212141',
  '214121', '412121', '111143', '111341', '131141', '114113', '114311', '411113', '411311', '113141',
  '114131', '311141', '411131', '211412', '211214', '211232', '2331112',
];

const _startA = 103, _startB = 104, _startC = 105, _stop = 106;

final Map<String, int> _byPattern = {
  for (var i = 0; i < kCode128Patterns.length; i++) kCode128Patterns[i]: i,
};

/// Run lengths of one scan line: [dark, light, dark, ...] starting at the
/// first dark run (the quiet zone before it is dropped). null = no contrast.
List<int>? code128Runs(List<int> lum) {
  if (lum.length < 40) return null;
  var lo = 255, hi = 0;
  for (final v in lum) {
    if (v < lo) lo = v;
    if (v > hi) hi = v;
  }
  if (hi - lo < 40) return null;
  final t = (lo + hi) ~/ 2;
  final runs = <int>[];
  var i = 0;
  while (i < lum.length && lum[i] >= t) {
    i++;
  }
  if (i == lum.length) return null;
  var dark = true, n = 0;
  for (; i < lum.length; i++) {
    final d = lum[i] < t;
    if (d == dark) {
      n++;
    } else {
      runs.add(n);
      dark = d;
      n = 1;
    }
  }
  if (dark) runs.add(n); // a trailing light run is the quiet zone
  return runs;
}

int? _symbol(List<int> runs, int at, int elements) {
  if (at + elements > runs.length) return null;
  var total = 0;
  for (var k = 0; k < elements; k++) {
    total += runs[at + k];
  }
  final modules = elements == 7 ? 13 : 11;
  final unit = total / modules;
  if (unit < 1.0) return null;
  final b = StringBuffer();
  var sum = 0;
  for (var k = 0; k < elements; k++) {
    final w = (runs[at + k] / unit).round().clamp(1, 4);
    sum += w;
    b.write(w);
  }
  if (sum != modules) return null;
  return _byPattern[b.toString()];
}

String? _decodeFrom(List<int> runs, int at) {
  final start = _symbol(runs, at, 6);
  if (start == null || start < _startA || start > _startC) return null;
  final codes = <int>[start];
  var i = at + 6;
  while (true) {
    if (_symbol(runs, i, 7) == _stop) break;
    final c = _symbol(runs, i, 6);
    if (c == null || c >= _startA) return null;
    codes.add(c);
    i += 6;
    if (codes.length > 60) return null;
  }
  if (codes.length < 3) return null; // start + at least one data + checksum
  final check = codes.removeLast();
  var sum = codes.first;
  for (var k = 1; k < codes.length; k++) {
    sum += k * codes[k];
  }
  if (sum % 103 != check) return null;
  var set = start == _startA ? 'A' : (start == _startB ? 'B' : 'C');
  final out = StringBuffer();
  var shift = false;
  for (final c in codes.skip(1)) {
    final cur = shift ? (set == 'A' ? 'B' : 'A') : set;
    shift = false;
    if (cur == 'C') {
      if (c < 100) {
        out.write(c.toString().padLeft(2, '0'));
      } else if (c == 100) {
        set = 'B';
      } else if (c == 101) {
        set = 'A';
      } // 102 = FNC1: ignored
      continue;
    }
    if (c < 96) {
      if (cur == 'B') {
        out.writeCharCode(c + 32);
      } else {
        out.writeCharCode(c < 64 ? c + 32 : c - 64);
      }
    } else if (c == 98) {
      shift = true;
    } else if (c == 99) {
      set = 'C';
    } else if (c == 100) {
      set = cur == 'A' ? 'B' : set; // CODE B (in A) / FNC4 (in B, ignored)
    } else if (c == 101) {
      set = cur == 'B' ? 'A' : set; // CODE A (in B) / FNC4 (in A, ignored)
    }
  }
  final s = out.toString();
  return s.isEmpty ? null : s;
}

/// The text of a Code 128 barcode crossed by one scan line (either
/// direction), or null.
String? decodeCode128Line(List<int> lum) {
  for (final line in [lum, lum.reversed.toList()]) {
    final runs = code128Runs(line);
    if (runs == null) continue;
    for (var at = 0; at + 6 <= runs.length; at += 2) {
      final s = _decodeFrom(runs, at);
      if (s != null) return s;
    }
  }
  return null;
}

/// Module pattern of [digits] (even length) as Code 128 set C — tests only.
List<int> code128EncodeDigitsForTest(String digits) {
  final codes = <int>[_startC];
  for (var i = 0; i + 1 < digits.length; i += 2) {
    codes.add(int.parse(digits.substring(i, i + 2)));
  }
  var sum = codes.first;
  for (var k = 1; k < codes.length; k++) {
    sum += k * codes[k];
  }
  codes
    ..add(sum % 103)
    ..add(_stop);
  final widths = <int>[];
  for (final c in codes) {
    widths.addAll(kCode128Patterns[c].split('').map(int.parse));
  }
  return widths;
}
