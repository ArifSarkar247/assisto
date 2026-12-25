// cctv-a (owner decision 016, 24 Dec): "Save to phone" for an alert clip.
// The clip is decrypted ON this phone (JPEG frames); saving turns the frames
// into one animated GIF (plays in every gallery, no video encoder needed) and
// hands it to the phone's gallery (MediaStore Pictures/Assisto, Android 10+;
// older phones: 'unsupported' -> the caller offers Share). Only on the
// owner's / viewer's own tap; never automatic.
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/foundation.dart';
import 'package:image/image.dart' as img;
import 'package:path_provider/path_provider.dart';

import '../messaging/msg_native.dart';
import 'clip_crypto.dart';

/// (clip, eventId) -> 'ok' | 'unsupported' | 'error' (the GIF file's path is
/// not returned: the gallery owns the saved copy).
typedef CashClipSaver = Future<String> Function(CashClip clip, int eventId);

/// Frames -> an animated GIF (frames wider than [maxW] are scaled down so a
/// 2 GB phone stays fast). Pure; runs in an isolate via [compute].
Uint8List clipToGif(List<Uint8List> frames, double fps, {int maxW = 640}) {
  final enc = img.GifEncoder(
      delay: (100 / (fps <= 0 ? 5 : fps)).round().clamp(2, 100),
      repeat: 0,
      quantizerType: img.QuantizerType.octree); // fast on 2 GB phones
  var n = 0;
  for (final f in frames) {
    img.Image? d;
    try {
      d = img.decodeJpg(f);
    } catch (_) {
      d = null; // a damaged frame is skipped, never a crash
    }
    if (d == null) continue;
    if (d.width > maxW) d = img.copyResize(d, width: maxW);
    enc.addFrame(d);
    n++;
  }
  if (n == 0) throw StateError('no_frames');
  return enc.finish() ?? (throw StateError('gif_failed'));
}

Uint8List _gifJob((List<Uint8List>, double) a) => clipToGif(a.$1, a.$2);

/// The real saver: GIF in a background isolate -> a temp file -> gallery.
Future<String> saveCashClipToPhone(CashClip clip, int eventId) async {
  try {
    final gif = await compute(_gifJob, (clip.frames, clip.fps));
    final dir = await getTemporaryDirectory();
    final name = 'assisto_alert_$eventId.gif';
    final f = File('${dir.path}/$name');
    await f.writeAsBytes(gif, flush: true);
    final r = await MsgNative.saveToPhone(f.path, 'image/gif', name);
    try {
      await f.delete(); // the gallery has its own copy now
    } catch (_) {}
    return r;
  } catch (_) {
    return 'error';
  }
}
