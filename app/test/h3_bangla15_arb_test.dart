// h3-rel row 15 (CRM + CRM automation, Bangla 6 -> 7): the CRM's Bangla
// reads as Bangla, one word per idea (owner_actions/BANGLA_GLOSSARY_BN.md).
//
// Found 24 Dec (failed before the fix):
// 1. English role words inside Bangla sentences: "শুধু owner/manager-এর জন্য",
//    "owner ও manager দেখতে পারেন".
// 2. The pipeline result "Won" left in English inside Bangla ("লিড Won
//    হয়েছে", "Won স্টেজে").
// 3. Three spellings of one idea: হ্যান্ড-অফ / হ্যান্ডঅফ (+ "কানেক্ট") ->
//    হস্তান্তর / যুক্ত.
// 4. "একটি কী প্রয়োজন" for the OCR key — "কী" reads as "what"; the glossary
//    word is "key".
// The server texts of the CRM are now in the CI glossary gate as well
// (app/tool/bn_glossary_gate.py: crm/*, bizai_crm, retention).
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

Map<String, dynamic> _arb(String lang) =>
    jsonDecode(File('lib/l10n/app_$lang.arb').readAsStringSync()) as Map<String, dynamic>;

List<String> _placeholders(String s) =>
    <String>{for (final m in RegExp(r'\{(\w+)').allMatches(s)) m.group(1)!}.toList()..sort();

bool _crmKey(String k) =>
    !k.startsWith('@') && (k.startsWith('crm') || k.startsWith('c100') || k.startsWith('gbz'));

const _fixed = <String>[
  'crmMarkWon',
  'crmMarkWonConfirm',
  'crmWonErpHandoffPrompt',
  'crmWonHandedOff',
  'crmWonHandoffPending',
  'crmDashboardRestricted',
  'crmDashboardRestrictedHint',
  'crmOnlyManagers',
  'crmCardOcrNeedsKey',
];

const _allowedLatin = {'Axon', 'ERP', 'OCR', 'key'};

void main() {
  final bn = _arb('bn');
  final en = _arb('en');

  test('every fixed CRM key: Bangla, same placeholders, no English leak', () {
    for (final k in _fixed) {
      final v = bn[k];
      expect(v, isA<String>(), reason: k);
      expect(RegExp('[ঀ-৿]').hasMatch(v as String), isTrue, reason: k);
      expect(_placeholders(v), _placeholders(en[k] as String), reason: k);
      final latin = [
        for (final m in RegExp(r'[A-Za-z]{2,}').allMatches(v))
          if (!_allowedLatin.contains(m.group(0))) m.group(0)!,
      ];
      expect(latin, isEmpty, reason: '$k: $v');
    }
  });

  test('CRM Bangla: no English role or result words inside Bangla', () {
    final bad = RegExp(r'\b(owner|manager|Owner|Manager|Won|Lost)\b');
    for (final e in bn.entries) {
      if (!_crmKey(e.key) || e.value is! String) continue;
      final v = (e.value as String).replaceAll(RegExp(r'\{[^}]*\}'), '');
      if (!RegExp('[ঀ-৿]').hasMatch(v)) continue;
      expect(bad.hasMatch(v), isFalse, reason: '${e.key}: $v');
    }
  });

  test('CRM Bangla: one word per idea (hand-off, connect, key)', () {
    for (final e in bn.entries) {
      if (!_crmKey(e.key) || e.value is! String) continue;
      final v = e.value as String;
      expect(
        v.contains('হ্যান্ড-অফ') || v.contains('হ্যান্ডঅফ'),
        isFalse,
        reason: '${e.key}: $v -> হস্তান্তর',
      );
      expect(v.contains('একটি কী প্রয়োজন'), isFalse, reason: '${e.key}: $v -> key');
    }
    expect(bn['crmWonHandoffPending'], contains('যুক্ত'));
    expect(bn['crmWonHandoffPending'], isNot(contains('কানেক্ট')));
  });
}
