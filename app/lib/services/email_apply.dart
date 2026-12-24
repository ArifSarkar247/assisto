import 'dart:io';

import 'package:flutter/services.dart';
import 'package:path_provider/path_provider.dart';

/// mock07 (owner mockup 07_job_apply_cv): hand an application WITH the CV
/// PDF to the phone's own email app. `mailto:` cannot carry a file, so
/// Android gets an ACTION_SEND intent through the native channel
/// "com.assisto/email_apply" (android_overlay …/career/EmailApplyChannel.kt):
/// Gmail when installed, otherwise the chooser limited to email apps. The
/// user presses Send — Assisto never sends anything itself.
class EmailApply {
  EmailApply._();

  static const channel = MethodChannel('com.assisto/email_apply');

  /// What the phone answered: gmail / chooser = the email app is open with
  /// the CV attached; noEmailApp = no email app on this phone; unavailable =
  /// no native support (iOS, an old build, a broken channel) or the file was
  /// refused -> the caller falls back to a plain mailto (no attachment).
  static const gmail = 'gmail', chooser = 'chooser', noEmailApp = 'no_email_app', unavailable = 'unavailable';

  /// Is Gmail installed? false when unknown (the button then says "email app").
  static Future<bool> hasGmail() async {
    if (!Platform.isAndroid) return false;
    try {
      final r = await channel.invokeMapMethod<String, dynamic>('info');
      return r?['gmail'] == true;
    } catch (_) {
      return false;
    }
  }

  static Future<String> send({
    required String to,
    required String subject,
    required String body,
    required String path,
  }) async {
    try {
      final r = await channel.invokeMethod<String>('send', {
        'to': to.trim(),
        'subject': subject,
        'body': body,
        'path': path,
      });
      return switch (r) {
        gmail || chooser || noEmailApp => r!,
        _ => unavailable,
      };
    } catch (_) {
      return unavailable;
    }
  }

  /// "Rahim Uddin" -> "Rahim_Uddin_CV.pdf". Letters/digits of any script are
  /// kept; anything else becomes "_". Empty -> "CV.pdf".
  static String fileName(String name) {
    final base = name
        .trim()
        .replaceAll(RegExp(r'[^\p{L}\p{N}\p{M}]+', unicode: true), '_')
        .replaceAll(RegExp(r'_+'), '_')
        .replaceAll(RegExp(r'^_|_$'), '');
    final cut = base.runes.length > 40 ? String.fromCharCodes(base.runes.take(40)) : base;
    return cut.isEmpty ? 'CV.pdf' : '${cut}_CV.pdf';
  }

  /// Writes the PDF where the native side may share it from
  /// (<cache>/share_plus/, served by share_plus's FileProvider).
  static Future<File> writeCv(List<int> bytes, String fileName) async {
    final dir = Directory('${(await getTemporaryDirectory()).path}/share_plus');
    await dir.create(recursive: true);
    final f = File('${dir.path}/$fileName');
    await f.writeAsBytes(bytes, flush: true);
    return f;
  }

  /// A real PDF (not an error page saved as .pdf).
  static bool looksLikePdf(List<int> bytes) =>
      bytes.length > 4 && bytes[0] == 0x25 && bytes[1] == 0x50 && bytes[2] == 0x44 && bytes[3] == 0x46;
}
