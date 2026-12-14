import 'package:flutter/widgets.dart';

import '../l10n/app_localizations.dart';

/// cm-invite-count (6 Dec, owner order) — ONE place for "N members" /
/// "N followers" text, app-wide.
///
/// English is plural-correct via ICU ("1 member", "2 members",
/// "12,500 members"); Bangla has no plural form and always shows Bangla
/// digits + "jon sodossho". Digits are written by code point, so no Bangla
/// glyph literal lives in source.

/// A JSON count (int / num / String / null) -> int, never negative.
int countOf(Object? v) {
  final n = v is num ? v.toInt() : int.tryParse('${v ?? ''}') ?? 0;
  return n < 0 ? 0 : n;
}

/// "12500" -> "12,500" (en) / Bangla digits (bn).
String countDigits(int n, {required bool bn}) {
  final s = n.abs().toString();
  final buf = StringBuffer(n < 0 ? '-' : '');
  for (var i = 0; i < s.length; i++) {
    if (i > 0 && (s.length - i) % 3 == 0) buf.write(',');
    final cu = s.codeUnitAt(i);
    buf.writeCharCode(bn ? 0x09E6 + (cu - 0x30) : cu);
  }
  return buf.toString();
}

bool _bn(BuildContext context) =>
    Localizations.localeOf(context).languageCode == 'bn';

/// "1 member" / "2 members" / bn.
String memberCountText(BuildContext context, Object? count) {
  final n = countOf(count);
  return AppLocalizations.of(context)
      .memberCountPl(n, countDigits(n, bn: _bn(context)));
}

/// "1 follower" / "2 followers" / bn.
String followerCountText(BuildContext context, Object? count) {
  final n = countOf(count);
  return AppLocalizations.of(context)
      .followerCountPl(n, countDigits(n, bn: _bn(context)));
}
