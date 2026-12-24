// cctvbox — Dart side of the Guard Box video decoder (IpCamDecoder.kt on the
// "com.assisto/guardbox" channel) + the pure feeding rules.
import 'dart:typed_data';

import 'package:flutter/services.dart';

import 'rtsp_client.dart';

/// One decoded picture.
class IpFrame {
  final Uint8List jpeg;
  final Uint8List gray; // gw x gh luminance, row stride = gw
  final int gw, gh, w, h;
  const IpFrame(this.jpeg, this.gray, this.gw, this.gh, this.w, this.h);
}

/// The decoder seam (tests inject a fake; the app uses [NativeIpDecoder]).
abstract class IpDecoder {
  Future<bool> available();
  Future<String?> open(String mime, List<Uint8List> csd); // null = ok, else error
  Future<bool> feed(Uint8List au, int ptsUs);
  Future<IpFrame?> grab({int gw = 160, int maxW = 640, int quality = 70, int timeoutMs = 3000});
  Future<void> close();
}

/// cctvgrid-b: a decoder that can be opened on the phone's SOFTWARE codec
/// instead of the hardware one (see [shouldUseSoftware]).
abstract class SoftwareChoice {
  bool get software;
  set software(bool v);

  /// The codec the last open got (e.g. "c2.android.avc.decoder"), '' unknown.
  String get codecName;
}

/// cctvgrid-b: when a small picture's decoder cannot keep up (its backlog
/// overflowed) the tile reopens on the phone's software decoder ONCE, at the
/// next key picture. Measured on the 2 GB emulator: its hardware path
/// (c2.goldfish.h264.decoder, ByteBuffer output) fed ~14 pictures a second
/// for ALL tiles together, so every tile fell to key pictures only (CI
/// 51637072840). A small (sub-stream) picture is cheap in software and a
/// cheap phone's hardware decoder is often limited in how many cameras it
/// can decode at once; a big picture (main stream, [allowed] false) never
/// switches — software HD on a 2 GB phone would be slower still.
bool shouldUseSoftware({required bool allowed, required bool software, required bool overflow}) =>
    allowed && overflow && !software;

class NativeIpDecoder implements IpDecoder, SoftwareChoice {
  static const _ch = MethodChannel('com.assisto/guardbox');
  String lastError = '';

  /// cctv-accuracy: the native decoder SLOT (one per LAN-grid tile; the
  /// Guard Box keeps the default 'guard').
  final String id;
  NativeIpDecoder({this.id = 'guard'});

  @override
  bool software = false;
  @override
  String codecName = '';

  @override
  Future<bool> available() async {
    try {
      return await _ch.invokeMethod<bool>('decAvailable') == true;
    } catch (_) {
      return false; // an older build without the decoder
    }
  }

  Future<Map<String, dynamic>?> _call(String m, [Map<String, dynamic>? a]) async {
    try {
      final r = await _ch.invokeMapMethod<String, dynamic>(m, {...?a, 'id': id});
      if (r != null && r['ok'] != true) lastError = (r['error'] ?? '').toString();
      return r;
    } catch (e) {
      lastError = e.runtimeType.toString();
      return null;
    }
  }

  @override
  Future<String?> open(String mime, List<Uint8List> csd) async {
    final r = await _call('decOpen', {'mime': mime, 'csd': csd, if (software) 'sw': true});
    if (r?['ok'] == true) codecName = (r?['codec'] ?? '').toString();
    return r?['ok'] == true ? null : (lastError.isEmpty ? 'open' : lastError);
  }

  @override
  Future<bool> feed(Uint8List au, int ptsUs) async =>
      (await _call('decFeed', {'data': au, 'pts': ptsUs}))?['ok'] == true;

  @override
  Future<IpFrame?> grab({int gw = 160, int maxW = 640, int quality = 70, int timeoutMs = 3000}) async {
    final r = await _call('decGrab', {'gw': gw, 'maxW': maxW, 'q': quality, 'timeoutMs': timeoutMs});
    if (r == null || r['ok'] != true) return null;
    final j = r['jpeg'], g = r['gray'];
    if (j is! Uint8List || g is! Uint8List) return null;
    return IpFrame(
      j,
      g,
      (r['gw'] as num).toInt(),
      (r['gh'] as num).toInt(),
      (r['w'] as num).toInt(),
      (r['h'] as num).toInt(),
    );
  }

  @override
  Future<void> close() async {
    await _call('decClose');
  }
}

/// Which access units reach the decoder. An old phone that cannot keep up
/// drops to "key pictures only" (about one picture every 1-4 s from most
/// cameras) instead of falling minutes behind:
///   * a backlog over [maxBacklog] -> drop everything until the next key
///     picture (a P-picture without its reference would decode as garbage);
///   * [lowPowerAfter] such drops within 60 s -> key pictures only from then.
class FeedGate {
  final int maxBacklog;
  final int lowPowerAfter;

  /// cctvgrid-b: null (Guard Box, unchanged) = "key pictures only" stays on
  /// for the whole session. Set (the LAN grid) = after this long the gate
  /// tries every picture again; overflowing again soon doubles the wait (at
  /// most [maxRecover]). A short start-up rush (several cameras and decoders
  /// starting at once) then no longer leaves a tile at one picture every
  /// 2 s for good (CI 47624534519: 0.5 fps per tile).
  final Duration? recoverAfter;
  final Duration maxRecover;
  bool waitKey = true; // the decoder starts on a key picture
  bool keyOnly;
  int dropped = 0;
  int recoveries = 0;
  DateTime? _keyOnlySince;
  Duration? _wait;
  final _overflows = <DateTime>[];
  FeedGate({
    this.maxBacklog = 20,
    this.lowPowerAfter = 3,
    this.keyOnly = false,
    this.recoverAfter,
    this.maxRecover = const Duration(minutes: 4),
  });

  /// [backlog] = units already waiting. True = feed this one.
  bool accept(AccessUnit au, int backlog, {DateTime? now}) {
    if (backlog >= maxBacklog) {
      final t = now ?? DateTime.now();
      _overflows
        ..add(t)
        ..removeWhere((e) => t.difference(e) > const Duration(seconds: 60));
      if (_overflows.length >= lowPowerAfter && !keyOnly) {
        keyOnly = true;
        _keyOnlySince = t;
        final r = recoverAfter;
        if (r != null) {
          final w = _wait == null ? r : _wait! * 2;
          _wait = w > maxRecover ? maxRecover : w;
        }
      }
      waitKey = true;
      dropped++;
      return false;
    }
    if (au.key) {
      waitKey = false;
      final since = _keyOnlySince, w = _wait;
      if (keyOnly && since != null && w != null) {
        final t = now ?? DateTime.now();
        if (t.difference(since) >= w) {
          // try every picture again, starting at this key picture
          keyOnly = false;
          _keyOnlySince = null;
          _overflows.clear();
          recoveries++;
        }
      }
      return true;
    }
    if (waitKey || keyOnly) {
      dropped++;
      return false;
    }
    return true;
  }

  /// The decoder failed: restart from the next key picture.
  void restart() => waitKey = true;
}
