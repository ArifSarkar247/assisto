// e2e-49-31: the bundled Tanzil / Pickthall texts are gzip files
// (assets/quran/*.txt.gz, verbatim inside). On Android the Quran page said
// "Could not open the Quran text on this phone" every time (emulator run
// 49447627387: `Unable to load asset: "assets/quran/quran-simple.txt.gz"`):
// the Android build unpacks `*.gz` assets and drops the `.gz` suffix, so the
// phone holds the SAME text, already unpacked, as `*.txt`. Read whichever is
// there; the text itself is never changed.
import 'dart:convert';
import 'dart:io' show gzip;
import 'dart:typed_data' show Uint8List;

import 'package:flutter/foundation.dart' show debugPrint;
import 'package:flutter/services.dart' show rootBundle;

/// The asset's bytes and whether they are still gzip-packed.
typedef GzAsset = ({Uint8List bytes, bool gz});

Future<Uint8List> _bytes(String asset) async {
  final bd = await rootBundle.load(asset);
  return bd.buffer.asUint8List(bd.offsetInBytes, bd.lengthInBytes);
}

/// Loads `x.txt.gz`, or — when the build unpacked it — `x.txt`.
Future<GzAsset> loadGzAsset(String asset) async {
  try {
    final b = await _bytes(asset);
    // gzip magic 1f 8b: some builds keep the name but store it unpacked
    return (bytes: b, gz: b.length > 2 && b[0] == 0x1f && b[1] == 0x8b);
  } catch (e) {
    if (!asset.endsWith('.gz')) rethrow;
    final plain = asset.substring(0, asset.length - 3);
    debugPrint('quran: $asset not in this build ($e); reading the unpacked $plain');
    final b = await _bytes(plain);
    return (bytes: b, gz: b.length > 2 && b[0] == 0x1f && b[1] == 0x8b);
  }
}

/// The text of a [loadGzAsset] result (safe to call in a background isolate).
String gzAssetText(GzAsset a) => utf8.decode(a.gz ? gzip.decode(a.bytes) : a.bytes);
