// bangla-18-59: Bangla wording of quality-board rows 18 (after-call note +
// money from notifications), 21 (Care Call), 30 (language companion / IELTS)
// and 59 (kids' watch, child emergency audio).
//
// 1. Every key whose Bangla was fixed: present, Bangla, no English leak
//    (brand / exam names allowed), and the same placeholders as English.
// 2. Every Bangla string of these rows' screens keeps exactly the English
//    placeholders ({name}, %NAME%) — a raw or renamed placeholder would show
//    as text on the phone.
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

Map<String, dynamic> _arb(String lang) =>
    jsonDecode(File('lib/l10n/app_$lang.arb').readAsStringSync()) as Map<String, dynamic>;

List<String> _placeholders(String s) {
  final out = <String>{
    for (final m in RegExp(r'\{(\w+)').allMatches(s)) m.group(1)!,
    for (final m in RegExp(r'%[A-Z]+%').allMatches(s)) m.group(0)!,
  }.toList()..sort();
  return out;
}

const _allowedLatin = {
  'Assisto',
  'IELTS',
  'SOS',
  'GPS',
  'SIM',
  'SMS',
  'AI',
  'AirTag',
  'TrxID',
  'Android',
};

/// Latin words left after removing placeholders.
List<String> _latin(String s) {
  final t = s.replaceAll(RegExp(r'\{[^}]*\}|%[A-Z]+%'), '');
  return [
    for (final m in RegExp(r'[A-Za-z]{2,}').allMatches(t))
      if (!_allowedLatin.contains(m.group(0))) m.group(0)!,
  ];
}

const _fixed = <String, List<String>>{
  '18': [
    'clnWith',
    'clnIOwe',
    'clnEditWords',
    'clnMonthTitle',
    'clnAutoSub',
    'clnDuplicate',
    'clnAccessOnHelp',
  ],
  '21': ['ccMissedTwice', 'ccFailed', 'ccRetryLine', 'ccRingSnooze', 'ccPause', 'ccUpdates'],
  '30': [
    'ieltsTask1',
    'ieltsTask2',
    'ieltsWritingSub',
    'ieltsTask1Help',
    'ieltsPronEstimate',
    'ieltsReadingSub',
    'ieltsHeardAs',
    'ieltsWordSub',
    'ieltsPronHow',
    'ieltsGetFeedback',
    'ieltsTip',
    'lp2ScaledNote',
    'lp2Resume',
    'lp2EnterKey',
    'lp2KeyHint',
  ],
  '59': [
    'chipFindAsked',
    'chipRangeNote',
    'kauRNotGuardian',
    'kauRCap',
    'kauEndLimit',
    'kauLogTitle',
    'kauRules',
    'kwAddPhonePlanSub',
    'kwPlanPhoneHonest',
    'kwgSettings',
    'kwgSosNone',
    'kwgSosNowNoSim',
  ],
};

void main() {
  final bn = _arb('bn');
  final en = _arb('en');
  final bangla = RegExp(r'[ঀ-৿]');

  for (final row in _fixed.keys) {
    test('row $row: fixed Bangla keys read as Bangla with the English placeholders', () {
      final bad = <String>[];
      for (final k in _fixed[row]!) {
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
        if (b.contains('{') && _placeholders(e).isEmpty) bad.add('$k raw brace: $b');
        // short labels must not grow much past English (no new overflow)
        if (e.length <= 30 && b.length > e.length * 1.6 + 12) bad.add('$k too long: $b');
      }
      expect(bad, isEmpty, reason: bad.join('\n'));
    });
  }

  test('the after-call party line names who it is with', () {
    expect(bn['clnWith'], '{name}-এর সাথে');
  });

  test('pause in a mock test resumes, it does not restart', () {
    expect(bn['lp2Resume'], isNot('আবার শুরু'));
  });

  test('rows 18/21/30/59: every Bangla string keeps the English placeholders', () {
    final rowKey = RegExp(r'^(cln|cc|ielts|kau|kw|kwg|chip|lp2|lw|lk|learn)[A-Z0-9]');
    final bad = <String>[];
    var n = 0;
    bn.forEach((k, v) {
      if (k.startsWith('@') || v is! String || !rowKey.hasMatch(k)) return;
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
    expect(n, greaterThan(500));
    expect(bad, isEmpty, reason: bad.join('\n'));
  });
}
