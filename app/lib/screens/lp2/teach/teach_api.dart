/// lpteach — the teaching engine on the phone (owner 24 Dec, inbox 004 C +
/// 006). Server contract: owner_actions/LANGUAGE_PARTNER_API.md §11. The
/// server checks every card, exercise and test; the phone only shows,
/// speaks (phone TTS, normal + slow) and listens (phone speech-to-text).
library;

import 'package:flutter/material.dart';

import '../../../api.dart';
import '../../../l10n/app_localizations.dart';
import '../../../voice/va_native.dart';
import '../../../widgets/voice_input.dart';

/// The course language of an id ("en-a1-u01-l04", "en-a1-exam-1") or a phone
/// locale ("en-GB"): "de", "en", "qur", … or "" when it cannot be told.
String ltLangOf(String idOrLocale) {
  final p = idOrLocale.split(RegExp('[-_]')).first;
  return RegExp(r'^[a-z]{2,3}$').hasMatch(p) ? p : '';
}

/// IELTS-style preparation course (course "iel", owner order 029): its entry on
/// the Language Partner IELTS card and the priced "AI feedback" button in its
/// writing and speaking tasks — mockup 85, YES with conditions (inbox 035): ON.
/// A build can still switch it off with --dart-define=LP_IELTS_PREP=false.
const bool kLpIeltsPrep = bool.fromEnvironment('LP_IELTS_PREP', defaultValue: true);

/// Words in an answer (the live counter of an IELTS-style task).
int ltWordCount(String text) => text.trim().isEmpty ? 0 : text.trim().split(RegExp(r'\s+')).length;

/// The course language's name for the lesson texts ("German", "English",
/// "this language").
String ltLangName(AppLocalizations tr, String lang) => switch (lang) {
  'de' => tr.ltLangDe,
  'en' || 'iel' => tr.ltLangEn,
  _ => tr.ltLangOther,
};

/// "in German" / "in English" / "in this language".
String ltInLang(AppLocalizations tr, String lang) => switch (lang) {
  'de' => tr.ltInLangDe,
  'en' || 'iel' => tr.ltInLangEn,
  _ => tr.ltInLangOther,
};

/// Phone voice / speech-to-text locale of a course when the server did not
/// send one (same values as the course files).
String ltTtsLocale(String lang) => switch (lang) {
  'en' || 'iel' => 'en-GB',
  'qur' => 'ar-SA',
  _ => 'de-DE',
};

String ltSttLocale(String lang) => switch (lang) {
  'en' || 'iel' => 'en-IN',
  'qur' => 'ar-SA',
  _ => 'de-DE',
};

/// Every endpoint of the engine, relative to /api/v1.
class TeachApi {
  final ApiClient api;
  const TeachApi(this.api);

  Future<Map<String, dynamic>> catalog() => api.getJson('/lp/teach/catalog');
  Future<Map<String, dynamic>> path(String lang, String level) => api.getJson('/lp/teach/path/$lang/$level');
  Future<Map<String, dynamic>> lesson(String id) => api.getJson('/lp/teach/lesson/$id');
  Future<Map<String, dynamic>> card(String lessonId, String itemId, String mode, Object? value) =>
      api.postJson('/lp/teach/card', {'lesson_id': lessonId, 'item_id': itemId, 'mode': mode, 'value': value});
  Future<Map<String, dynamic>> exercise(String lessonId, String exId, Object? answer) =>
      api.postJson('/lp/teach/exercise', {'lesson_id': lessonId, 'ex_id': exId, 'answer': answer});
  Future<Map<String, dynamic>> retryExercises(String lessonId) =>
      api.postJson('/lp/teach/exercise/retry', {'lesson_id': lessonId});
  Future<Map<String, dynamic>> task(String lessonId, String text) =>
      api.postJson('/lp/teach/task', {'lesson_id': lessonId, 'text': text});
  /// IELTS-style task: the paid AI feedback (same price as the IELTS writing/speaking check).
  Future<Map<String, dynamic>> taskAi(String lessonId, String text) =>
      api.postJson('/lp/teach/task/ai', {'lesson_id': lessonId, 'text': text});
  Future<Map<String, dynamic>> review(String lang) => api.getJson('/lp/teach/review/$lang');
  Future<Map<String, dynamic>> mistakes(String lang) => api.getJson('/lp/teach/mistakes/$lang');
  Future<Map<String, dynamic>> summary(String lang) => api.getJson('/lp/teach/summary/$lang');
  Future<Map<String, dynamic>> setGoal(String lang, int goal) => api.postJson('/lp/teach/goal/$lang', {'goal': goal});
  Future<Map<String, dynamic>> testStart(String unitId) => api.postJson('/lp/teach/test/$unitId/start');
  Future<Map<String, dynamic>> testSubmit(int attempt, Map<String, dynamic> answers) =>
      api.postJson('/lp/teach/test/$attempt/submit', {'answers': answers});
  Future<Map<String, dynamic>> exam(String id) => api.getJson('/lp/teach/exam/$id');
  Future<Map<String, dynamic>> examStart(String id, String module) =>
      api.postJson('/lp/teach/exam/$id/start', {'module': module});
  Future<Map<String, dynamic>> examSubmit(int attempt, Map<String, dynamic> answers) =>
      api.postJson('/lp/teach/exam-attempt/$attempt/submit', {'answers': answers});
}

// ------------------------------------------------------------------ data helpers
Map<String, dynamic> tMap(Object? v) => v is Map ? Map<String, dynamic>.from(v) : <String, dynamic>{};
List<Map<String, dynamic>> tList(Object? v) => v is List
    ? [
        for (final x in v)
          if (x is Map) Map<String, dynamic>.from(x),
      ]
    : const [];
int tInt(Object? v, [int d = 0]) => v is num ? v.toInt() : int.tryParse('$v') ?? d;

bool tBn(BuildContext context) => Localizations.localeOf(context).languageCode == 'bn';

/// {bn, en} -> the text in the app language (falls back to the other one).
String tl(BuildContext context, Object? pair) {
  final m = tMap(pair);
  final bn = '${m['bn'] ?? ''}'.trim();
  final en = '${m['en'] ?? ''}'.trim();
  if (tBn(context)) return bn.isNotEmpty ? bn : en;
  return en.isNotEmpty ? en : bn;
}

/// The lesson kind's name and icon (path nodes, lesson header).
String teachKindName(AppLocalizations tr, String kind) => switch (kind) {
  'letters' => tr.ltKindLetters,
  'vocab' => tr.ltKindVocab,
  'phrases' => tr.ltKindPhrases,
  'sentences' => tr.ltKindSentences,
  'grammar' => tr.ltKindGrammar,
  'reading' => tr.ltKindReading,
  'listening' => tr.ltKindListening,
  'writing' => tr.ltKindWriting,
  _ => tr.ltKindSpeaking,
};

IconData teachKindIcon(String kind) => switch (kind) {
  'letters' => Icons.abc_rounded,
  'vocab' => Icons.style_rounded,
  'phrases' => Icons.chat_bubble_outline_rounded,
  'sentences' => Icons.notes_rounded,
  'grammar' => Icons.account_tree_outlined,
  'reading' => Icons.menu_book_rounded,
  'listening' => Icons.headphones_rounded,
  'writing' => Icons.edit_note_rounded,
  _ => Icons.record_voice_over_rounded,
};

// ------------------------------------------------------------------ voice
/// Tests replace the phone voice: (text, locale, rate) -> 'ok' | 'no_voice' | ...
@visibleForTesting
Future<String?> Function(String text, String locale, double rate)? debugTeachSpeak;

/// Tests replace the microphone (a fake [VoiceDictation]).
@visibleForTesting
VoiceDictation Function(String locale)? debugTeachVoice;

VoiceDictation teachVoice(String locale) =>
    debugTeachVoice?.call(locale) ?? VoiceDictation(mode: 'en', learnLocale: locale);

/// Says [text] with the phone's own voice in [locale] — normal (0.9) or slow
/// (0.5). No recorded or cloned voice. Honest message when the phone has no
/// voice for the language (with the button to install one).
Future<String?> teachSpeak(BuildContext context, String text, String locale, {bool slow = false, double? rate}) async {
  final tr = AppLocalizations.of(context);
  final r0 = rate ?? (slow ? 0.5 : 0.9);
  String? r;
  try {
    final f = debugTeachSpeak;
    r = f != null ? await f(text, locale, r0) : await VaNative.speak(text, locale, rate: r0);
  } catch (_) {
    r = 'no_engine';
  }
  if (!context.mounted) return r;
  final m = ScaffoldMessenger.of(context)..clearSnackBars();
  if (r == 'no_voice') {
    m.showSnackBar(
      SnackBar(
        content: Text(tr.ltNoVoice(ltLangName(tr, ltLangOf(locale)))),
        action: SnackBarAction(label: tr.uwTtsSettings, onPressed: () => VaNative.openTtsSettings()),
      ),
    );
  } else if (r == null || r == 'no_engine') {
    m.showSnackBar(SnackBar(content: Text(tr.uwTtsUnavailable)));
  }
  return r;
}

/// A server refusal turned into a sentence for the learner.
String teachError(AppLocalizations tr, Object e) {
  if (e is ApiException) {
    switch (e.reason) {
      case 'daily_limit':
        return tr.ltDailyLimit;
      case 'premium':
        return tr.ltLevelPremium;
      case 'locked':
        return tr.ltLocked;
      case 'level_not_live':
      case 'not_found':
        return tr.ltNotReady;
      case 'feature_off':
        return tr.ltFeatureOff;
    }
  }
  return tr.ltLoadFailed;
}
