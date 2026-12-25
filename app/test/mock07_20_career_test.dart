// mock07 + mock20 (owner mockups 07_job_alerts, 07_job_apply_cv,
// 20_job_reliefweb_card; board rows 27/28): app part.
//   * Job alerts screen: searches with on/off, how often, new today / last
//     checked, "Off"; switch -> PATCH; the 5-alert limit shows the server's
//     words and the switch goes back; prefs switches; empty state; Bangla
//     digits, 200 % text, dark.
//   * Apply by email with the CV: file name + size + "will be attached",
//     Gmail label; the native hand-off gets To / Subject / letter / the PDF
//     path; no email app -> honest line + share; no CV -> make-CV + mailto.
//   * ReliefWeb card: "Source: ReliefWeb", organisation · city, deadline line
//     (track hint on the first), link-only note.
//   * job_alert push -> Job alerts; file names; channel answers.
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:assisto/api.dart' show ApiException;
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/push/push_payload.dart';
import 'package:assisto/screens/career/job_alerts_screen.dart';
import 'package:assisto/screens/career/job_find_screen.dart';
import 'package:assisto/services/email_apply.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/chatnav.dart';
import 'package:assisto/widgets/jobs_apply_email.dart';

import 'fake_api.dart';
import 'fake_career.dart';

/// FakeApi + the alert writes (PATCH / prefs) recorded.
class _AlertsApi extends FakeApi {
  _AlertsApi({required super.lang, super.mode, this.limit = false});
  final bool limit;
  final patches = <String, Map<String, dynamic>>{};
  final posts = <String, Map<String, dynamic>>{};

  @override
  Future<Map<String, dynamic>> patchJson(String path, [Map<String, dynamic> body = const {}]) async {
    patches[path] = body;
    if (limit && body['alert'] == true) {
      throw ApiException('Up to 5 searches can have alerts on at once. Turn one off first.', 400);
    }
    final id = int.parse(path.split('/').last);
    final row = (fakeCareerAlerts(bn: false, empty: false)['searches'] as List).cast<Map<String, dynamic>>().firstWhere(
      (s) => s['id'] == id,
    );
    return {...row, ...body};
  }

  @override
  Future<Map<String, dynamic>> postJson(String path, [Map<String, dynamic> body = const {}]) async {
    if (path.startsWith('/career/alerts')) {
      posts[path] = body;
      if (path == '/career/alerts/prefs') return {'deadline_remind': true, 'quiet': true, ...body};
      return {'id': 9, 'alert': true, 'freq': 'daily', 'last_checked': '', 'new_today': 0, ...body};
    }
    return super.postJson(path, body);
  }
}

AppState _state(String lang, FakeApi api) {
  final s = AppState();
  s.api = api;
  s.user = AppUser(id: 1, name: 'A', phone: '01712345678', email: '', autonomyLevel: 2, language: lang);
  s.locale = Locale(lang);
  s.loading = false;
  s.online = true;
  return s;
}

Widget _app(Widget home, {String lang = 'en', FakeApi? api, double scale = 1.0, bool dark = false}) =>
    ChangeNotifierProvider<AppState>.value(
      value: _state(lang, api ?? FakeApi(lang: lang)),
      child: MaterialApp(
        key: UniqueKey(),
        locale: Locale(lang),
        theme: dark ? AssistoTheme.dark : AssistoTheme.light,
        supportedLocales: AppLocalizations.supportedLocales,
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        builder: (ctx, child) => MediaQuery(
          data: MediaQuery.of(ctx).copyWith(textScaler: TextScaler.linear(scale)),
          child: child!,
        ),
        home: home,
      ),
    );

Future<void> _settle(WidgetTester tester, [int n = 12]) async {
  for (var i = 0; i < n; i++) {
    await tester.pump(const Duration(milliseconds: 60));
  }
}

void _phone(WidgetTester tester, {double height = 2400}) {
  tester.view.physicalSize = Size(360 * 3, height * 3);
  tester.view.devicePixelRatio = 3.0;
  addTearDown(tester.view.reset);
}

final _ascii = RegExp(r'[0-9]');

void _noAsciiDigits(WidgetTester tester) {
  for (final w in tester.widgetList<Text>(find.byType(Text))) {
    final s = w.data ?? w.textSpan?.toPlainText() ?? '';
    if (s.contains('http') || s.contains('@') || s.contains('.pdf') || s.contains('KB')) continue;
    expect(_ascii.hasMatch(s), isFalse, reason: 'ASCII digit in Bangla UI: "$s"');
  }
}

/// Hosts the apply page behind a button so its pop result can be read.
class _Host extends StatefulWidget {
  const _Host(this.page);
  final Widget page;
  @override
  State<_Host> createState() => _HostState();
}

class _HostState extends State<_Host> {
  String? result = 'none';
  @override
  Widget build(BuildContext context) => Scaffold(
    body: Center(
      child: TextButton(
        onPressed: () async {
          final r = await Navigator.of(context).push<String>(MaterialPageRoute(builder: (_) => widget.page));
          setState(() => result = r);
        },
        child: Text('open:$result'),
      ),
    ),
  );
}

JobsApplyPage _page({bool bn = false, bool gmail = true, bool cv = true, Directory? dir}) => JobsApplyPage(
  jobTitle: 'Junior Accountant',
  company: 'Acme Foods Ltd',
  deadline: '2026-12-24',
  jobId: 1,
  to: 'hr@acmefoods.com.bd',
  subject: 'Application for the Junior Accountant position',
  body: 'Dear Hiring Manager, I would like to apply.',
  attachSupported: true,
  gmailOverride: gmail,
  cvSource: () async => cv ? (name: 'Rahim Uddin', bytes: fakeCvPdfBytes()) : null,
  cvWriter: (bytes, name) async {
    final f = File('${(dir ?? Directory.systemTemp.createTempSync('mock07')).path}/$name');
    await f.writeAsBytes(bytes);
    return f;
  },
);

/// The CV card leaves "loading" once the (real) file write finished.
Future<void> _untilCv(WidgetTester tester) async {
  for (var i = 0; i < 60; i++) {
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 50)));
    await tester.pump(const Duration(milliseconds: 20));
    if (find.byKey(const ValueKey('mk07-cv-loading')).evaluate().isEmpty &&
        find.byType(JobsApplyPage).evaluate().isNotEmpty) {
      return;
    }
  }
}

void main() {
  late AppLocalizations en;
  late AppLocalizations bn;
  setUpAll(() async {
    en = await AppLocalizations.delegate.load(const Locale('en'));
    bn = await AppLocalizations.delegate.load(const Locale('bn'));
  });

  group('job alerts screen (07_job_alerts)', () {
    testWidgets('searches: on/off, how often, new today, Off; preview; prefs; approved-sources note', (tester) async {
      _phone(tester);
      await tester.pumpWidget(_app(const JobAlertsScreen()));
      await _settle(tester);
      expect(find.text(en.mk07AlertsTitle), findsOneWidget);
      expect(find.byKey(const ValueKey('mk07-preview')), findsOneWidget);
      expect(find.text('${en.mk07NewJobsTitle('3', 'Accountant')}, Dhaka'), findsOneWidget);
      expect(find.text(en.mk07PreviewCaption), findsOneWidget);
      expect(find.text(en.mk07MySearches), findsOneWidget);
      expect(find.text('Accountant · Dhaka'), findsOneWidget);
      expect(find.text('${en.mk07FreqDaily} · ${en.mk07NewToday('3')}'), findsOneWidget);
      expect(find.text('Bank officer · ${en.mk07AnyPlace}'), findsOneWidget);
      expect(find.text('${en.mk07FreqWeekly} · ${en.mk07NotChecked}'), findsOneWidget);
      expect(find.text(en.mk07Off), findsOneWidget);
      expect(tester.widget<Switch>(find.byKey(const ValueKey('mk07-switch-1'))).value, isTrue);
      expect(tester.widget<Switch>(find.byKey(const ValueKey('mk07-switch-3'))).value, isFalse);
      expect(find.text(en.mk07DeadlineRemind), findsOneWidget);
      expect(find.text(en.mk07Quiet), findsOneWidget);
      await tester.ensureVisible(find.text(en.mk07SourcesNote));
      expect(find.text(en.mk07SourcesNote), findsOneWidget);
    });

    testWidgets('switch ON -> PATCH alert:true; quiet switch -> prefs POST', (tester) async {
      _phone(tester);
      final api = _AlertsApi(lang: 'en');
      await tester.pumpWidget(_app(const JobAlertsScreen(), api: api));
      await _settle(tester);
      await tester.tap(find.byKey(const ValueKey('mk07-switch-3')));
      await _settle(tester);
      expect(api.patches['/career/alerts/3'], {'alert': true});
      expect(tester.widget<Switch>(find.byKey(const ValueKey('mk07-switch-3'))).value, isTrue);
      expect(find.text(en.mk07AlertOnToast), findsOneWidget);
      await tester.ensureVisible(find.byKey(const ValueKey('mk07-quiet')));
      await tester.tap(find.byKey(const ValueKey('mk07-quiet')));
      await _settle(tester);
      expect(api.posts['/career/alerts/prefs'], {'quiet': false});
      expect(tester.widget<Switch>(find.byKey(const ValueKey('mk07-quiet'))).value, isFalse);
    });

    testWidgets('6th alert: the server limit is shown and the switch goes back off', (tester) async {
      _phone(tester);
      final api = _AlertsApi(lang: 'en', limit: true);
      await tester.pumpWidget(_app(const JobAlertsScreen(), api: api));
      await _settle(tester);
      await tester.tap(find.byKey(const ValueKey('mk07-switch-3')));
      await _settle(tester);
      expect(find.textContaining('Up to 5 searches'), findsOneWidget);
      expect(tester.widget<Switch>(find.byKey(const ValueKey('mk07-switch-3'))).value, isFalse);
    });

    testWidgets('+ New sheet: empty query refused, then POST with how often', (tester) async {
      _phone(tester);
      final api = _AlertsApi(lang: 'en');
      await tester.pumpWidget(_app(const JobAlertsScreen(), api: api));
      await _settle(tester);
      await tester.tap(find.text(en.mk07New));
      await _settle(tester);
      expect(find.text(en.mk07AddTitle), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('mk07-new-save')));
      await _settle(tester);
      expect(find.text(en.crrJobsQueryNeeded), findsOneWidget);
      await tester.enterText(find.byKey(const ValueKey('mk07-new-q')), 'officer');
      await tester.tap(find.text(en.mk07FreqWeekly).last);
      await _settle(tester);
      await tester.tap(find.byKey(const ValueKey('mk07-new-save')));
      await _settle(tester);
      expect(api.posts['/career/alerts'], {'q': 'officer', 'loc': '', 'freq': 'weekly'});
      expect(find.text('officer · ${en.mk07AnyPlace}'), findsOneWidget);
    });

    testWidgets('empty: an add button, no preview', (tester) async {
      _phone(tester);
      await tester.pumpWidget(
        _app(
          const JobAlertsScreen(),
          api: FakeApi(lang: 'en', mode: FakeMode.empty),
        ),
      );
      await _settle(tester);
      expect(find.text(en.mk07Empty), findsOneWidget);
      expect(find.byKey(const ValueKey('mk07-preview')), findsNothing);
    });

    testWidgets('Bangla, 200% text, dark: no overflow, Bangla digits', (tester) async {
      _phone(tester, height: 4200);
      await tester.pumpWidget(_app(const JobAlertsScreen(), lang: 'bn', scale: 2.0, dark: true));
      await _settle(tester);
      expect(tester.takeException(), isNull);
      expect(find.text(bn.mk07AlertsTitle), findsOneWidget);
      expect(find.textContaining(bn.mk07NewToday('৩')), findsOneWidget);
      _noAsciiDigits(tester);
    });
  });

  group('apply by email with the CV (07_job_apply_cv)', () {
    const ch = EmailApply.channel;
    final calls = <MethodCall>[];
    String answer = EmailApply.gmail;
    setUp(() {
      calls.clear();
      answer = EmailApply.gmail;
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(ch, (c) async {
        calls.add(c);
        return c.method == 'send' ? answer : {'gmail': true, 'email_apps': 1};
      });
    });
    tearDown(
      () => TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(ch, null),
    );

    testWidgets('CV card + Gmail label; Open hands To/Subject/letter/PDF to Gmail and returns the address', (
      tester,
    ) async {
      _phone(tester);
      final dir = Directory.systemTemp.createTempSync('mock07');
      addTearDown(() => dir.deleteSync(recursive: true));
      await tester.pumpWidget(_app(_Host(_page(dir: dir))));
      await tester.tap(find.text('open:none'));
      await _untilCv(tester);
      await _settle(tester);
      expect(find.text(en.mk07ApplyTitle), findsOneWidget);
      expect(find.textContaining('Junior Accountant · Acme Foods Ltd · '), findsOneWidget);
      expect(find.text('Rahim_Uddin_CV.pdf'), findsOneWidget);
      expect(find.text(en.mk07CvAttachLine('184')), findsOneWidget);
      expect(find.text(en.mk07ApplyOpenGmail), findsOneWidget);
      expect(find.text(en.mk07ApplyNoteGmail), findsOneWidget);
      expect(find.text(en.mk07ApplyPolish), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('jh-apply-open')));
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 100)));
      await _settle(tester);
      final send = calls.where((c) => c.method == 'send').single;
      final a = (send.arguments as Map).cast<String, dynamic>();
      expect(a['to'], 'hr@acmefoods.com.bd');
      expect(a['subject'], 'Application for the Junior Accountant position');
      expect(a['body'], 'Dear Hiring Manager, I would like to apply.');
      expect(a['path'], '${dir.path}/Rahim_Uddin_CV.pdf');
      expect(File(a['path'] as String).readAsBytesSync().take(4), [0x25, 0x50, 0x44, 0x46]);
      expect(find.text('open:hr@acmefoods.com.bd'), findsOneWidget);
    });

    testWidgets('a bad address is refused before anything opens', (tester) async {
      _phone(tester);
      await tester.pumpWidget(_app(_page()));
      await _untilCv(tester);
      await _settle(tester);
      await tester.enterText(find.byKey(const ValueKey('jh-apply-to')), 'hr@');
      await tester.tap(find.byKey(const ValueKey('jh-apply-open')));
      await _settle(tester);
      expect(find.text(en.jh27ApplyBadEmail), findsOneWidget);
      expect(calls.where((c) => c.method == 'send'), isEmpty);
    });

    testWidgets('no email app on the phone: honest line + share CV, page stays open', (tester) async {
      _phone(tester);
      answer = EmailApply.noEmailApp;
      final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
      messenger.setMockMethodCallHandler(SystemChannels.platform, (c) async => null); // clipboard
      addTearDown(() => messenger.setMockMethodCallHandler(SystemChannels.platform, null));
      await tester.pumpWidget(_app(_Host(_page(gmail: false))));
      await tester.tap(find.text('open:none'));
      await _untilCv(tester);
      await _settle(tester);
      expect(find.text(en.mk07ApplyOpenApp), findsOneWidget);
      expect(find.text(en.mk07ApplyNoteApp), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('jh-apply-open')));
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 100)));
      await _settle(tester);
      expect(find.byKey(const ValueKey('mk07-no-email-app')), findsOneWidget);
      expect(find.text(en.mk07ApplyNoEmailApp), findsOneWidget);
      expect(find.text(en.mk07ShareCv), findsOneWidget);
      expect(find.text(en.mk07ApplyTitle), findsOneWidget); // not popped
    });

    testWidgets('no CV yet: make-CV button, plain email-app label, attach-yourself line', (tester) async {
      _phone(tester);
      await tester.pumpWidget(_app(_page(cv: false)));
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 100)));
      await _settle(tester);
      expect(find.text(en.mk07CvNoneTitle), findsOneWidget);
      expect(find.byKey(const ValueKey('mk07-make-cv')), findsOneWidget);
      expect(find.text(en.jh27ApplyOpen), findsOneWidget);
      expect(find.text(en.jh27ApplyCvHint), findsOneWidget);
    });

    testWidgets('Bangla, 200% text, dark: no overflow; size in Bangla digits', (tester) async {
      _phone(tester, height: 4200);
      await tester.pumpWidget(_app(fakeApplyCvPage(bn: true), lang: 'bn', scale: 2.0, dark: true));
      await _untilCv(tester);
      await _settle(tester);
      expect(tester.takeException(), isNull);
      expect(find.text(bn.mk07CvAttachLine('১৮৪')), findsOneWidget);
      expect(find.text(bn.mk07ApplyOpenGmail), findsOneWidget);
    });
  });

  group('ReliefWeb card (20_job_reliefweb_card)', () {
    testWidgets('source, organisation · city, deadline line with the track hint first, link-only note', (tester) async {
      _phone(tester, height: 3200);
      await tester.pumpWidget(_app(const JobFindScreen(initialQuery: 'officer')));
      await _settle(tester, 20);
      expect(find.text('Protection Officer'), findsOneWidget);
      expect(find.text("UNHCR · Cox's Bazar"), findsOneWidget);
      expect(find.text('BRAC · Dhaka'), findsOneWidget);
      expect(find.text(en.crrJobsSourceLabel('ReliefWeb')), findsNWidgets(2));
      expect(find.text('ReliefWeb: ${en.crrSrcOk('2')}'), findsOneWidget);
      final first = tester.widget<Text>(find.byKey(const ValueKey('mk20-deadline-0'))).data!;
      final second = tester.widget<Text>(find.byKey(const ValueKey('mk20-deadline-1'))).data!;
      expect(first, startsWith(en.mk20DeadlineTrackHint('').split(':').first));
      expect(first, contains('—'));
      expect(second, isNot(contains('—')));
      await tester.ensureVisible(find.text(en.mk20LinkOnly));
      expect(find.text(en.mk20LinkOnly), findsOneWidget);
    });

    testWidgets('Bangla: deadline in Bangla digits and month', (tester) async {
      _phone(tester, height: 3600);
      await tester.pumpWidget(_app(const JobFindScreen(initialQuery: 'officer'), lang: 'bn', scale: 2.0));
      await _settle(tester, 20);
      expect(tester.takeException(), isNull);
      final first = tester.widget<Text>(find.byKey(const ValueKey('mk20-deadline-0'))).data!;
      expect(first, startsWith('শেষ তারিখ: '));
      expect(_ascii.hasMatch(first), isFalse);
    });

    testWidgets('the bell opens Job alerts', (tester) async {
      _phone(tester);
      await tester.pumpWidget(_app(const JobFindScreen()));
      await _settle(tester);
      await tester.tap(find.byKey(const ValueKey('mk07-open-alerts')));
      await _settle(tester);
      expect(find.byType(JobAlertsScreen), findsOneWidget);
    });
  });

  group('wiring', () {
    test('a job_alert push is known, on the alerts channel, opens Job alerts', () {
      final p = PushPayload.fromData({'kind': 'job_alert', 'route': 'career/alerts', 'search_id': '1'});
      expect(p.isKnownKind, isTrue);
      expect(PushChannels.byKind['job_alert'], PushChannels.alerts);
      expect(PushRouting.targetFor(p)?.chatNavRoute, 'job_alerts');
      expect(PushRouting.targetFor(PushPayload.fromData({'kind': 'job_alert'}))?.chatNavRoute, 'job_alerts');
      expect(ChatNav.routes.containsKey('job_alerts'), isTrue);
    });

    test('CV file names', () {
      expect(EmailApply.fileName('Rahim Uddin'), 'Rahim_Uddin_CV.pdf');
      expect(EmailApply.fileName('  '), 'CV.pdf');
      expect(EmailApply.fileName('রহিম উদ্দিন'), 'রহিম_উদ্দিন_CV.pdf');
      expect(EmailApply.fileName('A/B..C'), 'A_B_C_CV.pdf');
      expect(EmailApply.looksLikePdf(fakeCvPdfBytes()), isTrue);
      expect(EmailApply.looksLikePdf('<html>'.codeUnits), isFalse);
    });

    test('channel answers: unknown / error -> unavailable (the caller falls back to mailto)', () async {
      TestWidgetsFlutterBinding.ensureInitialized();
      final m = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
      m.setMockMethodCallHandler(EmailApply.channel, (c) async => 'chooser');
      expect(await EmailApply.send(to: 'a@b.cd', subject: 's', body: 'b', path: '/x'), EmailApply.chooser);
      m.setMockMethodCallHandler(EmailApply.channel, (c) async => 'something');
      expect(await EmailApply.send(to: 'a@b.cd', subject: 's', body: 'b', path: '/x'), EmailApply.unavailable);
      m.setMockMethodCallHandler(EmailApply.channel, (c) async => throw PlatformException(code: 'x'));
      expect(await EmailApply.send(to: 'a@b.cd', subject: 's', body: 'b', path: '/x'), EmailApply.unavailable);
      m.setMockMethodCallHandler(EmailApply.channel, null);
      expect(await EmailApply.send(to: 'a@b.cd', subject: 's', body: 'b', path: '/x'), EmailApply.unavailable);
    });
  });
}
