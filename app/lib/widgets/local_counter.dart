// launchsweep (2 Nov): Flutter's built-in TextField counter is always
// '$current/$max' in ASCII digits — "0/120" on a Bangla screen. Every
// TextField with a maxLength passes `buildCounter: localCounter` instead
// (guarded by test/local_counter_guard_test.dart).
import 'package:flutter/material.dart';

import '../messaging/date_separators.dart' show localDigits;

/// The TextField counter in the screen's digits (Bangla digits in Bangla),
/// with the same look and TalkBack text as Flutter's own counter.
Widget? localCounter(BuildContext context,
    {required int currentLength, required bool isFocused, required int? maxLength}) {
  final lang = Localizations.localeOf(context).languageCode;
  // linkchan: no maxLength = no counter, like Flutter's own. The shared
  // password field passes localCounter always, so every sign-in page showed
  // a stray "0" under the password (two-phone run 50914416672).
  if (maxLength == null || maxLength <= 0) return null;
  final text = '$currentLength/$maxLength';
  final ml = MaterialLocalizations.of(context);
  return Semantics(
    liveRegion: isFocused,
    label: ml.remainingTextFieldCharacterCount((maxLength - currentLength).clamp(0, maxLength)),
    excludeSemantics: true,
    child: Text(localDigits(text, lang)),
  );
}
