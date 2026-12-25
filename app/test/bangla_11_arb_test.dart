// rows-3-11: Bangla wording of quality-board row 11 (anti-theft & lost
// phone: Lost phone tile, My lost phone, Always-on protection, remote
// switches, phones I watch, used-phone check). Wording only — no layout.
//
// 1. Every key whose Bangla was fixed: present, Bangla, no English leak
//    (brand / standard names allowed), the same placeholders as English,
//    no Latin digits and no new overflow on short labels.
// 2. One word per idea across the row's strings: হারানো মোড (never the
//    loan "লস্ট মোড"), খবর দেওয়া (never "হাজিরা" = attendance), ডিভাইস
//    অ্যাডমিন (one spelling), অ্যান্ড্রয়েড in Bangla text, পুরোনো (Bangla
//    Academy spelling), বিশ্বস্ত মানুষ (never "বিশ্বস্ত পরিচিতি"), অবস্থান for
//    where the phone is.
// 3. Meanings that must hold (frozen = held back, not "piled up").
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

Map<String, dynamic> _arb(String lang) =>
    jsonDecode(File('lib/l10n/app_$lang.arb').readAsStringSync()) as Map<String, dynamic>;

List<String> _placeholders(String s) {
  // a placeholder is a name closed by "}" or ","; plural branch text such as
  // "{1 phone}" or "{Sent to …}" is not one
  final out = <String>{for (final m in RegExp(r'\{([A-Za-z_]\w*)(?=[,}])').allMatches(s)) m.group(1)!}.toList()..sort();
  return out;
}

// brand / product names (Google's own feature names stay as Google shows them)
const _allowedLatin = {
  'Assisto', 'SMS', 'SOS', 'GPS', 'Google', 'Play', 'iOS', 'iPhone', 'IMEI', 'NEIR', 'PIN', //
  'Find', 'Hub', 'Factory', 'Reset', 'Protection',
};

List<String> _latin(String s) {
  final t = s.replaceAll(RegExp(r'\{[^}]*\}'), '');
  return [
    for (final m in RegExp(r'[A-Za-z]{2,}').allMatches(t))
      if (!_allowedLatin.contains(m.group(0))) m.group(0)!,
  ];
}

const _fixed = <String>[
  'mlpLostFormTitle',
  'mlpLostModeOn',
  'mlpLostModeOnFailed',
  'mlpStatusLost',
  'mlpTurnOffLost',
  'mlpTurnOnLost',
  'svcLostNowSub',
  'mlpEventsTitle',
  'mlpNoEvents',
  'mlpStatusFrozen',
  'securityBlockedFrozen',
  'mlpNoLocation',
  'mlpStatusNotArmedBody',
  'atKindWentDark',
  'atFeatHeartbeat',
  'atTimelineBody',
  'atNoEvents',
  'atWentDarkBanner',
  'atWhoAlertsBody',
  'lostStolenActionsTitle',
  'lostStolenActionFailed',
  'lostStolenTriggersTitle',
  'lostStolenTriggersBody',
  'lostStolenActionLocateBody',
  'lostStolenBulletLocate',
  'lostStolenActionLockOk',
  'lostStolenConsentExplain',
  'lostStolenNeedsAdmin',
  'lostStolenStateActiveBody',
  'lostStolenStateInactiveBody',
  'lostStolenUninstallBody',
  'atOptSnatchLockBody',
  'lostStolenIosOnlyBody',
  'iosAndroidOnlyTitle',
  'taLimitCamera',
  'taLimitUninstall',
  'at2NightTitle',
  'at2LocTitle',
  'at2LocOk',
  'at2LocNoFix',
  'at2LocLast',
  'at2LocLastNoAcc',
  'upCheckTitle',
  'svcSafetyUsedSub',
  'upCheckIntro',
  'taLimitReset',
];

/// The anti-theft key families (row 11).
final _rowKey = RegExp(r'^(mlp|at100|at2|at|atfa|atnine|lostStolen|svcLost|ta|fat|up)[A-Z]');

/// Google Play prominent-disclosure / consent texts: reviewed wording, not
/// touched by a wording sweep (they name "Android" on purpose).
bool _disclosure(String k) => k.startsWith('at100Disc') || k == 'at100IcNotice';

void main() {
  final bn = _arb('bn');
  final en = _arb('en');
  final bangla = RegExp(r'[ঀ-৿]');

  test('row 11: fixed Bangla keys read as Bangla with the English placeholders', () {
    final bad = <String>[];
    for (final k in _fixed) {
      final b = bn[k], e = en[k];
      if (b is! String || e is! String) {
        bad.add('$k missing');
        continue;
      }
      if (!bangla.hasMatch(b)) bad.add('$k not Bangla: $b');
      if (_latin(b).isNotEmpty) bad.add('$k English leak ${_latin(b)}: $b');
      if (_placeholders(b).join(',') != _placeholders(e).join(',')) {
        bad.add('$k placeholders ${_placeholders(b)} != ${_placeholders(e)}');
      }
      if (RegExp('[0-9]').hasMatch(b.replaceAll(RegExp(r'\{[^}]*\}'), ''))) bad.add('$k Latin digits: $b');
      if (e.length <= 30 && b.length > e.length * 1.6 + 12) bad.add('$k too long: $b');
      if ((b.contains('।') || b.contains('?')) && !(b.endsWith('।') || b.endsWith('?'))) {
        bad.add('$k sentence not closed: $b');
      }
    }
    expect(_fixed.length, 46);
    expect(bad, isEmpty, reason: bad.join('\n'));
  });

  test('row 11: every anti-theft Bangla string keeps the English placeholders', () {
    final bad = <String>[];
    var n = 0;
    bn.forEach((k, v) {
      if (k.startsWith('@') || v is! String || !_rowKey.hasMatch(k)) return;
      n++;
      final e = en[k];
      if (e is! String) {
        bad.add('$k has no English');
        return;
      }
      if (_placeholders(v).join(',') != _placeholders(e).join(',')) {
        bad.add('$k ${_placeholders(v)} != ${_placeholders(e)}');
      }
    });
    expect(n, greaterThan(300));
    expect(bad, isEmpty, reason: bad.join('\n'));
  });

  test('row 11: one word per idea', () {
    const banned = {
      'লস্ট মোড': 'হারানো মোড',
      'হাজিরা': 'খবর দেওয়া',
      'ডিভাইস-অ্যাডমিন': 'ডিভাইস অ্যাডমিন',
      'পুরনো': 'পুরোনো',
      'বিশ্বস্ত পরিচিতি': 'বিশ্বস্ত মানুষ',
      'অচেনা মানুষের ছবি': 'অনুপ্রবেশকারীর ছবি',
      'রিমোট অ্যাকশন': 'দূর থেকে যা করা যায়',
      'শেষ লোকেশন': 'শেষ অবস্থান',
      'জমাট': 'আপাতত বন্ধ',
    };
    final bad = <String>[];
    bn.forEach((k, v) {
      if (k.startsWith('@') || v is! String) return;
      final row = _rowKey.hasMatch(k) || k == 'securityBlockedFrozen' || k == 'iosAndroidOnlyTitle';
      if (!row) return;
      banned.forEach((w, use) {
        if (v.contains(w)) bad.add('$k says "$w" (use "$use"): $v');
      });
      if (!_disclosure(k) && v.contains('Android')) bad.add('$k says Android (use অ্যান্ড্রয়েড): $v');
    });
    expect(bad, isEmpty, reason: bad.join('\n'));
  });

  test('row 11: meanings that must hold', () {
    // frozen = sensitive actions held back for safety, not "piled up"
    expect(bn['mlpStatusFrozen'], isNot(contains('জমে')));
    expect(bn['mlpStatusFrozen'], contains('বন্ধ'));
    // the lost-mode buttons name the same mode as the remote switch
    expect(bn['mlpTurnOnLost'], contains(bn['at100LostMode']));
    expect(bn['mlpTurnOffLost'], contains(bn['at100LostMode']));
    expect(bn['mlpStatusLost'], bn['at100LostModeOn']);
    // "went dark" reads the same in the owner's timeline and the watch list
    expect(bn['atKindWentDark'], bn['at100WatchDarkBadge']);
    // the protection that is off is named the way its screen title says
    expect(bn['mlpStatusNotArmedBody'], contains(bn['lostStolenTitle']));
  });
}
