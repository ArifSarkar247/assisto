// rows-15-17 (board row 15: CRM + CRM automation) — emulator E2E proof of
// the 17 Nov CRM changes that never had one. Run by e2e.yml with
// group=start+crmsec (settings_e2eproof + the seed_crm_sec seed: A = Rahim
// Store's owner on the Business plan; win-back customers "রহিমা বেগম" = B's
// phone (on Assisto), "করিম মিয়া" (not on Assisto), "সালমা খাতুন" = E's
// phone (on Assisto) who said STOP; khata dues Selim ৳১,০০০ (15 days) and
// করিম ৳৫০০; a booking page with "চুল কাটা"). The REAL app against the REAL
// server; nothing of the thing proven is faked (the CI fakes only stand in
// for push delivery and the clock tick of the real cron jobs).
//
//   cr1  CRM in Bangla: first run "CRM তৈরি করুন" -> exactly 4 tabs (আজ · গ্রাহক
//        · লিড · পাইপলাইন), each loads from the server with no error; "আরও"
//        lists every other tool and EACH opens full screen with its own
//        title and real data (no error state, no server error)
//   cr2  win-back in the owner's own words: the honest reach line says
//        "১ of ২ in the app" (= the server; the STOP customer is not
//        counted) -> "নিজে লিখুন" -> own Bangla words with "(গ্রাহকের নাম)" ->
//        approve -> the server keeps {name}; the English text is untouched;
//        a wrong "{দাম}" is refused with the reason and nothing changes; the
//        REAL retention job (fake clock 11:30 Dhaka): B gets the owner's
//        words with her name, E (STOP) gets nothing, the non-Assisto
//        customer is not messaged in the app
//   cr3  daily summary -> one tap on a "who to chase" name opens THAT
//        customer's tagada (only Selim, his ৳১,০০০ due, a WhatsApp way);
//        the one button opens both customers
//   cr4  STOP on the booking path: the customer taps the stop link of the
//        shop's SMS -> the REAL booking-reminder job (fake clock, not quiet
//        hours) skips her reminder and sends the other customer's; the
//        owner's booking screen says she stopped reminders (bug found here:
//        it did not — booking_dict read only the booking contact's flag)
//   cr5  প্রচার "post at the best time": the shop's chats say 3 pm -> ⏰ on a
//        post -> "বিকেল ৩টা" + a server reminder at 15:00 Dhaka carrying the
//        post's text; tapping again MOVES that reminder, never a second one
import 'package:assisto/api.dart';
import 'package:assisto/bizai/biz_daily_screen.dart';
import 'package:assisto/bizai/winback_screen.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/booking/booking_detail_screen.dart';
import 'package:assisto/screens/booking/booking_source.dart';
import 'package:assisto/screens/business/tagada_send_screen.dart';
import 'package:assisto/screens/crm/crm_common.dart' show RefCodeChip;
import 'package:assisto/screens/crm/crm_home_screen.dart';
import 'package:assisto/screens/crm/customer_list_screen.dart';
import 'package:assisto/screens/mktengine/mkt_engine_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import '../support/harness.dart';

// the seed's constants (backend/ci_e2e/management/commands/seed_crm_sec.py)
const _phoneE = '01700000006'; // "সালমা খাতুন", said STOP at A's shop
const _karim = '01811000301'; // "করিম মিয়া", not on Assisto
const _selimKhata = '01700000021';
const _nasrin = '01811000302'; // books by phone, then taps the SMS stop link

final _tag = DateTime.now().millisecondsSinceEpoch % 100000;
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is EditableText && w.controller.text.contains(s)));

const _bnDigits = ['০', '১', '২', '৩', '৪', '৫', '৬', '৭', '৮', '৯'];
String _latin(String s) {
  var o = s;
  for (var i = 0; i < 10; i++) {
    o = o.replaceAll(_bnDigits[i], '$i');
  }
  return o;
}

String _textOf(Finder f) {
  final w = f.evaluate().first.widget;
  if (w is Text) return w.data ?? w.textSpan?.toPlainText() ?? '';
  if (w is RichText) return w.text.toPlainText();
  return '';
}

ApiClient _apiA(RFlow f) => ApiClient.detached(f.app.api.token ?? '')..lang = 'bn';

Future<void> _bangla(RFlow f) async {
  if (f.app.locale?.languageCode != 'bn') {
    await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
    await f.pumpFor(const Duration(seconds: 2));
  }
}

Future<void> _english(RFlow f) async {
  f.tester.platformDispatcher.clearTextScaleFactorTestValue();
  await f.backToHome();
  await f.net(() => f.app.setLocale(const Locale('en'), syncServer: false));
  await f.pumpFor(const Duration(seconds: 2));
}

/// No error state on screen (CRM error = cloud icon + reference code).
void _noErrorUi(RFlow f, String where) {
  if (find.byType(RefCodeChip).evaluate().isNotEmpty ||
      find.byIcon(Icons.cloud_off_rounded).evaluate().isNotEmpty) {
    throw TestFailure('$where shows an error state');
  }
}

/// The app's own HTTP since [mark]: a 5xx is a failure; other 4xx are noted.
void _noServerError(RFlow f, int mark, String where) {
  final hits = f.h.recorder.hits.skip(mark).toList();
  final bad = hits.where((x) => x.status >= 500).toList();
  if (bad.isNotEmpty) {
    throw TestFailure('$where: server error ${bad.map((x) => '${x.method} ${x.path} ${x.status}').join(', ')}');
  }
  final four = hits.where((x) => x.status >= 400).map((x) => '${x.path} ${x.status}').toSet();
  if (four.isNotEmpty) f.note('$where 4xx: ${four.join(', ')}');
}

/// Dhaka wall time of a UTC instant.
DateTime _dhaka(DateTime utc) => utc.toUtc().add(const Duration(hours: 6));

/// Minutes to advance the fake clock so it is 11:30 Dhaka (the retention send
/// hour the marketing proof uses).
int _advanceTo1130() {
  final now = _dhaka(DateTime.now());
  var target = DateTime.utc(now.year, now.month, now.day, 11, 30);
  if (!target.isAfter(now)) target = target.add(const Duration(days: 1));
  return target.difference(now).inMinutes + 1;
}

void registerCrmAutoProofFlows() {
  // ------------------------------------------------------------ cr1
  realityFlow('cr1_crm_four_tabs_more_every_tool_bn', 'CRM',
      'CRM in Bangla: first run -> exactly 4 tabs, each loads from the server; More lists every other tool and each opens with its own title, no error',
      (f) async {
    await f.home();
    await _bangla(f);
    final mark = f.httpMark;
    await f.step('first run: "CRM তৈরি করুন" with the shop name -> the CRM opens', () async {
      await f.pushScreen(const CrmHomeScreen(), settleSeconds: 4);
      if (find.text(_bn.crmCreateOrg).evaluate().isNotEmpty) {
        await f.enter('Rahim Store CRM $_tag', label: _bn.crmCompanyName);
        await f.tap(find.text(_bn.crmCreateOrg).first, settleSeconds: 5);
      } else {
        f.note('a CRM already existed for A');
      }
      await f.waitFor(find.byKey(const ValueKey('gbz-crm-more')), seconds: 25, what: 'the CRM workspace');
      f.expectHttp('GET', '/crm/orgs');
      await f.shot('cr1-crm-home');
    });
    await f.step('exactly four daily tabs; each loads without an error', () async {
      final tabs = find.byType(Tab);
      if (tabs.evaluate().length != 4) throw TestFailure('${tabs.evaluate().length} tabs (want 4)');
      for (final l in [_bn.crmTabToday, _bn.c100CustomersTab, _bn.crmTabLeads, _bn.crmTabPipeline]) {
        final tab = find.descendant(of: find.byType(Tab), matching: find.text(l));
        if (tab.evaluate().isEmpty) throw TestFailure('no "$l" tab');
        await f.tap(tab.first, settleSeconds: 4);
        _noErrorUi(f, 'tab "$l"');
      }
      f.expectHttp('GET', '/crm/today');
      await f.shot('cr1-pipeline-tab');
    });
    await f.step('"আরও": every other tool opens full screen with its own title, no error', () async {
      await f.tap(find.byKey(const ValueKey('gbz-crm-more')), settleSeconds: 3);
      await f.waitFor(find.text(_bn.gbzCrmMoreSub), what: 'the More list');
      await f.shot('cr1-more-list');
      final tools = [
        _bn.crmTabCompanies, _bn.crmTabDashboard, _bn.crmTabReports, _bn.crmTabTeam,
        _bn.crmCapture, _bn.crmAfterSale, _bn.crmTeamManage, _bn.crmAutomation,
      ];
      var opened = 0;
      for (final l in tools) {
        final row = find.descendant(of: find.byType(CrmMoreTab), matching: find.text(l));
        await f.scrollToBuilt(row, what: 'More row "$l"');
        final m = f.httpMark;
        await f.tap(row.first, settleSeconds: 4);
        await f.waitFor(find.widgetWithText(AppBar, l), seconds: 10, what: 'the "$l" page title');
        final bars = find.byType(AppBar).evaluate().length;
        if (bars != 1) throw TestFailure('"$l" shows $bars title bars');
        _noErrorUi(f, '"$l"');
        _noServerError(f, m, '"$l"');
        if (opened < 3) await f.shot('cr1-tool-$opened');
        opened++;
        await f.back();
        await f.waitFor(find.text(_bn.gbzCrmMoreSub), what: 'back on the More list');
      }
      f.note('More: $opened tools opened');
    });
    _noServerError(f, mark, 'cr1');
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

  // ------------------------------------------------------------ cr2
  realityFlow('cr2_winback_own_words_honest_reach_stop_bn', 'CRM',
      'Win-back: honest in-app reach (STOP not counted) -> own Bangla words saved with name placeholder -> bad bracket refused -> real retention job: B gets the words, STOP customer nothing',
      (f) async {
    await f.home();
    await _bangla(f);
    final api = _apiA(f);
    // no digits in the owner's words: the ladder shows digits in Bangla
    final code = String.fromCharCodes('$_tag'.codeUnits.map((c) => c - 48 + 65));
    final words = 'ঈদের নতুন থ্রি-পিস এসেছে CI$code';
    late Map<String, dynamic> wb30;
    await f.step('the reach line = the server: in the app ১ of ২ (the STOP customer is not counted)', () async {
      final lad = await f.net(() => api.getJson('/bizai/crm/ladder'));
      wb30 = ((lad['stages'] as List).cast<Map>()).firstWhere((s) => s['stage'] == 'wb30')
          .cast<String, dynamic>();
      if (wb30['audience'] != 2 || wb30['on_assisto'] != 1) {
        throw TestFailure('server wb30 reach ${wb30['on_assisto']} of ${wb30['audience']} (want 1 of 2)');
      }
      await f.pushScreen(const WinbackScreen(), settleSeconds: 5);
      final reach = find.byKey(const ValueKey('gbz-wb-reach-wb30'));
      await f.scrollToBuilt(reach, what: 'the honest reach line');
      final shown = _latin(_textOf(reach));
      final want = _latin(_bn.gbzWbReach('1', '2'));
      if (shown != want) throw TestFailure('reach line "$shown" (want "$want")');
      await f.shot('cr2-reach');
    });
    await f.step('"নিজে লিখুন": own words with "(গ্রাহকের নাম)" -> shown as written', () async {
      final edit = find.byKey(const ValueKey('gbz-wb-edit-wb30'));
      await f.scrollToBuilt(edit, what: 'নিজে লিখুন');
      await f.tap(edit, settleSeconds: 2);
      final field = find.byKey(const ValueKey('gbz-wb-edit-field'));
      await f.waitFor(field, what: 'the edit box');
      final box = f.tester.widget<TextField>(field).controller!.text;
      if (!box.contains(_bn.bizaiPhName) || box.contains('{name}')) {
        throw TestFailure('the box shows raw placeholders: $box');
      }
      await f.tester.enterText(field, '${_bn.bizaiPhName}, $words — ${_bn.bizaiPhShop}-এ একবার আসবেন।');
      await f.pumpFor(const Duration(milliseconds: 500));
      await f.shot('cr2-own-words');
      await f.tap(find.byKey(const ValueKey('gbz-wb-edit-save')), settleSeconds: 2);
      await f.waitFor(_sees(words), what: 'the own words on the ladder');
    });
    await f.step('approve -> the server keeps {name}/{shop}; the English text is untouched', () async {
      final approve = find.byKey(const ValueKey('bizai-ladder-approve'));
      await f.scrollToBuilt(approve, what: 'approve');
      await f.tap(approve, settleSeconds: 4);
      await f.eventually('the ladder is on with the own words', () async {
        final lad = await api.getJson('/bizai/crm/ladder');
        final s = ((lad['stages'] as List).cast<Map>()).firstWhere((s) => s['stage'] == 'wb30');
        return s['enabled'] == true && '${s['draft']}' == '{name}, $words — {shop}-এ একবার আসবেন।';
      });
      final en = ApiClient.detached(f.app.api.token ?? '')..lang = 'en';
      final lad = await f.net(() => en.getJson('/bizai/crm/ladder'));
      final s = ((lad['stages'] as List).cast<Map>()).firstWhere((s) => s['stage'] == 'wb30');
      if ('${s['draft']}'.contains(words) || !'${s['draft']}'.contains('{name}')) {
        throw TestFailure('the English text changed: ${s['draft']}');
      }
      await f.shot('cr2-ladder-on');
    });
    await f.step('a wrong "{দাম}" is refused with the reason; nothing changes', () async {
      final edit = find.byKey(const ValueKey('gbz-wb-edit-wb30'));
      await f.scrollToBuilt(edit, what: 'নিজে লিখুন');
      await f.tap(edit, settleSeconds: 2);
      await f.tester.enterText(find.byKey(const ValueKey('gbz-wb-edit-field')),
          '${_bn.bizaiPhName}, দাম মাত্র {দাম} টাকা');
      await f.tap(find.byKey(const ValueKey('gbz-wb-edit-save')), settleSeconds: 0.5);
      await f.waitFor(_sees('বাঁকা বন্ধনী'), seconds: 15, what: 'the reason for the refusal');
      await f.shot('cr2-bad-bracket');
      await f.pumpFor(const Duration(seconds: 3));
      final lad = await f.net(() => api.getJson('/bizai/crm/ladder'));
      final s = ((lad['stages'] as List).cast<Map>()).firstWhere((s) => s['stage'] == 'wb30');
      if ('${s['draft']}'.contains('{দাম}') || !'${s['draft']}'.contains(words)) {
        throw TestFailure('the refused text reached the server: ${s['draft']}');
      }
      if (_sees('{দাম}').evaluate().any((e) => e.widget is Text)) {
        throw TestFailure('the refused text is still shown as the message');
      }
    });
    await f.step('"বাকিদের নিজের WhatsApp-এ" opens the customer list', () async {
      final others = find.byKey(const ValueKey('gbz-wb-others'));
      await f.scrollToBuilt(others, what: 'message the others');
      await f.tap(others, settleSeconds: 4);
      await f.waitFor(find.byType(CustomerListScreen), what: 'the customer list');
      await f.back();
    });
    await f.step('the REAL retention job (11:30 Dhaka): B gets the own words with her name; E (STOP) nothing', () async {
      final b = await f.h.backend(userB: true);
      final e = await f.net(() => f.h.backendAs(_phoneE, 'reality-harness-e'));
      final bId = ((await f.net(() => b.getJson('/me')))['id'] as num).toInt();
      final eId = ((await f.net(() => e.getJson('/me')))['id'] as num).toInt();
      final out = await f.net(() => api.getJson('/ci-e2e/outbox?kind=push'));
      final since = (out['now'] as num).toDouble();
      final r = await f.net(() =>
          api.postJson('/ci-e2e/tick', {'job': 'retention_run', 'advance_min': _advanceTo1130()}));
      f.note('tick ${r['fake_now']} ${r['output']}');
      late List<Map> msgs;
      await f.eventually('B has the shop\'s message in her inbox', () async {
        msgs = ((await b.getJson('/retention/inbox'))['messages'] as List).cast<Map>();
        return msgs.any((m) => '${m['text']}'.contains(words));
      }, seconds: 30);
      final mine = msgs.where((m) => '${m['text']}'.contains(words)).toList();
      if (mine.length != 1) throw TestFailure('B got ${mine.length} copies');
      final text = '${mine.single['text']}';
      if (!text.startsWith('রহিমা বেগম, ') || text.contains('{') || !text.contains('Rahim Store')) {
        throw TestFailure('B\'s message is not filled in: $text');
      }
      final inboxE = ((await f.net(() => e.getJson('/retention/inbox')))['messages'] as List).cast<Map>();
      if (inboxE.any((m) => '${m['text']}'.contains(words))) {
        throw TestFailure('PRIVACY: E said STOP but got the win-back message');
      }
      final pushes = ((await f.net(() => api.getJson('/ci-e2e/outbox?kind=push&since=$since')))['rows'] as List)
          .cast<Map>();
      if (pushes.any((x) => x['user_id'] == eId)) throw TestFailure('PRIVACY: a push to E: $pushes');
      if (!pushes.any((x) => x['user_id'] == bId)) f.note('no push row for B (inbox has it)');
      f.note('B: $text');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

  // ------------------------------------------------------------ cr3
  realityFlow('cr3_daily_chase_one_tap_tagada_bn', 'CRM',
      'Daily summary: one tap on a who-to-chase name opens THAT customer tagada with the right due and a WhatsApp way; the one button opens both',
      (f) async {
    await f.home();
    await _bangla(f);
    final api = _apiA(f);
    late int selim, karim;
    await f.step('the server\'s chase list has Selim (৳১,০০০) and করিম (৳৫০০)', () async {
      final d = await f.net(() => api.getJson('/bizai/daily'));
      final chase = (d['chase'] as List).cast<Map>();
      Map row(String n) => chase.firstWhere((c) => '${c['name']}'.contains(n),
          orElse: () => throw TestFailure('"$n" not in the chase list: $chase'));
      final s = row('Selim'), k = row('করিম');
      selim = (s['party_id'] as num).toInt();
      karim = (k['party_id'] as num).toInt();
      if (s['due_poisha'] != 100000 || k['due_poisha'] != 50000) {
        throw TestFailure('dues ${s['due_poisha']} / ${k['due_poisha']}');
      }
    });
    await f.step('daily summary: tap Selim\'s name -> HIS tagada only, his due, a WhatsApp way', () async {
      await f.pushScreen(const BizDailyScreen(), settleSeconds: 5);
      final name = find.byKey(ValueKey('gbz-chase-$selim'));
      await f.scrollToBuilt(name, what: 'Selim\'s chase row');
      await f.shot('cr3-daily');
      final m = f.httpMark;
      await f.tap(name, settleSeconds: 5);
      await f.waitFor(find.byType(TagadaSendScreen), what: 'the tagada screen');
      await f.waitFor(find.byKey(ValueKey('ldg-row-$selim')), seconds: 20, what: 'Selim\'s reminder');
      if (find.byKey(ValueKey('ldg-row-$karim')).evaluate().isNotEmpty) {
        throw TestFailure('the tagada for one name also lists করিম');
      }
      f.expectHttp('POST', '/business/khata/tagada', since: m);
      final row = find.byKey(ValueKey('ldg-row-$selim'));
      final amount = find.descendant(
          of: row,
          matching: find.byWidgetPredicate((w) {
            final t = w is Text ? (w.data ?? w.textSpan?.toPlainText() ?? '') : (w is RichText ? w.text.toPlainText() : '');
            return _latin(t).replaceAll(',', '').contains('1000');
          }));
      if (amount.evaluate().isEmpty) throw TestFailure('Selim\'s ৳১,০০০ is not on his reminder');
      if (find.byKey(ValueKey('tg2-wa-$selim')).evaluate().isEmpty) {
        throw TestFailure('no WhatsApp way for Selim');
      }
      await f.shot('cr3-tagada-selim');
      // the server's own reminder for him carries the due link + his number
      final r = await f.net(() => api.postJson('/business/khata/tagada/bulk', {'party_ids': [selim]}));
      final rem = (r['reminders'] as List).cast<Map>();
      if (rem.length != 1 || !'${rem.single['wa_url']}'.contains('880${_selimKhata.substring(1)}')) {
        throw TestFailure('server reminder for Selim: $rem');
      }
      await f.back();
    });
    await f.step('the one button opens BOTH customers', () async {
      await f.waitFor(find.byType(BizDailyScreen), what: 'back on the summary');
      final all = find.byKey(const ValueKey('bizai2-chase-open'));
      await f.scrollToBuilt(all, what: 'the one button');
      final label = _latin(_textOf(find.descendant(of: all, matching: find.byType(Text)).first));
      if (label != _latin(_bn.gbzChaseSendAll('2'))) throw TestFailure('one-button label "$label"');
      await f.tap(all, settleSeconds: 5);
      await f.scrollToBuilt(find.byKey(ValueKey('ldg-row-$selim')), seconds: 20, what: 'Selim\'s reminder');
      await f.scrollToBuilt(find.byKey(ValueKey('ldg-row-$karim')), seconds: 20, what: 'করিম\'s reminder');
      await f.shot('cr3-tagada-both');
      await f.back();
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ cr4
  realityFlow('cr4_stop_link_booking_reminder_skipped_owner_told_bn', 'CRM',
      'Customer taps the stop link of a shop SMS -> the real booking-reminder job skips her and sends the other customer; the owner booking screen says she stopped reminders',
      (f) async {
    await f.home();
    await _bangla(f);
    final api = _apiA(f);
    late int stopId, okId;
    late int adv;
    await f.step('two phone bookings in the next hours (not quiet hours)', () async {
      final page = await f.net(() => api.getJson('/booking/biz'));
      final svc = ((page['services'] as List).cast<Map>())
          .firstWhere((s) => '${s['name']}' == 'চুল কাটা' && s['active'] != false,
              orElse: () => throw TestFailure('seeded service missing: ${page['services']}'));
      // start on the 30-min grid, 09:30-21:30 Dhaka; the tick runs 60 min before
      final nowU = DateTime.now().toUtc();
      var start = nowU.add(const Duration(minutes: 150));
      start = DateTime.utc(start.year, start.month, start.day, start.hour, start.minute < 30 ? 30 : 0)
          .add(Duration(hours: start.minute < 30 ? 0 : 1));
      bool ok(DateTime s) {
        final d = _dhaka(s);
        final m = d.hour * 60 + d.minute;
        return m >= 9 * 60 + 30 && m <= 21 * 60 + 30;
      }
      while (!ok(start)) {
        start = start.add(const Duration(minutes: 30));
      }
      adv = start.subtract(const Duration(minutes: 60)).difference(nowU).inMinutes;
      final iso = '${_dhaka(start).toIso8601String().substring(0, 19)}+06:00';
      Future<int> book(String name, String phone) async {
        final r = await f.net(() => api.postJson('/booking/biz/bookings',
            {'service': svc['id'], 'start': iso, 'name': name, 'phone': phone}));
        return (r['id'] as num).toInt();
      }
      stopId = await book('নাসরিন আক্তার', _nasrin);
      okId = await book('করিম মিয়া', _karim);
      f.note('bookings at $iso, tick +$adv min');
    });
    await f.step('she opens the stop link of the shop\'s SMS (no app, no login) and taps Stop', () async {
      final bizId = ((await f.net(() => api.getJson('/business/profiles')))['selected_id'] as num).toInt();
      Future<Map<String, dynamic>> preview(String phone) => f.net(() => api.postJson('/crm/send/preview',
          {'phone': phone, 'business': bizId, 'text': 'ঈদ অফার', 'lang': 'bn'}));
      final pv = await preview(_nasrin);
      if (pv['opted_out'] != false) throw TestFailure('blocked before any STOP: $pv');
      final m = RegExp(r'https?://\S+/retention/u/[A-Za-z0-9-]+')
          .firstMatch('${(pv['sms'] as Map)['text']}');
      if (m == null) throw TestFailure('no stop link in the shop SMS text: ${pv['sms']}');
      final link = m.group(0)!;
      final g = await f.net(() => http.get(Uri.parse('$link?lang=bn')));
      if (g.statusCode != 200) throw TestFailure('stop page ${g.statusCode}');
      final p = await f.net(() => http.post(Uri.parse('$link?lang=bn')));
      if (p.statusCode != 200) throw TestFailure('stop answered ${p.statusCode}');
      final after = await preview(_nasrin);
      if (after['opted_out'] != true) throw TestFailure('not stopped after the link: $after');
      if ((await preview(_karim))['opted_out'] != false) throw TestFailure('করিম blocked too');
    });
    await f.step('the REAL booking-reminder job: her reminder skipped, the other one sent', () async {
      final r = await f.net(() =>
          api.postJson('/ci-e2e/tick', {'job': 'booking_reminders', 'advance_min': adv}));
      f.note('tick ${r['fake_now']} ${r['output']}');
      Future<List<String>> events(int id) async {
        final b = await f.net(() => api.getJson('/booking/biz/bookings/$id'));
        return ((b['history'] as List?) ?? const []).map((h) => '${(h as Map)['what']}').toList();
      }
      final hs = await events(stopId), ho = await events(okId);
      f.note('history stop=$hs ok=$ho');
      if (!hs.any((e) => e.contains('reminder_skipped_stop'))) {
        throw TestFailure('PRIVACY: the STOP customer\'s reminder was not skipped: $hs');
      }
      if (hs.any((e) => e == 'reminder')) throw TestFailure('PRIVACY: a reminder to the STOP customer');
      if (!ho.any((e) => e == 'reminder')) throw TestFailure('the other customer got no reminder: $ho');
    });
    await f.step('the owner\'s booking screen says she stopped reminders (the other: not)', () async {
      await f.pushScreen(BookingDetailScreen(source: ApiBookingSource(f.app.api), bookingId: stopId),
          settleSeconds: 4);
      await f.waitFor(find.text(_bn.bkgCustomerStopped), seconds: 15,
          what: '"${_bn.bkgCustomerStopped}" on the STOP customer\'s booking');
      await f.shot('cr4-booking-stopped');
      await f.back();
      await f.pushScreen(BookingDetailScreen(source: ApiBookingSource(f.app.api), bookingId: okId),
          settleSeconds: 4);
      await f.waitFor(_sees('করিম মিয়া'), seconds: 15, what: 'the other booking');
      if (find.text(_bn.bkgCustomerStopped).evaluate().isNotEmpty) {
        throw TestFailure('the customer who never said STOP is shown as stopped');
      }
      await f.back();
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ cr5
  realityFlow('cr5_prochar_best_time_from_chats_one_reminder_bn', 'CRM',
      'Prochar post at the best time: the shop chats say 3 pm -> the post reminder at 15:00 Dhaka with the post text; a second tap moves it, never two',
      (f) async {
    await f.home();
    await _bangla(f);
    final api = _apiA(f);
    Future<List<Map<String, dynamic>>> mine() async =>
        (await api.listItems('reminders')).where((r) => '${r['title']}'.startsWith('পোস্ট দিন:') &&
            r['done'] != true).toList();
    await f.step('the marketing plan exists (built from the shop\'s real numbers)', () async {
      final ov = await f.net(() => api.getJson('/mkt'));
      if (ov['plan'] == null) {
        await f.net(() => api.postJson('/mkt/profile', {
              'answers': {
                'business_type': 'grocery', 'area': 'মিরপুর ১০, ঢাকা', 'delivery': 'city',
                'customers': ['families', 'office'], 'price_level': 'mid',
                'goals': ['more_sales', 'repeat'], 'budget': '0',
                'channels': ['facebook', 'whatsapp'], 'tone': 'friendly', 'offers': ['none'],
              },
            }));
        await f.net(() => api.postJson('/mkt/generate'));
      }
      final plan = (await f.net(() => api.getJson('/mkt')))['plan'] as Map?;
      if (plan == null || !'${plan['items']}'.contains('post1')) throw TestFailure('no post1 in the plan');
    });
    await f.step('⏰ on post 1 -> "বিকেল ৩টা" (from the chats) + ONE server reminder at 15:00 Dhaka', () async {
      await f.pushScreen(const MktEngineScreen(), settleSeconds: 5);
      final btn = find.byKey(const ValueKey('gbz-remind-post1'));
      await f.scrollToBuilt(btn, seconds: 20, what: 'the remind button on post 1');
      await f.tester.ensureVisible(btn);
      await f.pumpFor(const Duration(milliseconds: 400));
      await f.tap(btn, settleSeconds: 0.5);
      await f.waitFor(_sees('বিকেল ৩টা'), seconds: 15, what: 'the best hour from the chats (বিকেল ৩টা)');
      await f.shot('cr5-remind-3pm');
      final rs = await f.net(mine);
      if (rs.length != 1) throw TestFailure('${rs.length} prochar reminders (want 1): $rs');
      final due = DateTime.parse('${rs.single['due_at']}').toUtc().add(const Duration(hours: 6));
      if (due.hour != 15 || due.minute != 0) throw TestFailure('reminder at ${rs.single['due_at']} (want 15:00 Dhaka)');
      if ('${rs.single['notes']}'.trim().isEmpty) throw TestFailure('the reminder has no post text');
    });
    await f.step('a second tap moves the same reminder — never two', () async {
      final before = await f.net(mine);
      final s = find.byType(SnackBar);
      if (s.evaluate().isNotEmpty) {
        ScaffoldMessenger.of(f.tester.element(s.first)).removeCurrentSnackBar();
        await f.pumpFor(const Duration(milliseconds: 600));
      }
      await f.tap(find.byKey(const ValueKey('gbz-remind-post1')), settleSeconds: 0.5);
      await f.waitFor(_sees('বিকেল ৩টা'), seconds: 15, what: 'the answer again');
      final after = await f.net(mine);
      if (after.length != 1 || after.single['id'] != before.single['id']) {
        throw TestFailure('second tap: $after (was $before)');
      }
      final r = await f.net(() => api.postJson('/bizai/prochar/remind', {'item_id': 'post1'}));
      if (r['basis'] != 'customers' || r['hour'] != 15 || r['reminder_id'] != before.single['id']) {
        throw TestFailure('server answer: $r');
      }
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 5));
}
