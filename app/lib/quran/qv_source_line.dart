import '../l10n/app_localizations.dart';

/// design-1-batch-b (owner 39): one source line per licensed text, never
/// "QuranEnc.com · QuranEnc.com". The publisher string from the server may
/// already name QuranEnc.com (e.g. "Noor International Center ·
/// QuranEnc.com"); repeated parts are dropped and the template's own
/// "QuranEnc.com" is left out when the publisher already carries it. The
/// publisher's words are kept as sent, only duplicates are removed.
String qvSourceLine(AppLocalizations t, String publisher, String version) {
  final seen = <String>{};
  final parts = <String>[];
  for (final raw in publisher.split('·')) {
    final p = raw.trim();
    if (p.isEmpty) continue;
    if (seen.add(p.toLowerCase())) parts.add(p);
  }
  final pub = parts.join(' · ');
  return pub.toLowerCase().contains('quranenc.com') ? t.qvSourceQeOwn(pub, version) : t.qvSourceQe(pub, version);
}
