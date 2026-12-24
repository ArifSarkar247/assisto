// rows-15-17 (board row 17: Personal secretary) — emulator E2E proof beyond
// flow 31. Run by e2e.yml with group=start+crmsec (seed_crm_sec: flag
// ps_secretary for A; A and B are in each other's My Circle from
// seed_reality). The REAL app against the REAL server, in Bangla; every
// task is picked up from a pasted message on the phone (the message text
// never leaves the phone) and read back from the server.
//
//   sec1  two meetings picked up from messages, 30 min overlapping -> the
//         brief lists both at the PHONE's clock time ("বিকেল ৩:৪০"), warns
//         "৩০ মিনিট সময় মিলে যায়", and the next-meeting card says how long
//         until the first one (bug found here: the brief judged the phone's
//         wall-clock meeting times on the server's Dhaka clock — a phone not
//         on Dhaka time (Probashi; the UTC emulator) saw wrong "today",
//         "next in" and overdue; the app now sends its UTC offset)
//   sec2  a follow-up with a My Circle person (Karim) whose time has passed
//         -> overdue in red ("আজকের সময় পেরিয়েছে"); "Karim-কে মনে করিয়ে দিন"
//         opens the encrypted chat with the ready Bangla draft in the box
//         (nothing sent by itself) and the server notes the nudge time;
//         "শেষ" -> done on the server, gone from the brief
//   sec3  a reminder picked up for today -> "আজকের রিমাইন্ডার" with its time;
//         no network -> honest "আনা গেল না" + আবার চেষ্টা -> back online the
//         brief loads; Bangla at 200 % text: brief + pick-up sheet, no overflow
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/circle_chat_screen.dart';
import 'package:assisto/screens/pa/ps_today_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = DateTime.now().millisecondsSinceEpoch % 100000;
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is EditableText && w.controller.text.contains(s)));

const _bnDigits = ['০', '১', '২', '৩', '৪', '৫', '৬', '৭', '৮', '৯'];
String _bnNum(String s) {
  var o = s;
  for (var i = 0; i < 10; i++) {
    o = o.replaceAll('$i', _bnDigits[i]);
  }
  return o;
}

/// The server's 12-hour Bangla clock (core/logic/ps_brief._hm).
String _bnHm(DateTime d) {
  final h = d.hour, h12 = h % 12 == 0 ? 12 : h % 12;
  final part = h < 4
      ? 'রাত'
      : h < 6
          ? 'ভোর'
          : h < 12
              ? 'সকাল'
              : h < 15
                  ? 'দুপুর'
                  : h < 18
                      ? 'বিকেল'
                      : h < 20
                          ? 'সন্ধ্যা'
                          : 'রাত';
  return '$part ${_bnNum('$h12')}:${_bnNum(d.minute.toString().padLeft(2, '0'))}';
}

/// "3:40 pm" — how a person writes a time in a message.
String _enHm(DateTime d) {
  final h12 = d.hour % 12 == 0 ? 12 : d.hour % 12;
  return '$h12:${d.minute.toString().padLeft(2, '0')} ${d.hour < 12 ? 'am' : 'pm'}';
}

DateTime _ceil10(DateTime d) {
  final m = ((d.minute + 9) ~/ 10) * 10;
  return DateTime(d.year, d.month, d.day, d.hour).add(Duration(minutes: m));
}

String _today() => '/ps/today?tz_offset_min=${DateTime.now().timeZoneOffset.inMinutes}';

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

Future<bool> _reachable() async {
  final hc = HttpClient()..connectionTimeout = const Duration(seconds: 3);
  try {
    final req = await hc.getUrl(Uri.parse('${AppConfig.apiBase}/api/v1/features?fv=2'))
        .timeout(const Duration(seconds: 4));
    final res = await req.close().timeout(const Duration(seconds: 4));
    await res.drain<void>().timeout(const Duration(seconds: 4));
    return true;
  } catch (_) {
    return false;
  } finally {
    hc.close(force: true);
  }
}

/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'sec_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
  final d = await f.tester.runAsync(() => f.h.outDir());
  final ack = File('${d!.path}/acks/$file');
  // ignore: avoid_print
  print('REALITY_NETSPEED $arg $file');
  final end = DateTime.now().add(const Duration(seconds: 40));
  while (DateTime.now().isBefore(end)) {
    await f.tester.pump(const Duration(milliseconds: 250));
    if (await f.tester.runAsync(() => ack.exists()) == true) break;
  }
  final off = arg == 'block';
  await f.eventually(off ? 'the backend is UNREACHABLE' : 'the backend answers again',
      () async => (await _reachable()) != off,
      seconds: off ? 30 : 60);
}

Future<void> _online(RFlow f) async {
  if (!await f.net(_reachable)) await _net(f, 'unblock');
}

Future<void> _openBrief(RFlow f) async {
  await f.pushScreen(const PsTodayScreen(), settleSeconds: 4);
  await f.waitFor(find.byKey(const ValueKey('ps-act-pickup')), seconds: 20, what: 'the brief');
}

/// Pick one task up from a pasted message: kind chip, own title, optional
/// My Circle person; returns after "যোগ হয়েছে" and the brief reloaded.
Future<void> _pickUp(RFlow f, String message, String kind, String title,
    {int? circleId, String? shot}) async {
  await f.tap(find.byKey(const ValueKey('ps-act-pickup')), settleSeconds: 2);
  await f.tester.enterText(find.byKey(const ValueKey('ps-pickup-msg')), message);
  await f.tap(find.byKey(const ValueKey('ps-pickup-find')), settleSeconds: 1);
  final chip = find.byKey(ValueKey('ps-kind-$kind'));
  await f.waitFor(chip, what: 'the kind chips');
  await f.tap(chip, settleSeconds: 1);
  await f.tester.enterText(find.byKey(const ValueKey('ps-pickup-title')), title);
  await f.tester.pump(const Duration(milliseconds: 400));
  if (find.text(_bn.psecNoDateFound).evaluate().isNotEmpty) {
    throw TestFailure('the time in "$message" was not understood');
  }
  if (circleId != null) {
    final pick = find.byKey(const ValueKey('ps-pickup-circle'));
    await f.scrollToBuilt(pick, what: 'pick from My Circle');
    await f.tap(pick, settleSeconds: 3);
    final row = find.byKey(ValueKey('rn-circle-$circleId'));
    await f.waitFor(row, seconds: 15, what: 'Karim in the My Circle picker');
    await f.tap(row, settleSeconds: 2);
  }
  if (shot != null) await f.shot(shot);
  final add = find.byKey(const ValueKey('ps-pickup-add'));
  await f.scrollToBuilt(add, what: 'হ্যাঁ, যোগ করুন');
  await f.tap(add, settleSeconds: 3);
  // the server brief has it (a reminder goes through the offline-first
  // reminders store, so it may land a moment after the sheet closes)
  final api = _apiA(f);
  await f.eventually('"$title" on the server brief', () async {
    final b = await api.getJson(_today());
    return '${b['sections']}'.contains(title);
  }, seconds: 30);
  if (!await f.appears(_sees(title), seconds: 4)) {
    await f.tap(find.byTooltip(_bn.retry).first, settleSeconds: 3); // the brief's refresh
  }
  await f.waitFor(_sees(title), seconds: 20, what: '"$title" on the brief');
}

void registerPsSecretaryProofFlows() {
  // ------------------------------------------------------------ sec1
  realityFlow('sec1_meetings_clash_next_phone_clock_bn', 'Personal secretary',
      'Two meetings picked up from messages, overlapping 30 min -> brief at the phone clock time, clash warning, next-meeting card',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final now = DateTime.now();
    var t1 = _ceil10(now.add(const Duration(minutes: 50)));
    var future = true;
    if (t1.add(const Duration(minutes: 90)).day != now.day) {
      t1 = DateTime(now.year, now.month, now.day, 20, 0);
      future = t1.isAfter(now);
      f.note('late in the day: meetings at 20:00/20:30 (next-card check ${future ? 'on' : 'off'})');
    }
    final t2 = t1.add(const Duration(minutes: 30));
    final m1 = 'ব্যাংক লোন মিটিং $_tag', m2 = 'সাপ্লায়ার মিটিং $_tag';
    await f.step('pick up two meetings from pasted messages', () async {
      await _openBrief(f);
      f.expectHttp('GET', '/ps/today');
      await _pickUp(f, 'Meeting with the bank manager today at ${_enHm(t1)}', 'meeting', m1,
          shot: 'sec1-pickup-meeting');
      await _pickUp(f, 'Meeting with the supplier today at ${_enHm(t2)}', 'meeting', m2);
      final rows = await f.net(() => api.listItems('pa_schedule'));
      String startOf(String title) => '${rows.firstWhere((r) => '$r'.contains(title),
          orElse: () => throw TestFailure('"$title" not on the server: $rows'))}';
      final want1 = t1.toIso8601String().substring(0, 16);
      if (!startOf(m1).contains(want1)) throw TestFailure('meeting 1 not saved at $want1: ${startOf(m1)}');
    });
    await f.step('brief: both at the phone clock time, the 30-min clash, the next card', () async {
      final l1 = '${_bnHm(t1)} — $m1', l2 = '${_bnHm(t2)} — $m2';
      await f.waitFor(_sees(l1), seconds: 15, what: '"$l1"');
      await f.waitFor(_sees(l2), seconds: 15, what: '"$l2"');
      final clash = 'অন্য মিটিং-এর সাথে ${_bnNum('30')} মিনিট সময় মিলে যায়';
      if (_sees(clash).evaluate().isEmpty) throw TestFailure('no clash warning "$clash"');
      if (future) {
        await f.waitFor(_sees('পরের মিটিং'), seconds: 10, what: 'the next-meeting card');
        if (_sees(m1).evaluate().length < 2) throw TestFailure('the next card does not name "$m1"');
      }
      await f.shot('sec1-brief-clash');
      final b = await f.net(() => api.getJson(_today()));
      final sec = ((b['sections'] as List).cast<Map>()).firstWhere((s) => s['key'] == 'meetings');
      final mine = ((sec['lines'] as List).cast<Map>()).where((l) => '${l['title']}'.contains('$_tag')).toList();
      if (mine.length != 2 || mine.any((l) => l['clash'] != true)) throw TestFailure('server lines: $mine');
      if (future && !'${b['next']?['bn']}'.contains(m1)) throw TestFailure('server next: ${b['next']}');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ sec2
  realityFlow('sec2_followup_circle_overdue_remind_done_bn', 'Personal secretary',
      'Follow-up with a My Circle person past its time -> overdue in red; Remind opens the encrypted chat with the ready draft, nothing sent; Done -> gone',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final title = 'কোটেশন পাঠানো $_tag';
    late int circleId, fid;
    final now = DateTime.now();
    final overdue = now.hour >= 3;
    final due = overdue
        ? DateTime(now.year, now.month, now.day, now.hour - 2, (now.minute ~/ 10) * 10)
        : _ceil10(now.add(const Duration(hours: 2)));
    await f.step('Karim is in My Circle (server)', () async {
      final m = await f.net(() => api.getJson('/circle/members'));
      final rows = ((m['results'] ?? m['members'] ?? const []) as List).cast<Map>();
      final k = rows.firstWhere((r) => '${r['name']}'.contains(Seed.nameB) && '${r['state'] ?? 'accepted'}' == 'accepted',
          orElse: () => throw TestFailure('B not in A\'s circle: $rows'));
      circleId = (k['id'] as num).toInt();
    });
    await f.step('pick up the follow-up with Karim from his message', () async {
      await _openBrief(f);
      await _pickUp(f, 'Karim: please send the quotation today at ${_enHm(due)}', 'followup', title,
          circleId: circleId, shot: 'sec2-pickup-followup');
      final rows = await f.net(() => api.listItems('pa/followups'));
      final row = rows.firstWhere((r) => '$r'.contains(title),
          orElse: () => throw TestFailure('the follow-up is not on the server: $rows'));
      fid = (row['id'] as num).toInt();
      final ppl = ((row['circle_people'] as List?) ?? const []).cast<Map>();
      if (!ppl.any((p) => p['id'] == circleId)) throw TestFailure('the My Circle person was not kept: $row');
    });
    await f.step(overdue ? 'overdue in red: "আজকের সময় পেরিয়েছে"' : 'due today', () async {
      final b = await f.net(() => api.getJson(_today()));
      final sec = ((b['sections'] as List).cast<Map>()).firstWhere((s) => s['key'] == 'followups');
      final line = ((sec['lines'] as List).cast<Map>()).firstWhere((l) => '${l['title']}' == title);
      if (line['state'] != (overdue ? 'overdue' : 'today')) throw TestFailure('state ${line['state']}');
      if (overdue) {
        await f.waitFor(_sees('আজকের সময় পেরিয়েছে'), what: 'the overdue words');
        if ((b['counts'] as Map)['overdue'] < 1) throw TestFailure('counts: ${b['counts']}');
      } else {
        f.note('run before 03:00: overdue not checked, due-today instead');
      }
      await f.shot('sec2-brief-followup');
    });
    await f.step('"Karim-কে মনে করিয়ে দিন" -> the encrypted chat opens with the draft; nothing sent', () async {
      final remind = find.byKey(ValueKey('ps-remind-$circleId'));
      await f.scrollToBuilt(remind, what: 'the Remind button');
      final mark = f.httpMark;
      await f.tap(remind, settleSeconds: 4);
      await f.waitFor(find.byType(CircleChatScreen), seconds: 20, what: 'the My Circle chat');
      final draft = _bn.psecNudgeText(Seed.nameB, title);
      await f.waitFor(find.byWidgetPredicate((w) => w is EditableText && w.controller.text == draft),
          seconds: 10, what: 'the ready draft in the message box');
      await f.shot('sec2-chat-draft');
      final sent = f.h.recorder.hits.skip(mark).where((x) =>
          x.method == 'POST' && x.path.contains('/circle/') && x.path.contains('message'));
      if (sent.isNotEmpty) throw TestFailure('something was sent by itself: ${sent.map((x) => x.path).toList()}');
      await f.back();
      await f.eventually('the nudge time is on the server', () async {
        final rows = await api.listItems('pa/followups');
        final r = rows.firstWhere((r) => r['id'] == fid);
        return '${r['last_nudged_at'] ?? ''}'.isNotEmpty;
      });
    });
    await f.step('"শেষ" -> done on the server, gone from the brief', () async {
      await f.waitFor(find.byType(PsTodayScreen), what: 'back on the brief');
      final done = find.byKey(ValueKey('ps-done-$fid'));
      await f.scrollToBuilt(done, what: 'the Done button');
      await f.tap(done, settleSeconds: 3);
      await f.waitFor(find.text(_bn.psecDoneToast), seconds: 10, what: 'the done note');
      await f.eventually('done on the server, off the brief', () async {
        final b = await api.getJson(_today());
        return !'${b['sections']}'.contains(title);
      });
      await f.pumpFor(const Duration(seconds: 2));
      if (_sees(title).evaluate().isNotEmpty) throw TestFailure('the done follow-up is still on the brief');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ sec3
  realityFlow('sec3_reminder_offline_retry_bn200', 'Personal secretary',
      'A reminder picked up for today -> the reminders section with its time; no network -> honest error + Try again -> loads; Bangla 200% text, no overflow',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final api = _apiA(f);
    final title = 'বিদ্যুৎ বিল দেওয়া $_tag';
    final now = DateTime.now();
    final at = _ceil10(now.add(const Duration(minutes: 30)));
    final sameDay = at.day == now.day;
    await f.step('pick up a reminder for today -> "আজকের রিমাইন্ডার" with its time', () async {
      await _openBrief(f);
      if (!sameDay) {
        f.note('run within 30 min of midnight: the reminder lands tomorrow, section not checked');
        return;
      }
      await _pickUp(f, 'Pay the electricity bill today at ${_enHm(at)}', 'reminder', title,
          shot: 'sec3-pickup-reminder');
      await f.waitFor(_sees('${_bnHm(at)} — $title'), seconds: 15, what: 'the reminder with its time');
      if (_sees('আজকের রিমাইন্ডার').evaluate().isEmpty) throw TestFailure('no reminders section');
      final b = await f.net(() => api.getJson(_today()));
      if (!'${b['sections']}'.contains(title)) throw TestFailure('not on the server brief');
      await f.shot('sec3-brief-reminder');
    });
    await f.step('no network: honest Bangla error + আবার চেষ্টা; back online it loads', () async {
      await f.backToHome();
      await _net(f, 'block');
      try {
        await f.pushScreen(const PsTodayScreen(), settleSeconds: 2);
        await f.waitFor(find.text(_bn.psecLoadFailed), seconds: 40, what: 'the honest offline error');
        await f.shot('sec3-offline');
      } finally {
        await _net(f, 'unblock');
      }
      await f.tap(find.text(_bn.retry).hitTestable().first, settleSeconds: 5);
      await f.waitFor(find.byKey(const ValueKey('ps-act-pickup')), seconds: 20, what: 'the brief after Try again');
      if (find.text(_bn.psecLoadFailed).evaluate().isNotEmpty) throw TestFailure('still the error');
      if (sameDay) await f.waitFor(_sees(title), seconds: 15, what: 'the reminder after Try again');
    });
    await f.step('Bangla at 200 % text: the brief and the pick-up sheet, no overflow', () async {
      await f.backToHome();
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      try {
        await f.pumpFor(const Duration(seconds: 1));
        await _openBrief(f);
        await f.pumpFor(const Duration(seconds: 2));
        final e1 = f.tester.takeException();
        if (e1 != null) throw TestFailure('brief at 200%: $e1');
        await f.shot('sec3-brief-200');
        await f.tap(find.byKey(const ValueKey('ps-act-pickup')), settleSeconds: 2);
        await f.tester.enterText(find.byKey(const ValueKey('ps-pickup-msg')),
            'Meeting with Karim tomorrow at 4:00 pm');
        await f.tap(find.byKey(const ValueKey('ps-pickup-find')), settleSeconds: 2);
        final e2 = f.tester.takeException();
        if (e2 != null) throw TestFailure('pick-up sheet at 200%: $e2');
        await f.shot('sec3-pickup-200');
        await f.back();
      } finally {
        f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      }
    });
    await f.step('rel-17-18: one odd stored row (year 9999, a lone circle id) never hides the day', () async {
      final odd = await f.net(() => api.createItem('pa_schedule', {
            'title': 'Typo year $_tag', 'kind': 'meeting', 'start': '9999-12-31T23:30:00',
            'duration_min': 120, 'circle_ids': 9, 'status': 'confirmed'}));
      try {
        final b = await f.net(() => api.getJson(_today())); // was HTTP 500 for the whole day
        if (sameDay && !'${b['sections']}'.contains(title)) throw TestFailure('the day is gone: $b');
        await f.backToHome();
        await _openBrief(f);
        if (find.text(_bn.psecLoadFailed).evaluate().isNotEmpty) throw TestFailure('the brief failed');
        if (sameDay) await f.waitFor(_sees(title), seconds: 15, what: 'the reminder next to the odd row');
      } finally {
        await f.net(() => api.deleteItem('pa_schedule', odd['id'] as int));
      }
    });
    await f.step('rel-17-18: an Add whose answer was lost, sent again with its key -> ONE meeting', () async {
      final key = 'e2e-lost-answer-$_tag';
      final body = {'title': 'Lost answer $_tag', 'kind': 'meeting',
          'start': DateTime.now().add(const Duration(days: 1)).toIso8601String().substring(0, 16),
          'duration_min': 30, 'status': 'confirmed'};
      final a = await f.net(() => api.createItemOnce('pa_schedule', body, key));
      final b = await f.net(() => api.createItemOnce('pa_schedule', body, key));
      if (a['id'] != b['id']) throw TestFailure('two rows: ${a['id']} / ${b['id']}');
      final rows = await f.net(() => api.listItems('pa_schedule'));
      final n = rows.where((r) => '${r['title']}' == 'Lost answer $_tag').length;
      if (n != 1) throw TestFailure('$n meetings on the server for one Add');
      await f.net(() => api.deleteItem('pa_schedule', a['id'] as int));
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));
}
