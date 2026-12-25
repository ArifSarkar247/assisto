// meet05 (mockup 05, owner yes 24 Dec): Team meetings pages.
//  * lobby: the cap line comes from the SERVER (never "25 people"), the AI
//    notes price is shown before use, loading / empty / offline honest,
//    a full meeting says the real cap;
//  * minutes: the Profit-Guard price is on the button BEFORE any POST, a
//    short balance opens the credits path and never calls the AI, the
//    reminder + Send to everyone work;
//  * call: 6 tiles + "+2 more", speaking first, me always shown, AI notes
//    chip, hand raise, host waiting room bar;
//  * AI notes listener: only while on, honest when the phone can't listen;
//  * enter with AI notes on: the notice first, then enter (seen).
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/realtime/realtime_transport.dart' show RealtimeEvent;
import 'package:assisto/state.dart';
import 'package:assisto/team_meetings/meeting_call_screen.dart';
import 'package:assisto/team_meetings/meeting_minutes_screen.dart';
import 'package:assisto/team_meetings/meeting_notes.dart';
import 'package:assisto/team_meetings/team_meeting_api.dart';
import 'package:assisto/team_meetings/team_meetings_screen.dart';

import 'fake_api.dart';
import 'fake_team_meetings.dart';
import 'meeting_shots.dart' show meetingShotController, ShotScreenService;

Widget app(Widget home, {String lang = 'en'}) {
  final s = AppState()
    ..api = FakeApi(lang: lang)
    ..user = AppUser(
      id: 1,
      name: 'Rahim',
      phone: '0',
      email: '',
      autonomyLevel: 2,
      language: lang,
    )
    ..locale = Locale(lang)
    ..loading = false;
  return ChangeNotifierProvider<AppState>.value(
    value: s,
    child: MaterialApp(
      locale: Locale(lang),
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      supportedLocales: AppLocalizations.supportedLocales,
      home: home,
    ),
  );
}

void phone(WidgetTester tester, {double h = 800}) {
  tester.view.physicalSize = Size(360, h) * 3;
  tester.view.devicePixelRatio = 3;
  addTearDown(tester.view.reset);
}

class _Engine implements NotesEngine {
  _Engine({this.ok = true});
  final bool ok;
  void Function(String)? onFinal;
  int listens = 0;
  int stops = 0;
  @override
  Future<bool> init() async => ok;
  @override
  Future<void> listen(
    String localeId,
    void Function(String text) f,
    void Function() onDone,
  ) async {
    listens++;
    onFinal = f;
  }

  @override
  Future<void> stop() async => stops++;
}

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));
  final en = lookupAppLocalizations(const Locale('en'));

  group('lobby', () {
    testWidgets('cap line + AI price come from the server, never "25"', (
      tester,
    ) async {
      phone(tester, h: 1400);
      final api = FakeTeamMeetingApi(
        listAnswer: meetList('en', max: 6, maxMinutes: 90),
      );
      await tester.pumpWidget(
        app(TeamMeetingsScreen(api: api, now: meetClock)),
      );
      await tester.pump();
      await tester.pump();
      expect(find.text(en.tmeetCapLine('6', '90')), findsOneWidget);
      expect(find.textContaining('25'), findsNothing);
      // the AI notes price BEFORE use (worst case for one summary)
      expect(find.text(en.tmeetAiNotesPrice('20')), findsOneWidget);
      expect(find.text(en.tmeetInMin('10')), findsOneWidget);
      expect(find.text('lifeassisto.com/m/KDR-4821'), findsOneWidget);
      expect(find.text(en.tmeetPeople('8')), findsOneWidget);
    });

    testWidgets('loading, then offline honest with Retry', (tester) async {
      phone(tester);
      final api = FakeTeamMeetingApi(fail: Exception('offline'));
      await tester.pumpWidget(
        app(TeamMeetingsScreen(api: api, now: meetClock)),
      );
      expect(find.byKey(const Key('tmeet-failed')), findsNothing);
      await tester.pump();
      await tester.pump();
      expect(find.byKey(const Key('tmeet-failed')), findsOneWidget);
      expect(find.text(en.tmeetLoadFailed), findsOneWidget);
      api.fail = null;
      await tester.tap(find.text(en.retry));
      await tester.pump();
      await tester.pump();
      expect(find.byKey(const Key('tmeet-failed')), findsNothing);
      expect(api.calls.where((c) => c == 'list').length, 2);
    });

    testWidgets('empty: one clear action', (tester) async {
      phone(tester, h: 1400); // the cap line sits under the settings card
      final api = FakeTeamMeetingApi(
        listAnswer: {'meetings': const [], 'max': 8},
      );
      await tester.pumpWidget(
        app(TeamMeetingsScreen(api: api, now: meetClock)),
      );
      await tester.pump();
      await tester.pump();
      expect(find.byKey(const Key('tmeet-empty')), findsOneWidget);
      expect(find.text(en.tmeetCapLine('8', '90')), findsOneWidget);
    });

    testWidgets('a full meeting says the real cap', (tester) async {
      phone(tester, h: 1400);
      final api = FakeTeamMeetingApi(listAnswer: meetList('en', max: 6))
        ..enterError = meetErr(409, 'full', {'max': 6});
      await tester.pumpWidget(
        app(TeamMeetingsScreen(api: api, now: meetClock)),
      );
      await tester.pump();
      await tester.pump();
      await tester.tap(find.byKey(const Key('tmeet-join-11')));
      await tester.pump();
      await tester.pump();
      expect(find.text(en.tmeetFull('6')), findsOneWidget);
    });

    testWidgets('AI notes switch on the next hosted meeting is saved on it', (
      tester,
    ) async {
      phone(tester, h: 1400);
      final api = FakeTeamMeetingApi(
        listAnswer: meetList('en')..['meetings'][0]['ai_notes'] = false,
      );
      await tester.pumpWidget(
        app(TeamMeetingsScreen(api: api, now: meetClock)),
      );
      await tester.pump();
      await tester.pump();
      await tester.tap(find.byKey(const Key('tmeet-ai-notes')));
      await tester.pump();
      expect(api.calls, contains('edit 11 ai_notes'));
    });
  });

  group('minutes', () {
    Map<String, dynamic> none(Map<String, dynamic> price) => {
      'meeting_id': 11,
      'title': 'Weekly sales meeting',
      'minutes': null,
      'langs': const [],
      'minutes_price': price,
    };

    testWidgets('the price is shown BEFORE the POST; then charged once', (
      tester,
    ) async {
      phone(tester);
      final api = FakeTeamMeetingApi()
        ..writeAnswer = {
          ...(meetMinutes('en')['minutes'] as Map<String, dynamic>),
          'ok': true,
          'charged': 9,
        };
      await tester.pumpWidget(
        app(
          MeetingMinutesScreen(
            api: api,
            meetingId: 11,
            initial: none(meetPrice(credits: 9, balance: 160)),
            meeting: meetEnded('en'),
          ),
        ),
      );
      await tester.pump();
      expect(find.text(en.tmeetWrite('9')), findsOneWidget);
      expect(find.text(en.tmeetPriceLine('9', '160')), findsOneWidget);
      expect(api.calls.where((c) => c.startsWith('write')), isEmpty);
      await tester.tap(find.byKey(const Key('tmeet-min-write')));
      await tester.pump();
      await tester.pump();
      expect(api.calls.where((c) => c.startsWith('write')).length, 1);
      expect(find.text(en.tmeetCharged('9')), findsOneWidget);
      expect(find.byKey(const Key('tmeet-min-short')), findsOneWidget);
    });

    testWidgets('balance below the price: credits path, NO AI call', (
      tester,
    ) async {
      phone(tester);
      final api = FakeTeamMeetingApi();
      int? asked;
      await tester.pumpWidget(
        app(
          MeetingMinutesScreen(
            api: api,
            meetingId: 11,
            initial: none(meetPrice(credits: 9, balance: 4)),
            meeting: meetEnded('en'),
            onNeedCredits: (ctx, need) async {
              asked = need;
              return false;
            },
          ),
        ),
      );
      await tester.pump();
      expect(find.text(en.tmeetNeedCredits), findsOneWidget);
      expect(find.text(en.tmeetPriceLine('9', '4')), findsOneWidget);
      await tester.tap(find.byKey(const Key('tmeet-min-write')));
      await tester.pump();
      expect(asked, 9);
      expect(api.calls.where((c) => c.startsWith('write')), isEmpty);
    });

    testWidgets('cut / unusable summary: honest line, nothing shown as done', (
      tester,
    ) async {
      phone(tester);
      final api = FakeTeamMeetingApi()
        ..writeAnswer = {
          'ok': false,
          'charged': 0,
          'refunded': 9,
          'detail': 'The summary was cut off — no credits were used.',
        };
      await tester.pumpWidget(
        app(
          MeetingMinutesScreen(
            api: api,
            meetingId: 11,
            initial: none(meetPrice()),
            meeting: meetEnded('en'),
          ),
        ),
      );
      await tester.pump();
      await tester.tap(find.byKey(const Key('tmeet-min-write')));
      await tester.pump();
      await tester.pump();
      expect(find.textContaining('no credits were used'), findsOneWidget);
      expect(find.byKey(const Key('tmeet-min-short')), findsNothing);
    });

    testWidgets('summary: decisions, tasks, reminder, send to everyone', (
      tester,
    ) async {
      phone(tester, h: 1400);
      final api = FakeTeamMeetingApi();
      final reminders = <String>[];
      await tester.pumpWidget(
        app(
          MeetingMinutesScreen(
            api: api,
            meetingId: 11,
            initial: meetMinutes('en'),
            meeting: meetEnded('en'),
            onReminder: (title, due) async {
              reminders.add(title);
              return true;
            },
          ),
        ),
      );
      await tester.pump();
      expect(find.text(en.tmeetInShort), findsOneWidget);
      expect(
        find.text('1. Add a second courier for Chattogram.'),
        findsOneWidget,
      );
      expect(find.text('Compare courier prices'), findsOneWidget);
      expect(find.textContaining('Written by AI'), findsOneWidget);
      // meta: title · date · 42 min · 8 people
      expect(find.textContaining(en.tmeetMinutesLen('42')), findsOneWidget);
      await tester.tap(find.byKey(const Key('tmeet-min-remind-0')));
      await tester.pump();
      expect(reminders, ['Compare courier prices']);
      await tester.tap(find.byKey(const Key('tmeet-min-send')));
      await tester.pump();
      await tester.pump();
      expect(api.calls, contains('send 11 en'));
      expect(find.text(en.tmeetSent), findsOneWidget);
    });

    testWidgets('a guest sees no price and no write button', (tester) async {
      phone(tester);
      final api = FakeTeamMeetingApi();
      await tester.pumpWidget(
        app(
          MeetingMinutesScreen(
            api: api,
            meetingId: 11,
            initial: const {'meeting_id': 11, 'minutes': null, 'langs': []},
            meeting: {...meetEnded('en'), 'is_host': false}
              ..remove('minutes_price'),
          ),
        ),
      );
      await tester.pump();
      expect(find.text(en.tmeetNoMinutesGuest), findsOneWidget);
      expect(find.byKey(const Key('tmeet-min-write')), findsNothing);
    });
  });

  group('call', () {
    testWidgets('6 tiles + "+2 more", speaking first, me shown, AI chip', (
      tester,
    ) async {
      phone(tester);
      final c = meetingShotController('en');
      await tester.pumpWidget(
        app(
          MeetingCallScreen(
            api: FakeTeamMeetingApi(),
            snapshot: meetSnap('en'),
            controller: c,
            screenService: ShotScreenService(),
          ),
        ),
      );
      await tester.pump();
      expect(find.byKey(const Key('tmeet-ai-on')), findsOneWidget);
      expect(find.text(en.tmeetMore('2')), findsOneWidget);
      expect(find.byKey(const Key('tmeet-tile-2')), findsOneWidget); // speaking
      expect(find.byKey(const Key('tmeet-tile-1')), findsOneWidget); // me
      expect(find.byKey(const Key('tmeet-tile-8')), findsNothing); // in +2
      expect(find.byKey(const Key('tmeet-screen')), findsOneWidget);
      expect(find.text(en.tmeetLeave), findsOneWidget);
      // hand: shown on my tile
      await tester.tap(find.byKey(const Key('tmeet-hand-btn')));
      await tester.pump();
      expect(find.byKey(const Key('tmeet-hand')), findsOneWidget);
      await tester.pumpWidget(const SizedBox());
      c.dispose();
    });

    testWidgets('host sees the waiting room and lets a person in', (
      tester,
    ) async {
      phone(tester);
      final api = FakeTeamMeetingApi();
      final c = meetingShotController('en');
      await tester.pumpWidget(
        app(
          MeetingCallScreen(
            api: api,
            snapshot: meetSnap('en', waiting: 1),
            controller: c,
          ),
        ),
      );
      await tester.pump();
      expect(find.text(en.tmeetWaitingN('1')), findsOneWidget);
      await tester.tap(find.byKey(const Key('tmeet-waiting-bar')));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 600));
      await tester.tap(find.byKey(const Key('tmeet-admit-50')));
      await tester.pump();
      expect(api.calls, contains('admit 11 50'));
      await tester.pumpWidget(const SizedBox());
      c.dispose();
    });

    testWidgets('a hand raised by someone else (meeting.hand) shows', (
      tester,
    ) async {
      phone(tester);
      final c = meetingShotController('en');
      final ev = StreamController<RealtimeEvent>.broadcast();
      await tester.pumpWidget(
        app(
          MeetingCallScreen(
            api: FakeTeamMeetingApi(),
            snapshot: meetSnap('en'),
            controller: c,
            events: ev.stream,
          ),
        ),
      );
      await tester.pump();
      expect(find.byKey(const Key('tmeet-hand')), findsNothing);
      ev.add(
        RealtimeEvent(1, 'meeting.hand', {
          'meeting_id': 11,
          'user_id': 3,
          'up': true,
        }, DateTime(2026)),
      );
      await tester.pump();
      await tester.pump();
      expect(find.byKey(const Key('tmeet-hand')), findsOneWidget);
      expect(find.text(en.tmeetHandUp('Tanvir')), findsOneWidget);
      // another meeting's event is ignored
      ev.add(
        RealtimeEvent(2, 'meeting.hand', {
          'meeting_id': 99,
          'user_id': 4,
          'up': true,
        }, DateTime(2026)),
      );
      await tester.pump();
      expect(find.byKey(const Key('tmeet-hand')), findsOneWidget);
      await tester.pumpWidget(const SizedBox());
      c.dispose();
      await ev.close();
    });
  });

  group('AI notes listener', () {
    test('sends only while on; honest when the phone cannot listen', () async {
      final sent = <String>[];
      final e = _Engine();
      final n = MeetingNotesListener(
        engine: e,
        send: (t) async => sent.add(t),
        localeId: 'bn_BD',
        inCall: () => true,
      );
      e.onFinal?.call('x');
      expect(sent, isEmpty);
      await n.setActive(true);
      expect(e.listens, 1);
      e.onFinal!('আজকের বিক্রি ৮৬%');
      expect(sent, ['আজকের বিক্রি ৮৬%']);
      await n.setActive(false);
      e.onFinal!('after off');
      expect(sent.length, 1);
      expect(e.stops, 1);
      n.dispose();

      final bad = MeetingNotesListener(
        engine: _Engine(ok: false),
        inCall: () => true,
        send: (t) async => sent.add(t),
        localeId: 'en_US',
      );
      await bad.setActive(true);
      expect(bad.available, isFalse);
      bad.dispose();

      // no call holds the audio route: never listens
      final idle = _Engine();
      final n3 = MeetingNotesListener(
        engine: idle,
        send: (t) async => sent.add(t),
        localeId: 'bn_BD',
        inCall: () => false,
      );
      await n3.setActive(true);
      expect(idle.listens, 0);
      n3.dispose();
    });
  });

  group('enter with AI notes on', () {
    testWidgets('the notice first, then enter (seen)', (tester) async {
      phone(tester, h: 1400);
      final api = FakeTeamMeetingApi(listAnswer: meetList('en'))
        ..enterError = meetErr(409, 'ai_notice', {
          'notice': 'AI notes are on in this meeting.',
        });
      Map<String, dynamic>? got;
      await tester.pumpWidget(
        app(
          Builder(
            builder: (ctx) => Scaffold(
              body: TextButton(
                onPressed: () async => got = await enterMeeting(ctx, api, 11),
                child: const Text('go'),
              ),
            ),
          ),
        ),
      );
      await tester.tap(find.text('go'));
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('tmeet-ai-notice')), findsOneWidget);
      expect(api.calls, ['enter 11']);
      await tester.tap(find.byKey(const Key('tmeet-ai-notice-ok')));
      await tester.pumpAndSettle();
      expect(api.calls, ['enter 11', 'enter 11 seen']);
      expect(got, isNotNull);
    });
  });

  test('MinutesPrice / MeetingView read the server fields', () {
    final p = MinutesPrice.of({'credits': 9, 'max_credits': 20, 'balance': 4})!;
    expect(p.affordable, isFalse);
    expect(MinutesPrice.of(null), isNull);
    final m = MeetingView(meetSnap('en', n: 8));
    expect(m.max, 8);
    expect(m.full, isTrue);
    expect(m.link, 'lifeassisto.com/m/KDR-4821');
    expect(MeetingView(meetSnap('en', n: 3)).full, isFalse);
  });
}
