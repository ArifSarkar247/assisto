// e2e-27-34 (board row 27: Job Hunter — approved sources, apply by email) —
// emulator E2E proof. Run by e2e.yml with group=start+jobtravel
// (settings_e2eproof + the seed_jobs_travel seed: A's tracked jobs, sources,
// saved searches and deadline reminders cleared; career_plus allowed for A).
// The REAL app against the REAL server; only the company job BOARD's HTTP
// answer is the CI fake (backend/ci_e2e/fakes.py: Greenhouse board
// "acme-ci" = 3 openings marked "(CI)", Lever board "down-ci" = down) and
// the phone's own hand-off to the email app (url_launcher, so nothing is
// sent). Assisto itself never sends an application.
//
//   jh1  Bangla add + filters + tracker: a job typed with a Bangla-keyboard
//        salary (৩৫,০০০), category and area -> kept on the server, the
//        category filter shows it, the salary insight appears; tracker
//        saved -> applied -> interview, each note kept in the stage history
//   jh2  Legal sources: Careerjet honestly "not connected"; add a Greenhouse
//        board (Test -> 3 jobs -> Save); a source that is down is reported
//        per source while the others still answer; search + area filter;
//        save the search; Track a result -> deadline reminders (3 days
//        before + the day) on the server -> the job is on the tracker
//   jh3  Apply by email + offline + 200%: the employer address is read from
//        the job text, a bad address is refused, "Open my email app" hands
//        a mailto (to, subject, Bangla body) to the phone, "Yes, sent" ->
//        Applied with the address in the history; a job added offline is
//        kept + Try again saves it once; opened offline -> honest error +
//        Try again; Bangla 200% text without layout errors
//   jh4  careermkt: ReliefWeb (UN OCHA public jobs API; the owner's approved
//        appname; CI fake answers for appname "assisto-ci" only): "officer"
//        -> NGO / UN jobs with organisation + "ReliefWeb" source; area filter;
//        Track -> date picker opens ON the published closing date -> 2
//        reminders on the server, the last one on that day; mock20: each
//        card shows the closing date ("Deadline: …", the first with the
//        track hint) + the "link only" note
//   jh5  mock07 job alerts (owner mockup 07_job_alerts): Job Hunter -> bell
//        -> "+ New" alert (accountant, Dhaka) -> quiet time off; the REAL
//        alert job (career_alerts_tick, CI fake clock) runs a baseline (no
//        push), the CI board "grow-ci" gets 2 new openings, the 09:05 Dhaka
//        run pushes ONCE ("২টি নতুন accountant চাকরি, Dhaka"), a second run
//        in the same slot pushes nothing; the screen shows the search
//   jh6  mock07 apply with the CV (owner mockup 07_job_apply_cv): A has a CV
//        -> Apply by email shows "<Name>_CV.pdf · KB · will be attached" +
//        "Open in Gmail" -> the native hand-off (platform channel faked, so
//        nothing is sent) gets To / Subject / letter + a REAL PDF file on the
//        phone -> "Yes, sent" -> Applied; no email app on the phone -> honest
//        line + share, the page stays; no mailto is used
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/career/job_alerts_screen.dart';
import 'package:assisto/screens/career/job_find_screen.dart';
import 'package:assisto/screens/jobs_screen.dart';
import 'package:assisto/widgets/jobs_filters.dart' show jobsCatLabel;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = 'J${DateTime.now().millisecondsSinceEpoch % 100000}';
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

const _urlCh = 'dev.flutter.pigeon.url_launcher_android.UrlLauncherApi.launchUrl';
final _job1 = 'হিসাবরক্ষক $_tag';
final _job3 = 'অফিস সহকারী $_tag';
final _jobOffline = 'ক্যাশিয়ার $_tag';
const _hr = 'hr@acme-ci.test';

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is EditableText && w.controller.text.contains(s)));

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'bn';
  return c;
}

class _Links {
  final WidgetTester tester;
  _Links(this.tester);
  final links = <String>[];
  void install() => tester.binding.defaultBinaryMessenger.setMockMessageHandler(_urlCh,
          (ByteData? msg) async {
        final args = const StandardMessageCodec().decodeMessage(msg) as List;
        links.add('${args.first}');
        return const StandardMessageCodec().encodeMessage(<Object?>[true]);
      });
  void remove() => tester.binding.defaultBinaryMessenger.setMockMessageHandler(_urlCh, null);
}

/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'jh_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

Future<void> _online(RFlow f) async {
  if (!await f.net(_reachable)) await _net(f, 'unblock');
}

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

/// Open "জব হান্টার" the way a user does (drawer search, Bangla).
Future<void> _openJobs(RFlow f) async {
  try {
    await f.openFromDrawer(_bn.jobHunter);
  } catch (e) {
    f.note('drawer path failed ($e); pushed the screen');
    await f.backToHome();
    await f.pushScreen(const JobsScreen());
  }
  await f.waitFor(find.byType(JobsScreen), seconds: 20, what: 'Job Hunter');
}

Future<List<Map<String, dynamic>>> _rows(ApiClient api, String path) async =>
    [for (final r in await api.listItems(path)) r.cast<String, dynamic>()];

Future<Map<String, dynamic>> _job(RFlow f, ApiClient api, String title) async {
  final rows = await f.net(() => _rows(api, 'jobs'));
  return rows.firstWhere((x) => x['title'] == title,
      orElse: () => throw TestFailure('no job "$title" on the server: ${rows.map((x) => x['title']).toList()}'));
}

Future<void> _tab(RFlow f, String label) =>
    f.tap(find.widgetWithText(Tab, label).hitTestable(), settleSeconds: 2);

Finder _inDialog(Finder of) => find.descendant(of: find.byType(AlertDialog), matching: of);

/// FAB -> the add-job dialog -> fill -> Add.
Future<void> _addJob(RFlow f, {required String title, String salary = '', String location = '',
    String jd = '', bool category = false}) async {
  await f.tap(find.byType(FloatingActionButton).hitTestable(), settleSeconds: 2);
  await f.waitFor(find.byType(AlertDialog), what: 'add-job dialog');
  await f.enter(title, label: _bn.title);
  await f.enter('Acme CI', label: _bn.company);
  if (category) {
    await f.tap(_inDialog(find.byType(DropdownButtonFormField<String>)).first, settleSeconds: 1.5);
    await f.tap(find.text(jobsCatLabel(_bn, 'accounts')).last, settleSeconds: 1.5);
  }
  if (location.isNotEmpty) await f.enter(location, label: _bn.lbWJobsLocation);
  if (salary.isNotEmpty) await f.enter(salary, label: _bn.lbWJobsSalary);
  if (jd.isNotEmpty) await f.enter(jd, label: _bn.jobDescription);
  await f.shot('jobs-add-form');
  await f.tap(_inDialog(find.widgetWithText(FilledButton, _bn.add)), settleSeconds: 3);
}

/// Open a job's detail sheet from the visible list.
Future<void> _openJob(RFlow f, String title) async {
  final card = find.text(title).hitTestable();
  await f.scrollToBuilt(card, what: 'job card "$title"');
  await f.tap(card, settleSeconds: 2.5);
}

/// In the detail sheet: move to [stage] with [note] (the note dialog).
Future<void> _move(RFlow f, String stageLabel, String note) async {
  final chip = find.widgetWithText(ActionChip, stageLabel);
  await f.scrollToBuilt(chip, what: 'stage chip "$stageLabel"');
  await f.tap(chip.hitTestable(), settleSeconds: 1.5);
  await f.waitFor(find.byType(AlertDialog), what: 'note dialog');
  if (note.isNotEmpty) {
    await f.tester.enterText(_inDialog(find.byType(TextField)).first, note);
    await f.pumpFor(const Duration(milliseconds: 400));
  }
  await f.tap(_inDialog(find.widgetWithText(FilledButton, _bn.jobsConfirm)), settleSeconds: 3);
}

Future<void> _closeSheet(RFlow f) async {
  await f.tester.binding.handlePopRoute();
  await f.pumpFor(const Duration(seconds: 1));
}

void registerJobHunterProofFlows() {
  // ------------------------------------------------------------ jh1
  realityFlow('jh1_add_filter_tracker_bn', 'Job Hunter',
      'Bangla add (salary ৩৫,০০০, category, area) kept on the server; category filter + salary insight show it; tracker saved -> applied -> interview with notes in the history',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await f.step('open জব হান্টার (drawer) -> add a job, salary typed in Bangla digits', () async {
      await _openJobs(f);
      await f.shot('jobs-open');
      await _addJob(f,
          title: _job1,
          category: true,
          location: 'ঢাকা',
          salary: '৩৫,০০০',
          jd: 'Tally ও VAT রিটার্ন জানতে হবে। সিভি পাঠান $_hr');
      await f.waitFor(find.text(_job1), seconds: 15, what: 'the new job card');
    });
    await f.step('server keeps category, area and the salary (35000)', () async {
      final j = await _job(f, api, _job1);
      if (j['category'] != 'accounts' || j['location'] != 'ঢাকা' || (j['salary'] as num?) != 35000) {
        throw TestFailure('job row lost the form fields: $j');
      }
    });
    await f.step('salary insight + the category filter keep the job visible', () async {
      await f.waitFor(find.text(_bn.jobsSalaryInsight), seconds: 10, what: 'salary insight');
      await f.tap(find.byTooltip(_bn.jobsFiltersTitle), settleSeconds: 2);
      await f.tap(find.widgetWithText(ChoiceChip, jobsCatLabel(_bn, 'accounts')).hitTestable(), settleSeconds: 1);
      await f.tap(find.widgetWithText(FilledButton, _bn.jobsApplyFilters).hitTestable(), settleSeconds: 2);
      await f.waitFor(find.text(_job1).hitTestable(), seconds: 8, what: 'the job with the accounts filter on');
      await f.shot('jobs-filtered');
      await f.tap(find.byTooltip(_bn.jobsFiltersTitle), settleSeconds: 2);
      await f.tap(find.widgetWithText(OutlinedButton, _bn.jobsClearFilters).hitTestable(), settleSeconds: 2);
    });
    await f.step('tracker: saved -> applied -> interview, notes kept on the server', () async {
      await _tab(f, _bn.jobsTabTracker);
      await _openJob(f, _job1);
      await _move(f, _bn.jobsStageSaved, 'শেষ তারিখ ২০ ডিসেম্বর');
      await _move(f, _bn.jobsStageApplied, '');
      await _move(f, _bn.jobsStageInterview, 'সোমবার ১১টায় ইন্টারভিউ');
      await f.waitFor(_sees('সোমবার ১১টায় ইন্টারভিউ'), seconds: 10, what: 'the note in the history');
      await f.shot('jobs-history');
      final j = await _job(f, api, _job1);
      final h = [for (final x in (j['history'] as List? ?? const [])) (x as Map)['stage']];
      if (j['status'] != 'interview' || j['applied_at'] == null ||
          h.join(',') != 'saved,applied,interview' ||
          !'${j['history']}'.contains('সোমবার ১১টায় ইন্টারভিউ')) {
        throw TestFailure('tracker on the server: status=${j['status']} history=${j['history']}');
      }
      await _closeSheet(f);
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ jh2
  realityFlow('jh2_sources_search_track_deadline', 'Job Hunter',
      'Legal sources: Careerjet "not connected"; Greenhouse board Test -> 3 -> Save; a down source reported per source; search + area; saved search; Track -> 2 deadline reminders -> tracker',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    // a company source the user saved earlier that is DOWN today (Lever
    // board "down-ci" answers 503 in CI) — the report must name it
    await f.net(() => api.createItem('career/sources', {'kind': 'lever', 'value': 'down-ci', 'label': 'Beta CI'}));
    await f.step('Job Hunter -> "find real jobs from legal sources" (career_plus)', () async {
      await _openJobs(f);
      final entry = find.text(_bn.crrJobsFindEntry).hitTestable();
      await f.waitFor(entry, seconds: 15, what: 'the legal-sources card (career_plus)');
      await f.tap(entry, settleSeconds: 3);
      await f.waitFor(find.byType(JobFindScreen), what: 'find jobs screen');
      await f.waitFor(find.text(_bn.crrCareerjetOff), seconds: 15, what: 'honest "Careerjet not connected" note');
      await f.shot('jobs-find');
    });
    await f.step('add the Greenhouse board "acme-ci": Test -> 3 jobs -> Save', () async {
      final add = find.text(_bn.crrCompanyAdd).hitTestable();
      await f.scrollToBuilt(add, what: 'add company');
      await f.tap(add, settleSeconds: 2);
      await f.enter('acme-ci', label: _bn.crrCompanyValueGh);
      await f.enter('Acme CI', label: _bn.crrCompanyLabel);
      await f.tap(find.text(_bn.crrCompanyTest).hitTestable(), settleSeconds: 3);
      await f.waitFor(find.text(_bn.crrCompanyTestOk('৩')), seconds: 20, what: '"works — 3 jobs found"');
      await f.shot('jobs-source-test');
      await f.tap(find.widgetWithText(FilledButton, _bn.save).hitTestable(), settleSeconds: 3);
      await f.eventually('the source is saved on the server', () async =>
          (await _rows(api, 'career/sources')).any((x) => x['kind'] == 'greenhouse' && x['value'] == 'acme-ci'));
    });
    await f.step('search "accountant" in Dhaka: 1 result with its source; Beta CI honestly "could not read"', () async {
      await f.scrollToBuilt(find.text(_bn.crrJobsQuery), what: 'query field');
      await f.enter('accountant', label: _bn.crrJobsQuery);
      await f.enter('Dhaka', label: _bn.crrJobsLocation);
      await f.tap(find.text(_bn.crrJobsSearch).hitTestable().first, settleSeconds: 4);
      await f.waitFor(find.text('Junior Accountant (CI)'), seconds: 30, what: 'the Dhaka result');
      if (find.text('Senior Accountant (CI)').evaluate().isNotEmpty) {
        throw TestFailure('the area filter (Dhaka) let a Chattogram job through');
      }
      if (find.text('Delivery Driver (CI)').evaluate().isNotEmpty) {
        throw TestFailure('"accountant" matched the driver job');
      }
      f.expectVisible(find.text(_bn.crrJobsSourceLabel('Acme CI')), 'the result names its source');
      f.expectVisible(_sees('Careerjet: ${_bn.crrSrcNotConnected}'), 'Careerjet: not connected');
      f.expectVisible(_sees('Beta CI: ${_bn.crrSrcFailed}'), 'the down source: could not read');
      await f.shot('jobs-results');
    });
    await f.step('save the search -> chip + server row', () async {
      await f.tap(find.text(_bn.crrJobsSaveSearch).hitTestable(), settleSeconds: 3);
      await f.eventually('the saved search is on the server', () async =>
          (await _rows(api, 'career/searches')).any((x) => x['q'] == 'accountant' && x['loc'] == 'Dhaka'));
    });
    await f.step('Track the result -> deadline in 7 days -> 2 reminders on the server', () async {
      final track = find.text(_bn.crrJobsTrack).hitTestable();
      await f.scrollToBuilt(track, what: 'Track');
      await f.tap(track, settleSeconds: 3);
      await f.waitFor(find.text(_bn.crrJobsDeadlinePick).hitTestable(), seconds: 15, what: 'deadline sheet');
      await f.tap(find.text(_bn.crrJobsDeadlinePick).hitTestable(), settleSeconds: 2);
      final dlg = await f.waitFor(find.byType(DatePickerDialog), what: 'date picker');
      final ml = MaterialLocalizations.of(f.tester.element(dlg));
      await f.tap(find.text(ml.okButtonLabel).hitTestable(), settleSeconds: 3);
      final j = await _job(f, api, 'Junior Accountant (CI)');
      if (j['source'] != 'Acme CI' || !'${j['jd']}'.contains('boards.greenhouse.io/acme-ci/jobs/101')) {
        throw TestFailure('tracked job: $j');
      }
      await f.eventually('two deadline reminders (3 days before + the day)', () async {
        final r = (await _rows(api, 'reminders'))
            .where((x) => '${x['title']}'.contains('Junior Accountant (CI)'))
            .toList();
        return r.length == 2;
      });
      await f.shot('jobs-tracked');
    });
    await f.step('back on Job Hunter: the job is on the tracker', () async {
      await f.back();
      await _tab(f, _bn.jobsTabTracker);
      await f.scrollToBuilt(find.text('Junior Accountant (CI)'), what: 'tracked job on the tracker');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ jh3
  realityFlow('jh3_apply_email_offline_bn200', 'Job Hunter',
      'Apply by email: address from the job text, bad address refused, mailto (to/subject/Bangla body) to the email app, "Yes, sent" -> Applied + history; add offline kept + Try again once; opened offline -> Try again; Bangla 200%',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await f.net(() => api.createItem('jobs', {
          'title': _job3,
          'company': 'Acme CI',
          'jd': 'অফিস সহকারী লাগবে। আগ্রহীরা সিভি পাঠান: $_hr (শেষ তারিখ ৩০ ডিসেম্বর)',
        }));
    final links = _Links(f.tester)..install();
    try {
      await f.step('tracker -> the job -> "Apply by email": the employer address is read from the job text',
          () async {
        await _openJobs(f);
        await _tab(f, _bn.jobsTabTracker);
        await _openJob(f, _job3);
        final b = find.byKey(const ValueKey('jh-apply-email'));
        await f.scrollToBuilt(b, what: 'Apply by email');
        await f.tap(b, settleSeconds: 2);
        final to = await f.waitFor(find.byKey(const ValueKey('jh-apply-to')), what: 'apply sheet');
        final c = f.tester.widget<TextField>(to).controller!;
        if (c.text != _hr) throw TestFailure('To was "${c.text}", the job text says $_hr');
        f.expectVisible(_sees(_bn.jh27ApplySubjectText(_job3)), 'the subject names the job');
        f.expectVisible(_sees('Acme CI-এ $_job3 পদের জন্য'), 'the Bangla letter names the job and company');
        await f.shot('jobs-apply-sheet');
      });
      await f.step('a bad address is refused (nothing opens)', () async {
        await f.tester.enterText(find.byKey(const ValueKey('jh-apply-to')), 'hr@');
        await f.pumpFor(const Duration(milliseconds: 400));
        await f.tap(find.byKey(const ValueKey('jh-apply-open')), settleSeconds: 1.5);
        await f.waitFor(find.text(_bn.jh27ApplyBadEmail), what: 'bad address message');
        if (links.links.isNotEmpty) throw TestFailure('opened ${links.links} for a bad address');
        await f.tester.enterText(find.byKey(const ValueKey('jh-apply-to')), _hr);
        await f.pumpFor(const Duration(milliseconds: 400));
      });
      await f.step('"Open my email app" -> mailto to the employer with the subject + Bangla letter', () async {
        await f.tap(find.byKey(const ValueKey('jh-apply-open')), settleSeconds: 2);
        if (links.links.length != 1) throw TestFailure('links: ${links.links}');
        final u = Uri.parse(links.links.single);
        final q = Uri.splitQueryString(u.query);
        if (u.scheme != 'mailto' || u.path != _hr || q['subject'] != _bn.jh27ApplySubjectText(_job3) ||
            !(q['body'] ?? '').contains('$_job3 পদের জন্য আমি আবেদন করতে চাই') ||
            links.links.single.contains('+')) {
          throw TestFailure('mailto: ${links.links.single}');
        }
        await f.waitFor(find.text(_bn.jh27ApplySentAsk), what: '"Did you send it?"');
        await f.shot('jobs-apply-sent-ask');
        await f.tap(find.byKey(const ValueKey('jh-apply-sent-yes')), settleSeconds: 3);
      });
      await f.step('"Yes, sent" -> Applied on the server, the address in the history', () async {
        await f.eventually('the job is Applied with the email kept', () async {
          final j = (await _rows(api, 'jobs')).firstWhere((x) => x['title'] == _job3);
          return j['status'] == 'applied' && j['apply_email'] == _hr && j['applied_at'] != null &&
              '${j['history']}'.contains(_hr);
        });
        await f.waitFor(_sees(_bn.jh27ApplyNote(_hr)), seconds: 10, what: 'the history line on screen');
        await f.shot('jobs-applied');
        await _closeSheet(f);
      });
      await f.step('the network drops -> add a job -> honest failure + Try again -> saved once', () async {
        await _tab(f, _bn.jobsTabDiscover);
        await _net(f, 'block');
        await _addJob(f, title: _jobOffline, salary: '২২০০০');
        await f.waitFor(find.byKey(const ValueKey('jh-add-failed')), seconds: 40, what: 'add failed + Try again');
        await f.shot('jobs-add-offline');
        await _net(f, 'unblock');
        await f.tap(find.widgetWithText(SnackBarAction, _bn.retry), settleSeconds: 4);
        await f.eventually('the offline job is on the server exactly once', () async =>
            (await _rows(api, 'jobs')).where((x) => x['title'] == _jobOffline).length == 1);
        final j = await _job(f, api, _jobOffline);
        if ((j['salary'] as num?) != 22000) throw TestFailure('offline job salary: $j');
        await f.waitFor(find.text(_jobOffline), seconds: 15, what: 'the job card after Try again');
      });
      await f.step('opened with NO network -> honest error + Try again', () async {
        await f.backToHome();
        await _net(f, 'block');
        await _openJobs(f);
        await f.waitFor(find.text(_bn.loadFailed), seconds: 40, what: 'load failed');
        await f.shot('jobs-offline');
        await _net(f, 'unblock');
        await f.tap(find.text(_bn.retry).hitTestable(), settleSeconds: 4);
        await f.waitFor(find.text(_jobOffline), seconds: 20, what: 'the list after Try again');
      });
      await f.step('Bangla at 200% text: tabs, add dialog, detail sheet, apply sheet', () async {
        await f.backToHome();
        f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
        await f.pumpFor(const Duration(seconds: 1));
        await _openJobs(f);
        await f.shot('jobs-200-discover');
        await f.tap(find.byType(FloatingActionButton).hitTestable(), settleSeconds: 2);
        await f.shot('jobs-200-add');
        await f.tap(_inDialog(find.widgetWithText(TextButton, _bn.cancel)), settleSeconds: 1.5);
        await _tab(f, _bn.jobsTabTracker);
        await f.shot('jobs-200-tracker');
        await _openJob(f, _job3);
        await f.shot('jobs-200-detail');
        final b = find.byKey(const ValueKey('jh-apply-email'));
        await f.scrollToBuilt(b, what: 'Apply by email at 200%');
        await f.tap(b, settleSeconds: 2);
        await f.waitFor(find.byKey(const ValueKey('jh-apply-to')), what: 'apply sheet at 200%');
        await f.shot('jobs-200-apply');
        final e = f.tester.takeException();
        if (e != null) throw TestFailure('layout error at 200% Bangla: ${'$e'.split('\n').first}');
        await _closeSheet(f);
      });
    } finally {
      links.remove();
      f.tester.platformDispatcher.clearTextScaleFactorTestValue();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 8));
  // ------------------------------------------------------------ jh4
  realityFlow('jh4_reliefweb_ngo_jobs_deadline', 'Job Hunter',
      'ReliefWeb (UN OCHA public API, owner appname): "officer" -> NGO/UN jobs with organisation + source; area filter; Track -> the date picker opens ON the published closing date -> 2 reminders on the server',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    // the server's own answer (the same endpoint the screen calls)
    final srv = await f.net(() => api.getJson('/career/jobs/search?q=officer'));
    final rw = (srv['jobs'] as List).cast<Map>().where((j) => j['source'] == 'ReliefWeb').toList();
    if (rw.length != 2) throw TestFailure('ReliefWeb jobs from the server: $srv');
    final closing = '${rw.firstWhere((j) => j['title'] == 'Protection Officer (CI)')['deadline']}';
    if (DateTime.tryParse(closing) == null) throw TestFailure('no closing date: $rw');
    await f.step('Job Hunter -> find jobs -> "officer": both NGO / UN jobs, each with organisation + "ReliefWeb"', () async {
      await _openJobs(f);
      final entry = find.text(_bn.crrJobsFindEntry).hitTestable();
      await f.waitFor(entry, seconds: 15, what: 'the legal-sources card');
      await f.tap(entry, settleSeconds: 3);
      await f.waitFor(find.byType(JobFindScreen), what: 'find jobs screen');
      await f.scrollToBuilt(find.text(_bn.crrJobsQuery), what: 'query field');
      await f.enter('officer', label: _bn.crrJobsQuery);
      await f.enter('', label: _bn.crrJobsLocation);
      await f.tap(find.text(_bn.crrJobsSearch).hitTestable().first, settleSeconds: 4);
      await f.waitFor(find.text('Protection Officer (CI)'), seconds: 30, what: 'the ReliefWeb result');
      f.expectVisible(_sees('ReliefWeb: ${_bn.crrSrcOk('২')}'), 'ReliefWeb: ২টি চাকরি');
      f.expectVisible(_sees('UNHCR (CI)'), 'the hiring organisation');
      f.expectVisible(find.text(_bn.crrJobsSourceLabel('ReliefWeb')).first, 'the result names its source');
      // mock20: the published closing date on the card (Bangla digits), the
      // first card says Track sets the reminder for that date
      final dl0 = f.tester.widget<Text>(find.byKey(const ValueKey('mk20-deadline-0'))).data ?? '';
      if (!dl0.startsWith('শেষ তারিখ: ') || !dl0.contains('—') || RegExp(r'[0-9]').hasMatch(dl0)) {
        throw TestFailure('deadline line on the first ReliefWeb card: "$dl0"');
      }
      await f.scrollToBuilt(find.text('Field Officer (CI)'), what: 'the second ReliefWeb job');
      f.expectVisible(find.byKey(const ValueKey('mk20-deadline-1')), 'the deadline line on the second card');
      await f.scrollToBuilt(find.text(_bn.mk20LinkOnly), what: 'the ReliefWeb link-only note');
      await f.shot('jobs-reliefweb');
    });
    await f.step('area "Cox" -> only the Cox\'s Bazar job', () async {
      await f.scrollToBuilt(find.text(_bn.crrJobsQuery), what: 'query field');
      await f.enter('Cox', label: _bn.crrJobsLocation);
      await f.tap(find.text(_bn.crrJobsSearch).hitTestable().first, settleSeconds: 4);
      await f.waitFor(_sees('ReliefWeb: ${_bn.crrSrcOk('১')}'), seconds: 30, what: 'ReliefWeb: ১টি চাকরি');
      await f.waitFor(find.text('Protection Officer (CI)'), seconds: 10, what: 'the Cox\'s Bazar job');
      if (find.text('Field Officer (CI)').evaluate().isNotEmpty) {
        throw TestFailure('the area filter (Cox) let the Dhaka job through');
      }
    });
    await f.step('Track -> the date picker opens on the closing date $closing -> 2 reminders, the last on that day', () async {
      final track = find.text(_bn.crrJobsTrack).hitTestable();
      await f.scrollToBuilt(track, what: 'Track');
      await f.tap(track.first, settleSeconds: 3);
      await f.waitFor(find.text(_bn.crrJobsDeadlinePick).hitTestable(), seconds: 15, what: 'deadline sheet');
      await f.tap(find.text(_bn.crrJobsDeadlinePick).hitTestable(), settleSeconds: 2);
      final dlg = await f.waitFor(find.byType(DatePickerDialog), what: 'date picker');
      final ml = MaterialLocalizations.of(f.tester.element(dlg));
      await f.shot('jobs-reliefweb-deadline');
      await f.tap(find.text(ml.okButtonLabel).hitTestable(), settleSeconds: 3);
      final j = await _job(f, api, 'Protection Officer (CI)');
      if (j['source'] != 'ReliefWeb' || j['company'] != 'UNHCR (CI)' ||
          !'${j['jd']}'.startsWith('https://reliefweb.int/job/9001')) {
        throw TestFailure('tracked job: $j');
      }
      await f.eventually('two reminders; the "last day" one on $closing', () async {
        final r = (await _rows(api, 'reminders'))
            .where((x) => '${x['title']}'.contains('Protection Officer (CI)'))
            .toList();
        final days = r.map((x) => DateTime.parse('${x['due_at']}').toUtc().add(const Duration(hours: 6)))
            .map((d) => '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}')
            .toSet();
        return r.length == 2 && days.contains(closing.substring(0, 10));
      });
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ jh5
  realityFlow('jh5_job_alerts_new_jobs_pushed_once', 'Job Hunter',
      'mock07 job alerts: bell -> + New alert (accountant, Dhaka) -> quiet off; real alert job: baseline = no push; 2 new jobs on the board -> the 09:05 run pushes ONCE in Bangla; same slot again = nothing',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    // a clean start for this flow (a retry must not hit the 5-alert limit)
    for (final s in await f.net(() => _rows(api, 'career/searches'))) {
      if (s['alert'] == true) await f.net(() => api.deleteItem('career/searches', (s['id'] as num).toInt()));
    }
    await f.net(() => api.postJson('/ci-e2e/jobboard', {'board': 'grow-ci', 'n': 1}));
    if (!(await f.net(() => _rows(api, 'career/sources'))).any((x) => x['value'] == 'grow-ci')) {
      await f.net(() => api.createItem('career/sources', {'kind': 'greenhouse', 'value': 'grow-ci', 'label': 'Grow CI'}));
    }
    Future<int> alertSearchId() async {
      final r = await f.net(() => api.getJson('/career/alerts'));
      final s = (r['searches'] as List).cast<Map>().where((x) => x['alert'] == true && x['q'] == 'accountant' &&
          x['loc'] == 'Dhaka');
      return s.isEmpty ? 0 : (s.last['id'] as num).toInt();
    }

    Future<List<Map>> jobPushes(double since) async {
      final o = await f.net(() => api.getJson('/ci-e2e/outbox?kind=push&user=me&since=$since'));
      return (o['rows'] as List).cast<Map>().where((r) => r['push_kind'] == 'job_alert').toList();
    }

    await f.step('Job Hunter -> find jobs -> bell -> Job alerts', () async {
      await _openJobs(f);
      final entry = find.text(_bn.crrJobsFindEntry).hitTestable();
      await f.waitFor(entry, seconds: 15, what: 'the legal-sources card');
      await f.tap(entry, settleSeconds: 3);
      await f.waitFor(find.byType(JobFindScreen), what: 'find jobs screen');
      await f.tap(find.byKey(const ValueKey('mk07-open-alerts')), settleSeconds: 3);
      await f.waitFor(find.byType(JobAlertsScreen), what: 'Job alerts');
      await f.waitFor(find.text(_bn.mk07MySearches), seconds: 15, what: '"My searches"');
    });
    await f.step('+ New: accountant in Dhaka, every day -> an alert ON on the server', () async {
      await f.tap(find.text(_bn.mk07New).hitTestable(), settleSeconds: 2);
      await f.enter('accountant', field: find.byKey(const ValueKey('mk07-new-q')));
      await f.enter('Dhaka', field: find.byKey(const ValueKey('mk07-new-loc')));
      await f.shot('jobs-alert-new');
      await f.tap(find.byKey(const ValueKey('mk07-new-save')), settleSeconds: 3);
      await f.eventually('the alert is ON on the server', () async => (await alertSearchId()) > 0);
      await f.waitFor(find.text('accountant · Dhaka'), seconds: 10, what: 'the new search row');
    });
    final sid = await alertSearchId();
    await f.step('quiet time OFF (so a night-time CI run still checks) -> saved', () async {
      final q = find.byKey(const ValueKey('mk07-quiet'));
      await f.scrollToBuilt(q, what: 'quiet-time switch');
      if (f.tester.widget<Switch>(q).value) await f.tap(q, settleSeconds: 2);
      await f.eventually('quiet time off on the server', () async =>
          ((await api.getJson('/career/alerts'))['prefs'] as Map)['quiet'] == false);
    });
    // the next 09:05 Dhaka (UTC+6) from now, in minutes (the CI tick moves
    // the server clock by at most 24 h)
    int toNine() {
      final d = DateTime.now().toUtc().add(const Duration(hours: 6));
      var target = DateTime.utc(d.year, d.month, d.day, 9, 5);
      if (!target.isAfter(d)) target = target.add(const Duration(days: 1));
      return target.difference(d).inMinutes + 1;
    }

    if (toNine() <= 12) {
      f.note('within 12 min of 09:05 Dhaka: waiting it out');
      await f.pumpFor(Duration(minutes: toNine() + 1));
    }
    final nine = toNine();
    final base = nine > 240 ? nine - 240 : 0;
    final since = ((await f.net(() => api.getJson('/ci-e2e/outbox?kind=none')))['now'] as num).toDouble();
    await f.step('the real alert job, first run = BASELINE: remembered, nothing pushed', () async {
      final r = await f.net(() => api.postJson('/ci-e2e/tick', {'job': 'career_alerts_tick', 'advance_min': base}));
      f.note('baseline ${r['fake_now']} ${r['output']}');
      final s = ((await f.net(() => api.getJson('/career/alerts')))['searches'] as List).cast<Map>()
          .firstWhere((x) => x['id'] == sid);
      if ('${s['last_checked']}'.isEmpty || s['last_new'] != 0) throw TestFailure('after the baseline: $s');
      final p = await jobPushes(since);
      if (p.isNotEmpty) throw TestFailure('the baseline pushed: $p');
    });
    await f.step('2 new openings on the board -> the 09:05 run pushes ONCE, in Bangla', () async {
      await f.net(() => api.postJson('/ci-e2e/jobboard', {'board': 'grow-ci', 'n': 3}));
      final r = await f.net(() => api.postJson('/ci-e2e/tick', {'job': 'career_alerts_tick', 'advance_min': nine}));
      f.note('09:05 run ${r['fake_now']} ${r['output']}');
      final p = await jobPushes(since);
      if (p.length != 1 || p.single['title_bn'] != '২টি নতুন accountant চাকরি, Dhaka' ||
          '${(p.single['data'] as Map)['route']}' != 'career/alerts' ||
          '${(p.single['data'] as Map)['search_id']}' != '$sid') {
        throw TestFailure('job_alert pushes: $p');
      }
      if (!'${p.single['body']}'.contains('Grow Accountant (CI)')) throw TestFailure('push body: $p');
    });
    await f.step('the same slot again: nothing new is pushed (each job once)', () async {
      await f.net(() => api.postJson('/ci-e2e/tick', {'job': 'career_alerts_tick', 'advance_min': nine}));
      final p = await jobPushes(since);
      if (p.length != 1) throw TestFailure('pushed again: $p');
      final s = ((await f.net(() => api.getJson('/career/alerts')))['searches'] as List).cast<Map>()
          .firstWhere((x) => x['id'] == sid);
      if (s['last_new'] != 2) throw TestFailure('the search: $s');
    });
    await f.step('the screen shows the search with its alert on (pull to refresh)', () async {
      await f.back();
      await f.tap(find.byKey(const ValueKey('mk07-open-alerts')), settleSeconds: 3);
      await f.waitFor(find.text('accountant · Dhaka'), seconds: 15, what: 'the search row');
      if (!f.tester.widget<Switch>(find.byKey(ValueKey('mk07-switch-$sid'))).value) {
        throw TestFailure('the alert switch is off on screen');
      }
      await f.shot('jobs-alerts');
    });
    await f.step('quiet time back ON', () async {
      final q = find.byKey(const ValueKey('mk07-quiet'));
      await f.scrollToBuilt(q, what: 'quiet-time switch');
      if (!f.tester.widget<Switch>(q).value) await f.tap(q, settleSeconds: 2);
      await f.eventually('quiet time on again', () async =>
          ((await api.getJson('/career/alerts'))['prefs'] as Map)['quiet'] == true);
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 20));

  // ------------------------------------------------------------ jh6
  realityFlow('jh6_apply_email_with_cv_attached', 'Job Hunter',
      'mock07 apply with the CV: "<Name>_CV.pdf · KB · will be attached" + Open in Gmail -> native hand-off gets To/Subject/letter + a real PDF on the phone -> Yes, sent -> Applied; no email app -> honest line + share; no mailto',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final jobCv = 'অ্যাকাউন্ট্যান্ট সিভি $_tag';
    final jobNoApp = 'ক্যাশিয়ার সিভি $_tag';
    for (final t in [jobCv, jobNoApp]) {
      await f.net(() => api.createItem('jobs', {
            'title': t,
            'company': 'Acme CI',
            'jd': 'হিসাব বিভাগে লোক লাগবে। সিভি পাঠান: $_hr',
          }));
    }
    final cv = await f.net(() => api.createItem('cv', {
          'name': 'Rahim Uddin CI',
          'headline': 'Junior Accountant',
          'email': 'rahim@reality.test',
          'phone': '01700000001',
          'location': 'Dhaka',
          'summary': 'Commerce graduate with two years of accounts work (made-up CI data).',
        }));
    const ch = MethodChannel('com.assisto/email_apply');
    final sends = <Map<String, dynamic>>[];
    var answer = 'gmail';
    f.tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(ch, (c) async {
      if (c.method == 'info') return {'gmail': true, 'email_apps': 1};
      sends.add((c.arguments as Map).cast<String, dynamic>());
      return answer;
    });
    final links = _Links(f.tester)..install();
    try {
      await f.step('tracker -> the job -> Apply by email: the CV PDF card + "Open in Gmail"', () async {
        await _openJobs(f);
        await _tab(f, _bn.jobsTabTracker);
        await _openJob(f, jobCv);
        final b = find.byKey(const ValueKey('jh-apply-email'));
        await f.scrollToBuilt(b, what: 'Apply by email');
        await f.tap(b, settleSeconds: 2);
        await f.waitFor(find.byKey(const ValueKey('mk07-cv-ready')), seconds: 30, what: 'the CV PDF card (ready)');
        f.expectVisible(find.text('Rahim_Uddin_CI_CV.pdf'), 'the CV file name');
        f.expectVisible(_sees(_bn.mk07CvAttachLine('').split('·').first.trim()), '"your CV · KB · will be attached"');
        f.expectVisible(find.text(_bn.mk07ApplyOpenGmail), '"Open in Gmail"');
        f.expectVisible(find.text(_bn.mk07ApplyNoteGmail), 'Assisto sends nothing itself');
        final to = f.tester.widget<TextField>(find.byKey(const ValueKey('jh-apply-to'))).controller!;
        if (to.text != _hr) throw TestFailure('To was "${to.text}"');
        await f.shot('jobs-apply-cv');
      });
      await f.step('"Open in Gmail" -> To / Subject / letter + a real PDF file handed over', () async {
        await f.tap(find.byKey(const ValueKey('jh-apply-open')), settleSeconds: 3);
        if (sends.length != 1) throw TestFailure('native hand-offs: $sends');
        final a = sends.single;
        if (a['to'] != _hr || a['subject'] != _bn.jh27ApplySubjectText(jobCv) ||
            !'${a['body']}'.contains('$jobCv পদের জন্য') ||
            !'${a['path']}'.endsWith('/share_plus/Rahim_Uddin_CI_CV.pdf')) {
          throw TestFailure('hand-off: $a');
        }
        final head = await f.net(() async => (await File('${a['path']}').readAsBytes()).take(4).toList());
        if (head.join(',') != '37,80,68,70') throw TestFailure('the attachment is not a PDF: $head');
        if (links.links.isNotEmpty) throw TestFailure('a mailto was opened as well: ${links.links}');
        await f.waitFor(find.text(_bn.jh27ApplySentAsk), what: '"Did you send it?"');
        await f.tap(find.byKey(const ValueKey('jh-apply-sent-yes')), settleSeconds: 3);
      });
      await f.step('"Yes, sent" -> Applied on the server with the address', () async {
        await f.eventually('the job is Applied', () async {
          final j = (await _rows(api, 'jobs')).firstWhere((x) => x['title'] == jobCv);
          return j['status'] == 'applied' && j['apply_email'] == _hr;
        });
        await _closeSheet(f);
      });
      await f.step('no email app on the phone -> honest line + "Share CV PDF", the page stays', () async {
        answer = 'no_email_app';
        await _openJob(f, jobNoApp);
        final b = find.byKey(const ValueKey('jh-apply-email'));
        await f.scrollToBuilt(b, what: 'Apply by email');
        await f.tap(b, settleSeconds: 2);
        await f.waitFor(find.byKey(const ValueKey('mk07-cv-ready')), seconds: 30, what: 'the CV PDF card');
        await f.tap(find.byKey(const ValueKey('jh-apply-open')), settleSeconds: 3);
        final w = await f.scrollToBuilt(find.byKey(const ValueKey('mk07-no-email-app')), what: 'the no-email-app line');
        f.expectVisible(find.descendant(of: w, matching: find.text(_bn.mk07ApplyNoEmailApp)), 'the honest line');
        f.expectVisible(find.text(_bn.mk07ShareCv), 'Share CV PDF');
        f.expectVisible(find.text(_bn.mk07ApplyTitle), 'the page is still open');
        if (links.links.isNotEmpty) throw TestFailure('a mailto was opened: ${links.links}');
        await f.shot('jobs-apply-no-email-app');
        final j = (await f.net(() => _rows(api, 'jobs'))).firstWhere((x) => x['title'] == jobNoApp);
        if (j['status'] == 'applied') throw TestFailure('marked applied without an email app: $j');
        await _closeSheet(f);
        await _closeSheet(f);
      });
    } finally {
      links.remove();
      f.tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(ch, null);
      try {
        await f.net(() => api.deleteItem('cv', (cv['id'] as num).toInt()));
      } catch (_) {}
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 8));
}
