// rel-40 (board row 40, reliability): the Service guide's offline copy.
//
// Two bugs this fixes (the screen still looks exactly the same):
//  * a successful but EMPTY answer (a server hiccup, a half-deployed data
//    file) overwrote the last good copy — the next offline open had nothing;
//  * the copy had no language: a user who switched English -> Bangla and
//    then went offline was shown the old English guides. The server answers
//    in the user's language, so the copy is now kept per language (the old
//    single copy is still read as the last resort, as before).
import 'dart:convert';

import '../state.dart' show Settings;
import 'guide_data.dart';

/// The old single copy (read only, never written any more).
const String kGuideCacheLegacyKey = 'guide_cache_v21';

String guideCacheKey(String lang) => '${kGuideCacheLegacyKey}_${lang == 'en' ? 'en' : 'bn'}';

class GuideLoad {
  final GuideData? data; // null = nothing fresh and no copy on the phone
  final bool fromCache;
  const GuideLoad(this.data, this.fromCache);
}

/// Fresh from the server when it answers with guides (and keep that copy);
/// otherwise this language's copy, then the old copy. Never throws.
Future<GuideLoad> loadGuide(
    Future<Map<String, dynamic>> Function() fetch, String lang) async {
  GuideData? fresh;
  try {
    fresh = GuideData.fromJson(await fetch());
  } catch (_) {
    fresh = null;
  }
  if (fresh != null && !fresh.isEmpty) {
    try {
      await Settings.setString(guideCacheKey(lang), jsonEncode(fresh.toJson()));
    } catch (_) {}
    return GuideLoad(fresh, false);
  }
  final copy = await readGuideCache(lang);
  if (copy != null) return GuideLoad(copy, true);
  // an honest empty answer with no copy at all is shown as it is
  return GuideLoad(fresh, false);
}

Future<GuideData?> readGuideCache(String lang) async {
  for (final k in [guideCacheKey(lang), kGuideCacheLegacyKey]) {
    try {
      final raw = await Settings.getString(k);
      if (raw == null || raw.isEmpty) continue;
      final d = GuideData.fromJson(jsonDecode(raw) as Map<String, dynamic>);
      if (!d.isEmpty) return d;
    } catch (_) {/* a broken copy is skipped, never a crash */}
  }
  return null;
}
