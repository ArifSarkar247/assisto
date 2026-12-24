// rel-39 — plaintext copies of vault documents that MUST touch the disk
// (share to another app, "open with", the camera/gallery pick before upload)
// live in ONE folder and never outlive their use: each is deleted right after
// the hand-off, and the whole folder (plus the loose `vault_*` files older
// builds left in the cache) is swept when the vault opens and at sign-out.
// The vault's own claim — "nothing plaintext is kept on the phone" — holds.
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/foundation.dart' show visibleForTesting;
import 'package:path_provider/path_provider.dart';

class VaultTemp {
  VaultTemp._();

  /// Tests point this at a temp folder (no path_provider channel there).
  @visibleForTesting
  static Future<Directory> Function() baseDir = getTemporaryDirectory;

  static const folder = 'vault_plain';

  static Future<Directory> _dir() async {
    final d = Directory('${(await baseDir()).path}/$folder');
    if (!await d.exists()) await d.create(recursive: true);
    return d;
  }

  static String extFor(String mime) => switch (mime) {
        'image/jpeg' => '.jpg',
        'image/png' => '.png',
        'image/webp' => '.webp',
        'application/pdf' => '.pdf',
        _ => '.bin',
      };

  /// A short-lived plaintext copy; delete it with [discard] after the hand-off.
  static Future<File> write(String stem, Uint8List bytes, String mime) async {
    final d = await _dir();
    final f = File('${d.path}/${stem}_${DateTime.now().microsecondsSinceEpoch}${extFor(mime)}');
    await f.writeAsBytes(bytes, flush: true);
    return f;
  }

  /// Best-effort delete (never throws).
  static Future<void> discard(String? path) async {
    if (path == null) return;
    try {
      final f = File(path);
      if (await f.exists()) await f.delete();
    } catch (_) {}
  }

  /// A picked camera/gallery photo is a plaintext copy in the app cache:
  /// once uploaded (or sealed) it goes — only files inside the app's own
  /// temp/cache folder, never a user's gallery original.
  static Future<void> discardPicked(String? path) async {
    if (path == null) return;
    try {
      final base = (await baseDir()).path; // Android: the app's cacheDir
      if (path.startsWith('$base/')) await discard(path);
    } catch (_) {}
  }

  /// Everything plaintext the vault ever wrote: the folder + legacy loose
  /// `vault_<id>.jpg` / `vault_view_<ts>` files. Never throws.
  static Future<int> sweep() async {
    var n = 0;
    try {
      final base = await baseDir();
      final d = Directory('${base.path}/$folder');
      if (await d.exists()) {
        await for (final e in d.list()) {
          try {
            await e.delete(recursive: true);
            n++;
          } catch (_) {}
        }
      }
      await for (final e in base.list()) {
        final name = e.uri.pathSegments.where((s) => s.isNotEmpty).last;
        if (e is File && RegExp(r'^vault_(view_)?\d+(\.jpg)?$').hasMatch(name)) {
          try {
            await e.delete();
            n++;
          } catch (_) {}
        }
      }
    } catch (_) {}
    return n;
  }
}
