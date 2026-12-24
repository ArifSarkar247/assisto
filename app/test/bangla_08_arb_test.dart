// bangla-08: Bangla wording of quality-board row 8 (business ledger "খাতা",
// dues reminders "তাগাদা", invoices, cashbox, statement PDF).
//
// 1. Every key whose Bangla was fixed: present, Bangla, no English leak
//    (brand / standard names allowed), the same placeholders as English and
//    no new overflow on short labels.
// 2. Every Bangla string of the ledger / invoice screens keeps exactly the
//    English placeholders — a raw or renamed placeholder shows as text.
// 3. One word per idea inside the khata: সাপ্লায়ার (not সরবরাহকারী),
//    হোয়াটসঅ্যাপ (not WhatsApp), ব্যালেন্স; and cash (নগদ) never mixed up
//    with the Nagad wallet on an invoice.
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

Map<String, dynamic> _arb(String lang) =>
    jsonDecode(File('lib/l10n/app_$lang.arb').readAsStringSync()) as Map<String, dynamic>;

List<String> _placeholders(String s) {
  final out = <String>{for (final m in RegExp(r'\{(\w+)').allMatches(s)) m.group(1)!}.toList()
    ..sort();
  return out;
}

const _allowedLatin = {
  'Assisto',
  'SMS',
  'PDF',
  'VAT',
  'BIN',
  'QR',
  'AI',
  'TrxID',
  'bKash',
  'Nagad',
  'NBR',
  'A4',
};

/// Latin words left after removing placeholders.
List<String> _latin(String s) {
  final t = s.replaceAll(RegExp(r'\{[^}]*\}'), '');
  return [
    for (final m in RegExp(r'[A-Za-z]{2,}').allMatches(t))
      if (!_allowedLatin.contains(m.group(0))) m.group(0)!,
  ];
}

const _fixed = <String>[
  'invPmNagad',
  'invPaid',
  'invCod',
  'invRateNote',
  'invSetVatRateHelp',
  'invSetDefaultPaper',
  'invLinesTitle',
  'invSetSaved',
  'khataAddPartyHint',
  'khataAddSupplier',
  'khataNoSuppliers',
  'khataSuppliers',
  'netPayable',
  'khataNoDues',
  'bbPdfClosing',
  'ldgFreeL3',
  'ldgPayInfo',
  'ldgAllDone',
  'ldgSchedQuietAlways',
  'ldgSchedTitleFor',
  'ldgSchedEvery',
  'ldgSchedRepeat',
  'ldgSendIntro',
  'ldgFreePaidTitle',
  'ldgFreePaidAi',
  'ldgSyncNow',
  'ivdShipTo',
  'ivdRatePerHour',
  'ivdAccTeal',
  'tagadaToneFirm',
  'tagadaSmsUnavailable',
  'tg2EntryPaid',
  'tg2InvSendWa',
  'tg2RouteShareNote',
  'tg2PayStepPin',
  'tg2BalEmpty',
  'tg2BalFreeFirst',
  'tg2BalNotReady',
  'tg2BalSoon',
  'tg2BalNoExpiry',
  'bbCbDuesHint',
  'lg2CostExplain',
  'lg2YearCloseTitle',
  'lg2YearClosedOn',
];

/// The ledger / invoice / tagada / cashbox key families.
final _rowKey = RegExp(r'^(inv|ivd|khata|ldg|lg2|tg2|tagada|bb|stmt|entry|qbiz|acu)[A-Z0-9]');

void main() {
  final bn = _arb('bn');
  final en = _arb('en');
  final bangla = RegExp(r'[ঀ-৿]');

  test('row 8: fixed Bangla keys read as Bangla with the English placeholders', () {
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
      if (b.contains('{') && _placeholders(e).isEmpty) bad.add('$k raw brace: $b');
      if (RegExp('[0-9]').hasMatch(b.replaceAll(RegExp(r'\{[^}]*\}'), ''))) {
        bad.add('$k Latin digits: $b');
      }
      // short labels must not grow much past English (no new overflow)
      if (e.length <= 30 && b.length > e.length * 1.6 + 12) bad.add('$k too long: $b');
      // a sentence ends with a sentence mark
      if ((b.contains('।') || b.contains('?')) && !(b.endsWith('।') || b.endsWith('?'))) {
        bad.add('$k sentence not closed: $b');
      }
    }
    expect(_fixed.length, 44);
    expect(bad, isEmpty, reason: bad.join('\n'));
  });

  test('row 8: every ledger / invoice Bangla string keeps the English placeholders', () {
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
    expect(n, greaterThan(800));
    expect(bad, isEmpty, reason: bad.join('\n'));
  });

  test('khata / tagada / invoice: one word per idea', () {
    final khata = RegExp(r'^(inv|ivd|khata|ldg|lg2|tg2|tagada|bb|stmt|entry|qbiz)[A-Z0-9]');
    final bad = <String>[];
    bn.forEach((k, v) {
      if (k.startsWith('@') || v is! String || !khata.hasMatch(k)) return;
      if (v.contains('WhatsApp')) bad.add('$k says WhatsApp: $v');
      if (v.contains('ব্যালান্স')) bad.add('$k spells ব্যালান্স: $v');
      if (v.contains('সরবরাহকারী')) bad.add('$k says সরবরাহকারী: $v');
    });
    for (final k in ['netPayable']) {
      if ((bn[k] as String).contains('সরবরাহকারী')) bad.add('$k says সরবরাহকারী');
    }
    expect(bad, isEmpty, reason: bad.join('\n'));
  });

  test('money words keep their meaning', () {
    // the Nagad wallet on an invoice is never just "নগদ" (= cash)
    expect(bn['invPmNagad'], isNot(bn['invPmCash']));
    expect(bn['invPmNagad'], contains('মোবাইল'));
    expect(bn['invPmCash'], 'ক্যাশ');
    // "All done" is not "all is lost"
    expect(bn['ldgAllDone'], isNot('সব শেষ'));
    // a firm reminder is firm, not harsh
    expect(bn['tagadaToneFirm'], isNot('কঠোর'));
    // the statement's closing line is a balance (it can be an advance)
    expect(bn['bbPdfClosing'], contains('ব্যালেন্স'));
    // who owes whom stays as it was
    expect(bn['tg2DuesTotal'], 'আপনার মোট বাকি');
    expect(bn['netReceivable'], 'মোট বাকি (গ্রাহক)');
    expect(bn['netPayable'], 'মোট দেনা (সাপ্লায়ার)');
    expect(bn['tg2EntryDue'], 'বাকি লেখা হয়েছে');
    expect(bn['tg2EntryPaid'], 'জমা হয়েছে');
  });

  test('the tagada SMS line keeps its shape (same SMS length)', () {
    expect(bn['ldgLocalPay'], ' পরিশোধ: {method} {number}।');
    expect(bn['mtrBkash'], 'বিকাশ');
    expect(bn['mtrNagad'], 'নগদ');
    expect(bn['tg2Rocket'], 'রকেট');
  });
}
