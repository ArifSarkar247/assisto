// meet05 (board row 60: office / team meetings, mockup 05) — emulator E2E
// proof. Run by e2e.yml with group=start+row60 next to the nominee flows
// (same seed). The REAL app against the REAL server, in Bangla.
//
//   mt1  Team meetings lobby: the cap line is the SERVER's number (people
//        per meeting the network carries, measured; meeting length) in
//        Bangla digits — never the old "25 people"; New meeting (voice) ->
//        the card with the lifeassisto.com/m/<code> link -> Start -> the
//        meeting call page (title, people line) -> Leave -> End for
//        everyone -> the server says ended
//   mt2  AI minutes price BEFORE use: a meeting with AI notes on, ended by
//        the host with no notes -> the minutes page shows "Write summary ·
//        N credits" with N and the balance from the server (Profit Guard),
//        nothing charged before the tap; tapping with no notes gives the
//        honest server line and the balance is unchanged (no charge)
import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/meetings_screen.dart';
import 'package:assisto/team_meetings/meeting_call_screen.dart';
import 'package:assisto/team_meetings/meeting_minutes_screen.dart';
import 'package:assisto/team_meetings/team_meeting_api.dart';
import 'package:assisto/team_meetings/team_meetings_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = 'M${DateTime.now().millisecondsSinceEpoch % 100000}';
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

Finder _sees(String s) => find.byWidgetPredicate(
  (w) =>
      (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
      (w is RichText && w.text.toPlainText().contains(s)),
);

String _bnDigits(Object n) => '$n'.split('').map((c) {
  final d = int.tryParse(c);
  return d == null ? c : String.fromCharCode(0x09E6 + d);
}).join();

TeamMeetingApi _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'bn';
  return TeamMeetingApi(c);
}

Future<void> _bangla(RFlow f) async {
  if (f.app.locale?.languageCode != 'bn') {
    await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
    await f.pumpFor(const Duration(seconds: 2));
  }
}

/// Open Team meetings the way a user does: Meetings -> the video-meeting
/// button in the top bar (shown while the corporate_meetings feature is on).
Future<void> _openLobby(RFlow f) async {
  await f.pushScreen(const MeetingsScreen());
  final entry = find.byKey(const Key('tmeet-entry'));
  if (await f.appears(entry, seconds: 8)) {
    await f.tap(entry, settleSeconds: 3);
  } else {
    f.note(
      'corporate_meetings is OFF on this server: no Meetings entry; pushed the lobby',
    );
    await f.pushScreen(const TeamMeetingsScreen());
  }
  await f.waitFor(
    find.byKey(const Key('tmeet-lobby')),
    seconds: 20,
    what: 'Team meetings lobby',
  );
}

Map<String, dynamic>? _find(Map<String, dynamic> list, String title) {
  for (final m in (list['meetings'] as List? ?? const [])) {
    if (m is Map && m['title'] == title) return m.cast<String, dynamic>();
  }
  return null;
}

void registerMeetingRow60Flows() {
  // ------------------------------------------------------------ mt1
  realityFlow(
    'mt1_lobby_cap_create_start_end',
    'Team meetings',
    'Lobby cap line = the server number in Bangla digits (never 25); New meeting (voice) -> card + lifeassisto.com/m link -> Start -> call page -> End for everyone -> server ended',
    (f) async {
      await f.home();
      await _bangla(f);
      final api = _apiA(f);
      final title = 'টিম মিটিং $_tag';
      late int id;
      await f.step('lobby: the cap line is the server number', () async {
        await _openLobby(f);
        final list = (await f.net(() => api.list()))!;
        int n(Object? v) => v is num ? v.toInt() : 0;
        var max = n(list['max']);
        var mins = n(list['max_minutes']);
        for (final m in (list['meetings'] as List? ?? const [])) {
          if (max <= 0 && m is Map) max = n(m['max']);
          if (mins <= 0 && m is Map) mins = n(m['max_minutes']);
        }
        if (max > 0) {
          final want = _bn.tmeetCapLine(
            _bnDigits(max),
            _bnDigits(mins > 0 ? mins : 90),
          );
          await f.waitFor(
            find.text(want),
            seconds: 15,
            what: 'cap line "$want"',
          );
        } else {
          f.note(
            'the meetings list has no "max" yet (empty list): cap line checked after create',
          );
        }
        if (_sees('২৫ জন').evaluate().isNotEmpty ||
            _sees('25 people').evaluate().isNotEmpty) {
          throw TestFailure('the lobby still promises 25 people');
        }
        await f.shot('mt-lobby');
      });
      await f.step('New meeting (voice) -> card with the link', () async {
        await f.tap(find.byKey(const Key('tmeet-new')), settleSeconds: 2);
        await f.waitFor(
          find.byKey(const Key('tmeet-new-title')),
          what: 'new meeting sheet',
        );
        await f.tester.enterText(
          find.byKey(const Key('tmeet-new-title')),
          title,
        );
        await f.pumpFor(const Duration(milliseconds: 500));
        await f.tap(find.text(_bn.tmeetVoice), settleSeconds: 1);
        await f.tap(
          find.byKey(const Key('tmeet-new-create')),
          settleSeconds: 4,
        );
        await f.waitFor(
          _sees(title),
          seconds: 20,
          what: 'the new meeting card',
        );
        final row = _find((await f.net(() => api.list()))!, title);
        if (row == null)
          throw TestFailure('the server has no meeting "$title"');
        id = (row['meeting_id'] ?? row['id']) as int;
        if (row['state'] != 'scheduled' || row['is_host'] != true) {
          throw TestFailure('new meeting on the server: $row');
        }
        await f.waitFor(
          _sees('lifeassisto.com/m/${row['code']}'),
          what: 'the share link',
        );
        final snap = (await f.net(() => api.get(id)))!;
        final max = (snap['max'] as num?)?.toInt() ?? 0;
        if (max < 2)
          throw TestFailure(
            'the snapshot carries no participant cap: max=$max',
          );
        await f.waitFor(find.byKey(const Key('tmeet-cap')), what: 'cap line');
        await f.shot('mt-card');
      });
      await f.step('Join -> the meeting call page; server live', () async {
        final b = find.byKey(Key('tmeet-join-$id'));
        await f.scrollToBuilt(b, what: 'Join');
        await f.tap(b, settleSeconds: 4);
        await f.waitFor(
          find.byType(MeetingCallScreen),
          seconds: 20,
          what: 'meeting call page',
        );
        await f.waitFor(
          find.byKey(const Key('tmeet-call-title')),
          what: 'title',
        );
        await f.waitFor(
          _sees(title),
          what: 'the meeting title on the call page',
        );
        await f.shot('mt-call');
        await f.eventually('server: live, I am in the call', () async {
          final s = await api.get(id);
          return s['state'] == 'live' && s['in_call'] == true;
        });
      });
      await f.step('Leave -> End for everyone -> server ended', () async {
        await f.tap(find.byKey(const Key('tmeet-leave')), settleSeconds: 2);
        await f.waitFor(
          find.byKey(const Key('tmeet-end-all')),
          what: 'host leave sheet',
        );
        await f.tap(find.byKey(const Key('tmeet-end-all')), settleSeconds: 4);
        await f.eventually('server: ended', () async {
          final s = await api.get(id);
          return s['state'] == 'ended';
        });
        if (find.byType(MeetingCallScreen).evaluate().isNotEmpty) {
          throw TestFailure('the call page stayed open after End for everyone');
        }
      });
    },
  );

  // ------------------------------------------------------------ mt2
  realityFlow(
    'mt2_minutes_price_before_use_no_charge',
    'Team meetings',
    'AI notes meeting ended with no notes -> minutes page shows "Write summary · N credits" from the server (Profit Guard) BEFORE any charge; tap -> honest no-notes line, balance unchanged',
    (f) async {
      await f.home();
      await _bangla(f);
      final api = _apiA(f);
      late int id;
      late int credits;
      late int balance;
      await f.step(
        'a meeting with AI notes, ended with no notes (server)',
        () async {
          final m = (await f.net(
            () => api.create(
              title: 'সারাংশ $_tag',
              kind: 'voice',
              aiNotes: true,
              waitingRoom: false,
            ),
          ))!;
          id = (m['meeting_id'] as num).toInt();
          await f.net(() => api.enter(id, aiNoticeSeen: true));
          await f.net(() => api.end(id));
          final mins = (await f.net(() => api.minutes(id)))!;
          final p =
              MinutesPrice.of(mins['minutes_price']) ??
              MinutesPrice.of(
                (await f.net(() => api.get(id)))!['minutes_price'],
              );
          if (p == null || p.credits <= 0) {
            throw TestFailure(
              'the server sends no minutes price for the host: $mins',
            );
          }
          if (p.maxCredits < p.credits)
            throw TestFailure('max price below the price: $mins');
          credits = p.credits;
          balance = p.balance;
        },
      );
      await f.step('the price is on the button BEFORE use', () async {
        await f.pushScreen(MeetingMinutesScreen(api: api, meetingId: id));
        final want = balance >= credits
            ? _bn.tmeetWrite(_bnDigits(credits))
            : _bn.tmeetNeedCredits;
        await f.waitFor(find.text(want), seconds: 20, what: 'button "$want"');
        await f.waitFor(
          find.text(_bn.tmeetPriceLine(_bnDigits(credits), _bnDigits(balance))),
          what: 'price + balance line',
        );
        await f.shot('mt-minutes-price');
        final mins = (await f.net(() => api.minutes(id)))!;
        if (mins['minutes'] != null)
          throw TestFailure('minutes exist before the tap: $mins');
      });
      await f.step('tap with no notes -> honest line, nothing charged', () async {
        if (balance < credits) {
          f.note(
            'balance $balance < price $credits: the credits path is the proof; no AI call',
          );
          return;
        }
        await f.tap(find.byKey(const Key('tmeet-min-write')), settleSeconds: 4);
        await f.waitFor(
          find.byKey(const Key('tmeet-min-line')),
          seconds: 20,
          what: 'the honest line',
        );
        await f.shot('mt-minutes-no-notes');
        final after = MinutesPrice.of(
          (await f.net(() => api.minutes(id)))!['minutes_price'],
        );
        if (after != null && after.balance != balance) {
          throw TestFailure(
            'balance changed with no summary: $balance -> ${after.balance}',
          );
        }
      });
    },
  );
}
