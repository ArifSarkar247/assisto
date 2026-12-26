// ps-suggest (REMAINING_WORK new-4; mockup 82, waiting for the owner's yes):
// the ON-PHONE engine that turns ONE allowed chat notification into ONE
// "add a reminder?" suggestion. Nothing here is wired to a screen, a listener
// or the network yet — the feature stays off until the owner's yes and the
// Play notification-access declaration (the same consent as AI replies).
//
// Rules (all on the phone, the text never leaves it):
//   * only chat apps the user switched on for PS suggestions (same package
//     list and My Circle channels as AI replies: AiReplyRules.chatSlug);
//   * never bank / wallet / SMS / system packages, never OTP, money, SOS or
//     call notifications (AiReplyRules.blockedText);
//   * only when a FUTURE day or time is found (psExtract / parseReminder);
//   * the same message never suggests twice; at most [maxPerDay] a day;
//   * the suggestion is only a proposal — nothing is saved until the user
//     taps "Yes, add".
//
// NOTE: no Bangla characters appear literally in this file (language gate).
import '../notiflisten/ai_reply_notif_rules.dart';
import 'ps_extract.dart';

class PsSuggestion {
  final String slug; // which chat app (AiReplyRules.slugs)
  final String sender; // the notification's sender name ('' if none)
  final PsPickup pickup; // title, when, kind
  final String key; // dedupe key
  const PsSuggestion(
      {required this.slug, required this.sender, required this.pickup, required this.key});
}

/// Why a notification gave no suggestion (for tests and the debug log only;
/// never shown with the message text).
enum PsSkip {
  appOff,
  notChatApp,
  blocked,
  noDate,
  past,
  duplicate,
  dailyCap,
}

class PsSuggestResult {
  final PsSuggestion? suggestion;
  final PsSkip? skip;
  const PsSuggestResult._(this.suggestion, this.skip);
  const PsSuggestResult.ok(PsSuggestion s) : this._(s, null);
  const PsSuggestResult.no(PsSkip why) : this._(null, why);
}

/// One engine per phone session. [enabledSlugs] = the chat apps the user
/// picked for PS suggestions (off by default = empty).
class PsNotifSuggester {
  PsNotifSuggester({
    required this.ownPackage,
    Set<String>? enabledSlugs,
    this.maxPerDay = 5,
    this.memory = 200,
  }) : enabledSlugs = enabledSlugs ?? <String>{};

  final String ownPackage;
  final Set<String> enabledSlugs;
  final int maxPerDay;
  final int memory;

  final List<String> _seen = [];
  final Map<String, int> _perDay = {};

  static String _dayKey(DateTime d) => '${d.year}-${d.month}-${d.day}';

  /// Look at one notification. Pure apart from the dedupe memory and the
  /// daily counter (both only on this phone, in memory).
  PsSuggestResult consider({
    required String package,
    String? channelId,
    String? sender,
    required String? text,
    required DateTime now,
  }) {
    final slug = AiReplyRules.chatSlug(package, ownPackage, channelId);
    if (slug == null) return const PsSuggestResult.no(PsSkip.notChatApp);
    if (!enabledSlugs.contains(slug)) return const PsSuggestResult.no(PsSkip.appOff);
    if (AiReplyRules.blockedText(sender, text) != null) {
      return const PsSuggestResult.no(PsSkip.blocked);
    }
    final p = psExtract(text ?? '', now: now);
    if (p == null || p.when == null) return const PsSuggestResult.no(PsSkip.noDate);
    final when = p.when!;
    final today = DateTime(now.year, now.month, now.day);
    final isGone = p.isPast ||
        (p.dateOnly ? DateTime(when.year, when.month, when.day).isBefore(today) : !when.isAfter(now));
    if (isGone) return const PsSuggestResult.no(PsSkip.past);
    final key = '$slug|${(sender ?? '').trim().toLowerCase()}|${p.title.toLowerCase()}|'
        '${when.toIso8601String()}';
    if (_seen.contains(key)) return const PsSuggestResult.no(PsSkip.duplicate);
    final dk = _dayKey(now);
    if ((_perDay[dk] ?? 0) >= maxPerDay) return const PsSuggestResult.no(PsSkip.dailyCap);
    _seen.add(key);
    if (_seen.length > memory) _seen.removeAt(0);
    _perDay
      ..removeWhere((k, _) => k != dk)
      ..[dk] = (_perDay[dk] ?? 0) + 1;
    return PsSuggestResult.ok(
        PsSuggestion(slug: slug, sender: (sender ?? '').trim(), pickup: p, key: key));
  }
}
