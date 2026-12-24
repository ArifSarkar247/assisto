// rel-40 (board row 40, reliability): open an official link outside the app
// WITHOUT ever throwing. Uri.parse throws on a malformed link and
// canLaunchUrl / launchUrl throw a PlatformException on some phones (no
// browser, a work profile, an OEM "app blocker") — the Service guide and the
// Student corner's official links then did nothing at all and the error went
// to the crash log. Callers show their existing "could not open" message on
// false.
import 'package:flutter/foundation.dart';
import 'package:url_launcher/url_launcher.dart';

/// Swappable in tests (the real launcher needs the platform plugin).
@visibleForTesting
Future<bool> Function(Uri uri) debugExternalLauncher = _launch;

Future<bool> _launch(Uri uri) async =>
    await canLaunchUrl(uri) && await launchUrl(uri, mode: LaunchMode.externalApplication);

/// True when the link opened. A link without a scheme (or a web link
/// without a host) is not opened.
Future<bool> openExternalSafely(String url) async {
  final uri = Uri.tryParse(url.trim());
  if (uri == null || !uri.hasScheme) return false;
  if ((uri.scheme == 'https' || uri.scheme == 'http') && uri.host.isEmpty) return false;
  try {
    return await debugExternalLauncher(uri);
  } catch (_) {
    return false;
  }
}
