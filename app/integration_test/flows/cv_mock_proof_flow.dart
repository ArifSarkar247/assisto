// e2e-28-29 (board rows 28: CV builder, 29: mock interview) — emulator E2E
// proof. Run by e2e.yml with group=start+cvmock (settings_e2eproof + the
// seed_cv_mock seed: A's CV + interview history cleared; career_plus allowed
// for A; A has CI test credits). The REAL app against the REAL server; only
// the AI model's words are the CI fake (backend/ci_e2e/fakes.py fake_career:
// polish keeps the user's facts; a summary with "TRAP-CI" makes the fake ADD
// an MBA so the server's never-invent guard must refuse it; an answer with
// "CUT-CI" is cut mid-word) and the phone's own hand-offs (share sheet, the
// browser for the print page) behind their platform channels.
//
//   cv1  Bangla CV: header, education (year ২০২২), experience (dates
//        "জানুয়ারি ২০২২ – ডিসেম্বর ২০২৪", bullets with ৩০০), skills -> Save
//        -> ONE row on the server with every Bangla digit kept; edit the
//        experience + delete a skill -> saved; reopen -> all there;
//        preview -> share hands the text to the phone
//   cv2  AI polish + export: the fake ADDS an MBA -> refused with a Bangla
//        message naming it, nothing changed, no credit used; clean polish ->
//        result sheet -> Use -> summary + bullets on the server, title / org /
//        dates / degree untouched, exactly 1 credit; ATS score in Bangla
//        digits; English PDF -> a real PDF to the share sheet; Bangla print
//        page -> the browser gets a signed link whose page has the Bangla CV
//   cv3  Offline: an edit saved with NO network -> honest "not saved" +
//        Try again, the text stays, Save stays -> online -> Try again saves
//        once (still one CV row); opened offline -> honest error + Try again;
//        Bangla 200% text: form, sheets, export screen without layout errors
//   mi1  Mock interview by role (ব্যাংক অফিসার): Bangla question -> typed
//        Bangla answer -> rubric score in Bangla digits -> AI feedback in
//        Bangla (1 credit) -> every question answered -> finish + average ->
//        back home: the practice is in the history (server rows)
//   mi2  A cut AI reply: only whole lines shown, "no credits were used",
//        balance unchanged; Try again with a full answer -> charged once;
//        history row updated with the AI feedback
//   mi3  Offline: answer sent with NO network -> honest error + Try again,
//        the answer kept -> online -> score; home opened offline -> error +
//        Try again; Bangla 200% text without layout errors
import 'dart:convert';
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/career/cv_export_screen.dart';
import 'package:assisto/screens/career/interview_role_screen.dart';
import 'package:assisto/screens/cv_builder_screen.dart';
import 'package:assisto/screens/mock_interview_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = 'C${DateTime.now().millisecondsSinceEpoch % 100000}';
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

const _urlCh = 'dev.flutter.pigeon.url_launcher_android.UrlLauncherApi.launchUrl';
const _shareCh = MethodChannel('dev.fluttercommunity.plus/share');

final _name = 'রহিমা খাতুন $_tag';
const _headline = 'জুনিয়র হিসাবরক্ষক';
const _phone = '০১৭১১২২৩৩৪৪';
const _degree = 'বিবিএ (হিসাববিজ্ঞান)';
const _year = '২০২২';
const _title = 'হিসাব সহকারী';
const _title2 = 'সিনিয়র হিসাব সহকারী';
const _org = 'এবিসি ট্রেডার্স';
const _dates = 'জানুয়ারি ২০২২ – ডিসেম্বর ২০২৪';
const _b1 = 'মাসে ৩০০টি ভাউচার মিলিয়েছি';
const _b2 = 'ভ্যাট রিটার্ন তৈরি করেছি';

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is EditableText && w.controller.text.contains(s)));

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'bn';
  return c;
}

/// The phone's own hand-offs, faked behind their platform channels.
class _Phone {
  final WidgetTester tester;
  _Phone(this.tester);
  final links = <String>[];
  final shared = <Map>[];

  void install() {
    final m = tester.binding.defaultBinaryMessenger;
    m.setMockMessageHandler(_urlCh, (ByteData? msg) async {
      final args = const StandardMessageCodec().decodeMessage(msg) as List;
      links.add('${args.first}');
      return const StandardMessageCodec().encodeMessage(<Object?>[true]);
    });
    m.setMockMethodCallHandler(_shareCh, (call) async {
      final a = call.arguments is Map ? call.arguments as Map : const {};
      shared.add({'method': call.method, ...a});
      return 'dev.fluttercommunity.plus/share/success';
    });
  }

  void remove() {
    final m = tester.binding.defaultBinaryMessenger;
    m.setMockMessageHandler(_urlCh, null);
    m.setMockMethodCallHandler(_shareCh, null);
  }
}

/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'cm_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

Future<void> _openCv(RFlow f) async {
  try {
    await f.openFromDrawer(_bn.cvTitle);
  } catch (e) {
    f.note('drawer path failed ($e); pushed the screen');
    await f.backToHome();
    await f.pushScreen(const CvBuilderScreen());
  }
  await f.waitFor(find.byType(CvBuilderScreen), seconds: 20, what: 'CV builder');
}

Future<void> _openMi(RFlow f) async {
  try {
    await f.openFromDrawer(_bn.miTitle);
  } catch (e) {
    f.note('drawer path failed ($e); pushed the screen');
    await f.backToHome();
    await f.pushScreen(const MockInterviewScreen());
  }
  await f.waitFor(find.byType(MockInterviewScreen), seconds: 20, what: 'Mock interview');
}

Future<List<Map<String, dynamic>>> _rows(ApiClient api, String path) async =>
    [for (final r in await api.listItems(path)) r.cast<String, dynamic>()];

Future<int> _balance(RFlow f, ApiClient api) async =>
    ((await f.net(() => api.getJson('/career/status')))['credits_balance'] as num).toInt();

Future<Map<String, dynamic>> _cv(RFlow f, ApiClient api) async {
  final rows = await f.net(() => _rows(api, 'cv'));
  if (rows.length != 1) throw TestFailure('expected ONE CV row on the server, got ${rows.length}');
  return rows.single;
}

/// Bottom-sheet "Done" of the education / experience / skill forms.
Future<void> _sheetDone(RFlow f) =>
    f.tap(find.text(_bn.cvDone).hitTestable().last, settleSeconds: 1.5);

Future<void> _saveFab(RFlow f) async {
  await f.tap(find.byType(FloatingActionButton).hitTestable(), settleSeconds: 3);
}

Future<void> _closeSheet(RFlow f) async {
  await f.tester.binding.handlePopRoute();
  await f.pumpFor(const Duration(seconds: 1));
}

void _noLayoutError(RFlow f, String where) {
  final e = f.tester.takeException();
  if (e != null) throw TestFailure('layout error at 200% ($where): ${'$e'.split('\n').first}');
}

/// The CV the later flows start from (cv1 makes it; this keeps cv2/cv3
/// runnable alone).
Future<void> _ensureCv(RFlow f, ApiClient api) async {
  final rows = await f.net(() => _rows(api, 'cv'));
  if (rows.isNotEmpty) return;
  await f.net(() => api.createItem('cv', {
        'name': _name, 'headline': _headline, 'phone': _phone, 'email': 'rahima@example.com',
        'location': 'মিরপুর, ঢাকা',
        'education': [{'degree': _degree, 'institution': 'ঢাকা কলেজ', 'year': _year}],
        'experience': [{'title': _title2, 'org': _org, 'dates': _dates, 'bullets': [_b1, _b2]}],
        'skills': ['ট্যালি', 'এক্সেল'],
      }));
}

// ======================================================== MOCK INTERVIEW
Future<void> _openRole(RFlow f, String roleName) async {
  await _openMi(f);
  final entry = find.text(_bn.crrRoleEntry).hitTestable();
  await f.waitFor(entry, seconds: 15, what: 'the role practice card (career_plus)');
  await f.tap(entry, settleSeconds: 3);
  await f.waitFor(find.byType(InterviewRoleScreen), what: 'role screen');
  final role = find.text(roleName).hitTestable();
  await f.scrollToBuilt(role, what: 'role "$roleName"');
  await f.tap(role, settleSeconds: 3);
  await f.waitFor(find.text(_bn.crrSubmit), seconds: 15, what: 'the first question');
}

Future<void> _answer(RFlow f, String text) async {
  final field = find.descendant(of: find.byType(InterviewRoleScreen), matching: find.byType(TextField));
  await f.waitFor(field, what: 'answer box');
  await f.tester.ensureVisible(field.first);
  await f.tester.enterText(field.first, text);
  await f.pumpFor(const Duration(milliseconds: 500));
}

Future<void> _submit(RFlow f) async {
  FocusManager.instance.primaryFocus?.unfocus();
  await f.pumpFor(const Duration(milliseconds: 800));
  final b = find.text(_bn.crrSubmit);
  await f.scrollToBuilt(b, what: 'Get feedback');
  await f.tap(b, settleSeconds: 3);
}

/// The export screen's summary box (first text field), scrolled back into
/// view like a finger (the lazy list drops it once the page is scrolled down).
Future<void> _upTo(RFlow f, Finder all, String what) async {
  for (var i = 0; i < 20 && all.evaluate().isEmpty; i++) {
    await f.tester.drag(find.byType(ListView).last, const Offset(0, 400), warnIfMissed: false);
    await f.tester.pump(const Duration(milliseconds: 350));
  }
  await f.waitFor(all, seconds: 2, what: what);
  await f.tester.ensureVisible(all.first);
  await f.pumpFor(const Duration(milliseconds: 400));
}

Future<void> _langChip(RFlow f, String label) async {
  final c = find.widgetWithText(ChoiceChip, label);
  await _upTo(f, c, 'language chip $label');
  await f.tap(c, settleSeconds: 1);
}

Future<Finder> _summaryField(RFlow f) async {
  final all = find.descendant(of: find.byType(CvExportScreen), matching: find.byType(TextField));
  await _upTo(f, all, 'summary');
  await f.tester.ensureVisible(all.first);
  await f.pumpFor(const Duration(milliseconds: 400));
  return all.first;
}

/// "AI দিয়ে ঘষামাজা" is both the section title and its button (the last).
Future<void> _tapPolish(RFlow f) async {
  // the last refusal's message sits over the bottom button for 10 s; a user
  // swipes it away — so does the test
  ScaffoldMessenger.of(f.tester.element(find.byType(CvExportScreen))).removeCurrentSnackBar();
  await f.pumpFor(const Duration(milliseconds: 600));
  await f.scrollToBuilt(find.text(_bn.crrAiPolishHelp), what: 'AI polish section');
  final b = find.text(_bn.crrAiPolish);
  await f.waitFor(b, what: 'AI polish');
  await f.tester.ensureVisible(b.last);
  await f.pumpFor(const Duration(milliseconds: 500));
  await f.tester.tap(b.last, warnIfMissed: false);
  await f.pumpFor(const Duration(seconds: 1));
}

Finder _scoreText() => find.byWidgetPredicate((w) =>
    w is Text && RegExp(r'^স্কোর: ১০০-এর মধ্যে [০-৯]+$').hasMatch(w.data ?? ''));

Future<void> _askAi(RFlow f, {String? label}) async {
  final b = find.text(label ?? _bn.crrAiFeedbackBtn);
  await f.scrollToBuilt(b, what: 'AI feedback button');
  await f.tap(b, settleSeconds: 4);
}

void registerCvMockProofFlows() {
  // ------------------------------------------------------------ cv1
  realityFlow('cv1_build_bangla_digits_reopen', 'CV builder',
      'Bangla CV (header, education ২০২২, experience dates + ৩০০, skills) -> one server row with every Bangla digit kept; edit experience + delete a skill; reopen -> all there; preview -> share',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final phone = _Phone(f.tester)..install();
    try {
      await f.step('open সিভি বিল্ডার (drawer) -> welcome -> start', () async {
        await _openCv(f);
        await f.waitFor(find.text(_bn.cvStart).hitTestable(), seconds: 15, what: 'first-run welcome');
        await f.shot('cv-welcome');
        await f.tap(find.text(_bn.cvStart).hitTestable(), settleSeconds: 2);
      });
      await f.step('header in Bangla (phone in Bangla digits)', () async {
        await f.enter(_name, label: _bn.cvFullName);
        await f.enter(_headline, label: _bn.cvHeadline);
        await f.enter(_phone, label: _bn.cvPhone);
        await f.enter('rahima@example.com', label: _bn.cvEmail);
        await f.enter('মিরপুর, ঢাকা', label: _bn.cvLocation);
      });
      await f.step('education: বিবিএ, ঢাকা কলেজ, ২০২২', () async {
        final add = find.text(_bn.cvAddEducation).hitTestable();
        await f.scrollToBuilt(add, what: 'add education');
        await f.tap(add, settleSeconds: 2);
        await f.enter(_degree, label: _bn.cvDegree);
        await f.enter('ঢাকা কলেজ', label: _bn.cvInstitution);
        await f.enter(_year, label: _bn.cvYear);
        await f.shot('cv-education-sheet');
        await _sheetDone(f);
        await f.waitFor(find.text(_degree), what: 'the education entry');
      });
      await f.step('experience: dates + bullets in Bangla digits', () async {
        final add = find.text(_bn.cvAddExperience).hitTestable();
        await f.scrollToBuilt(add, what: 'add experience');
        await f.tap(add, settleSeconds: 2);
        await f.enter(_title, label: _bn.cvJobTitle);
        await f.enter(_org, label: _bn.cvOrganisation);
        await f.enter(_dates, label: _bn.cvDates);
        await f.enter('$_b1\n$_b2', label: _bn.cvBullets);
        await _sheetDone(f);
        await f.waitFor(find.text(_title), what: 'the experience entry');
      });
      await f.step('skills: ট্যালি, এক্সেল, টাইপিং', () async {
        for (final sk in ['ট্যালি', 'এক্সেল', 'টাইপিং']) {
          final add = find.text(_bn.cvAddSkill).hitTestable();
          await f.scrollToBuilt(add, what: 'add skill');
          await f.tap(add, settleSeconds: 2);
          await f.enter(sk, label: _bn.cvSkillLabel);
          await _sheetDone(f);
          await f.waitFor(find.widgetWithText(InputChip, sk), what: 'skill chip $sk');
        }
        await f.shot('cv-form-filled');
      });
      await f.step('Save -> ONE row on the server, every Bangla digit kept', () async {
        await _saveFab(f);
        await f.waitFor(find.text(_bn.cvSaved), seconds: 15, what: '"CV saved"');
        await f.eventually('the CV row on the server', () async => (await _rows(api, 'cv')).length == 1);
        final cv = await _cv(f, api);
        final edu = (cv['education'] as List).single as Map;
        final exp = (cv['experience'] as List).single as Map;
        if (cv['name'] != _name || cv['phone'] != _phone || edu['year'] != _year ||
            exp['dates'] != _dates || '${exp['bullets']}' != '[$_b1, $_b2]' ||
            (cv['skills'] as List).length != 3) {
          throw TestFailure('server CV: $cv');
        }
      });
      await f.step('edit: experience title -> সিনিয়র; delete skill টাইপিং -> saved', () async {
        final tile = find.text(_title).hitTestable();
        await f.scrollToBuilt(tile, what: 'experience tile');
        await f.tap(tile, settleSeconds: 2);
        final field = find.ancestor(of: find.text(_bn.cvJobTitle), matching: find.byType(TextField));
        await f.tester.enterText(field.first, _title2);
        await f.pumpFor(const Duration(milliseconds: 400));
        await _sheetDone(f);
        final chip = find.widgetWithText(InputChip, 'টাইপিং');
        await f.scrollToBuilt(chip, what: 'skill chip');
        final ml = MaterialLocalizations.of(f.tester.element(chip));
        await f.tap(find.descendant(of: chip, matching: find.byTooltip(ml.deleteButtonTooltip)).hitTestable(),
            settleSeconds: 1.5);
        await f.tap(find.widgetWithText(FilledButton, _bn.delete).hitTestable(), settleSeconds: 1.5);
        await _saveFab(f);
        await f.eventually('the edit on the server', () async {
          final cv = (await _rows(api, 'cv')).single;
          return ((cv['experience'] as List).single as Map)['title'] == _title2 &&
              !(cv['skills'] as List).contains('টাইপিং') && (cv['skills'] as List).length == 2;
        });
      });
      await f.step('reopen -> everything is there', () async {
        await f.backToHome();
        await _openCv(f);
        await f.waitFor(_sees(_name), seconds: 15, what: 'name after reopen');
        f.expectVisible(_sees(_phone), 'phone in Bangla digits');
        f.expectVisible(find.text(_degree), 'education');
        await f.scrollToBuilt(find.text(_title2), what: 'edited experience after reopen');
        f.expectVisible(_sees(_dates), 'dates in Bangla digits');
        await f.shot('cv-reopened');
      });
      await f.step('preview -> the CV text -> Share hands it to the phone', () async {
        await f.tap(find.byTooltip(_bn.cvPreview).hitTestable(), settleSeconds: 2);
        await f.waitFor(_sees(_b1), what: 'preview text');
        await f.shot('cv-preview');
        await f.tap(find.text(_bn.cvShare).hitTestable(), settleSeconds: 2);
        final s = phone.shared.where((x) => x['method'] == 'share').toList();
        if (s.isEmpty || !'${s.last['text']}'.contains(_year) || !'${s.last['text']}'.contains(_b1)) {
          throw TestFailure('shared: ${phone.shared}');
        }
        await _closeSheet(f);
      });
    } finally {
      phone.remove();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

  // ------------------------------------------------------------ cv2
  realityFlow('cv2_polish_guard_pdf_print', 'CV builder',
      'AI polish: an added MBA is refused (named, nothing changed, no credit); clean polish -> Use -> facts kept, 1 credit; ATS in Bangla digits; English PDF to share; Bangla print page link',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await _ensureCv(f, api);
    final phone = _Phone(f.tester)..install();
    try {
      await f.step('builder -> "PDF ও ধাঁচ" -> export screen with the ATS score', () async {
        await _openCv(f);
        final b = find.text(_bn.crrCvExportAction).hitTestable();
        await f.waitFor(b, seconds: 15, what: 'export button (career_plus)');
        await f.tap(b, settleSeconds: 4);
        await f.waitFor(find.byType(CvExportScreen), what: 'export screen');
        await f.scrollToBuilt(find.byWidgetPredicate((w) =>
            w is Text && RegExp(r'^স্কোর: ১০০-এর মধ্যে [০-৯]+$').hasMatch(w.data ?? '')),
            what: 'ATS score in Bangla digits');
        await f.shot('cv-export');
      });
      await f.step('the AI adds an MBA -> refused, named, nothing changed, no credit used', () async {
        final before = await _balance(f, api);
        final sum = await _summaryField(f);
        await f.tester.enterText(sum, 'দুই বছর হিসাবের কাজ করেছি। TRAP-CI');
        await f.pumpFor(const Duration(milliseconds: 400));
        await _tapPolish(f);
        await f.waitFor(find.byKey(const ValueKey('cv-polish-msg')), seconds: 20, what: 'the refusal message');
        f.expectVisible(_sees('এমবিএ'), 'the refusal names the MBA');
        f.expectVisible(_sees('কোনো ক্রেডিট কাটা হয়নি'), '"no credits were used"');
        await f.shot('cv-polish-refused');
        if (find.text(_bn.crrAiUse).evaluate().isNotEmpty) throw TestFailure('the invented polish was offered');
        if (await _balance(f, api) != before) throw TestFailure('a refused polish was charged');
        final cv = await _cv(f, api);
        if ('$cv'.contains('এমবিএ')) throw TestFailure('the MBA reached the CV: $cv');
      });
      await f.step('clean polish -> result sheet -> Use -> facts kept, exactly 1 credit', () async {
        final before = await _balance(f, api);
        final sum = await _summaryField(f);
        await f.tester.enterText(sum, 'দুই বছর হিসাবের কাজ করেছি, ট্যালি জানি।');
        await f.pumpFor(const Duration(milliseconds: 400));
        await _tapPolish(f);
        await f.waitFor(find.text(_bn.crrAiResult), seconds: 20, what: 'the AI result sheet');
        f.expectVisible(_sees('দক্ষতার সাথে $_b1'), 'the polished bullet keeps ৩০০');
        f.expectVisible(find.text(_bn.crrAiCheckNote), 'the "check every line" note');
        await f.shot('cv-polish-result');
        await f.tap(find.text(_bn.crrAiUse).hitTestable(), settleSeconds: 3);
        await f.waitFor(find.text(_bn.crrAiApplied), seconds: 15, what: '"AI text applied"');
        final cv = await _cv(f, api);
        final exp = (cv['experience'] as List).single as Map;
        final edu = (cv['education'] as List).single as Map;
        if (!'${cv['summary']}'.contains('(CI)') || exp['title'] != _title2 || exp['org'] != _org ||
            exp['dates'] != _dates || !'${exp['bullets']}'.contains('দক্ষতার সাথে $_b1') ||
            edu['degree'] != _degree || edu['year'] != _year || '$cv'.contains('এমবিএ')) {
          throw TestFailure('polished CV on the server: $cv');
        }
        final after = await _balance(f, api);
        if (after != before - 1) throw TestFailure('polish charged ${before - after}, expected 1');
      });
      await f.step('English PDF -> a real PDF file to the share sheet', () async {
        await _langChip(f, _bn.crrLangEn);
        final dl = find.text(_bn.crrPdfDownload);
        await f.scrollToBuilt(dl, what: 'PDF download');
        await f.tap(dl, settleSeconds: 5);
        await f.eventually('a PDF reached the share sheet', () async =>
            phone.shared.any((x) => x['method'] == 'shareFiles'));
        final sh = phone.shared.lastWhere((x) => x['method'] == 'shareFiles');
        final path = '${(sh['paths'] as List).single}';
        final bytes = await f.net(() => File(path).readAsBytes());
        if (ascii.decode(bytes.take(4).toList()) != '%PDF' || '${(sh['mimeTypes'] as List).single}' != 'application/pdf') {
          throw TestFailure('not a PDF: $sh');
        }
      });
      await f.step('Bangla print page -> the browser gets a signed link with the Bangla CV', () async {
        await _langChip(f, _bn.crrLangBn);
        final pr = find.text(_bn.crrPrintPage);
        await f.scrollToBuilt(pr, what: 'print page');
        await f.tap(pr, settleSeconds: 4);
        await f.eventually('the print link went to the browser', () async => phone.links.isNotEmpty);
        final link = phone.links.last;
        if (!link.contains('/career/cv/print/')) throw TestFailure('link: $link');
        final html = await f.net(() async {
          final hc = HttpClient();
          try {
            final req = await hc.getUrl(Uri.parse(link));
            final res = await req.close();
            return await res.transform(utf8.decoder).join();
          } finally {
            hc.close(force: true);
          }
        });
        for (final s in [_name, 'শিক্ষাগত যোগ্যতা', _year, '৩০০টি', 'PDF হিসেবে সেভ']) {
          if (!html.contains(s)) throw TestFailure('print page lacks "$s"');
        }
        await f.shot('cv-print-link');
      });
    } finally {
      phone.remove();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

  // ------------------------------------------------------------ cv3
  realityFlow('cv3_offline_save_bn200', 'CV builder',
      'Edit saved offline -> honest "not saved" + Try again, text kept -> online -> saved once (one row); opened offline -> Try again; Bangla 200% form/sheets/export',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await _ensureCv(f, api);
    const newHead = '$_headline (ট্যালি, ভ্যাট)';
    await f.step('no network -> edit + Save -> honest "not saved" + Try again; the text stays', () async {
      await _openCv(f);
      await f.waitFor(_sees(_name), seconds: 15, what: 'the CV');
      await _net(f, 'block');
      final head = find.ancestor(of: find.text(_bn.cvHeadline), matching: find.byType(TextField));
      await f.tester.enterText(head.first, newHead);
      await f.pumpFor(const Duration(milliseconds: 400));
      await _saveFab(f);
      await f.waitFor(find.byKey(const ValueKey('cv-save-failed')), seconds: 40, what: 'save failed + Try again');
      f.expectVisible(_sees(_bn.cm29CvSaveFailed), 'the honest Bangla reason');
      f.expectVisible(_sees(newHead), 'the typed text is still there');
      f.expectVisible(find.byType(FloatingActionButton), 'Save is still offered');
      await f.shot('cv-save-offline');
    });
    await f.step('online -> Try again -> saved once, still ONE CV row', () async {
      await _net(f, 'unblock');
      await f.tap(find.widgetWithText(SnackBarAction, _bn.retry), settleSeconds: 4);
      await f.waitFor(find.text(_bn.cvSaved), seconds: 20, what: '"CV saved"');
      final cv = await _cv(f, api);
      if (cv['headline'] != newHead) throw TestFailure('headline on the server: ${cv['headline']}');
    });
    await f.step('opened with NO network -> honest error + Try again', () async {
      await f.backToHome();
      await _net(f, 'block');
      await _openCv(f);
      await f.waitFor(find.text(_bn.loadFailed), seconds: 40, what: 'load failed');
      await f.shot('cv-open-offline');
      await _net(f, 'unblock');
      await f.tap(find.text(_bn.retry).hitTestable(), settleSeconds: 4);
      await f.waitFor(_sees(newHead), seconds: 20, what: 'the CV after Try again');
    });
    await f.step('Bangla at 200% text: form, experience sheet, export screen', () async {
      await f.backToHome();
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      try {
        await f.pumpFor(const Duration(seconds: 1));
        await _openCv(f);
        await f.waitFor(_sees(_name), seconds: 15, what: 'the CV at 200%');
        await f.shot('cv-200-form');
        _noLayoutError(f, 'form');
        final tile = find.text(_title2);
        await f.scrollToBuilt(tile, what: 'experience at 200%');
        await f.tap(tile, settleSeconds: 2);
        await f.shot('cv-200-experience-sheet');
        _noLayoutError(f, 'experience sheet');
        await _closeSheet(f);
        // the export button is at the top of the form: open it fresh
        await f.backToHome();
        await _openCv(f);
        final b = find.text(_bn.crrCvExportAction);
        await f.scrollToBuilt(b, what: 'export at 200%');
        await f.tap(b, settleSeconds: 4);
        await f.waitFor(find.byType(CvExportScreen), what: 'export at 200%');
        await f.shot('cv-200-export');
        await f.scrollToBuilt(find.text(_bn.crrAiPolishHelp), what: 'export bottom at 200%');
        await f.shot('cv-200-export-bottom');
        _noLayoutError(f, 'export');
      } finally {
        f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      }
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

  // ------------------------------------------------------------ mi1
  realityFlow('mi1_role_answers_ai_feedback_bn', 'Mock interview',
      'Role ব্যাংক অফিসার: Bangla question -> Bangla answer -> rubric score in Bangla digits -> Bangla AI feedback (1 credit) -> all answered -> finish + average -> history (server)',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    const roleName = 'ব্যাংক অফিসার';
    await f.step('মক ইন্টারভিউ (drawer) -> পদ ধরে অনুশীলন -> ব্যাংক অফিসার -> Bangla question', () async {
      await _openRole(f, roleName);
      f.expectVisible(find.text('ব্যাংকে কেন চাকরি করতে চান?'), 'the first question in Bangla');
      await f.shot('mi-question');
    });
    await f.step('Bangla answer -> rubric score in Bangla digits + tips', () async {
      await _answer(f,
          'আমি গ্রাহকদের সেবা দিতে চাই এবং আর্থিক খাতে ক্যারিয়ার গড়তে চাই। যেমন, বিশ্ববিদ্যালয়ে ৩ মাস '
          'একটি ব্যাংকে ইন্টার্নশিপ করেছি, সেখানে গ্রাহকের আস্থা কীভাবে তৈরি হয় তা শিখেছি।');
      await _submit(f);
      await f.waitFor(_scoreText(), seconds: 15, what: 'the score in Bangla digits');
      f.expectVisible(find.text(_bn.crrRubricLabel), '"rule-based — not an AI grade"');
      await f.shot('mi-rubric');
    });
    await f.step('AI feedback in Bangla -> exactly 1 credit', () async {
      final before = await _balance(f, api);
      await _askAi(f);
      await f.waitFor(find.byKey(const ValueKey('mi-ai-text')), seconds: 20, what: 'AI feedback');
      f.expectVisible(_sees('ভালো দিক'), 'Bangla strengths');
      f.expectVisible(_sees('উন্নতি'), 'Bangla improvements');
      await f.shot('mi-ai-feedback');
      final after = await _balance(f, api);
      if (after != before - 1) throw TestFailure('AI feedback charged ${before - after}, expected 1');
      await f.eventually('the answer + AI feedback in the history (server)', () async {
        final s = await _rows(api, 'interview/sessions');
        return s.any((x) => x['role'] == 'bank' && x['question_id'] == 'bk1' &&
            '${x['ai_feedback']}'.contains('ভালো দিক') && x['score'] is num);
      });
    });
    await f.step('answer every question -> finish -> average score', () async {
      for (var i = 2; i <= 6; i++) {
        await f.tap(find.text(_bn.crrNext).hitTestable(), settleSeconds: 2);
        await _answer(f, 'আমি নিয়ম মেনে কাজ করি, গ্রাহকের কথা শুনি এবং প্রতিদিন পরিকল্পনা করি। যেমন একবার $i দিনে কাজ শেষ করেছি।');
        await _submit(f);
        await f.waitFor(_scoreText(), seconds: 15, what: 'score for question $i');
      }
      await f.tap(find.text(_bn.crrFinish).hitTestable(), settleSeconds: 2);
      await f.waitFor(find.text(_bn.crrDoneTitle), what: 'finished');
      f.expectVisible(find.byWidgetPredicate((w) =>
          w is Text && RegExp(r'^গড় স্কোর: ১০০-এর মধ্যে [০-৯]+$').hasMatch(w.data ?? '')), 'average in Bangla digits');
      await f.shot('mi-finished');
      await f.eventually('6 practice rows for the bank role', () async =>
          (await _rows(api, 'interview/sessions')).where((x) => x['role'] == 'bank').length == 6);
    });
    await f.step('back on মক ইন্টারভিউ: the practice is in the history', () async {
      await f.back();
      await f.waitFor(find.text(_bn.miHistoryTitle), seconds: 15, what: 'history on the first screen');
      await f.scrollToBuilt(find.text(roleName), what: 'a history row named ব্যাংক অফিসার');
      await f.shot('mi-history');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 8));

  // ------------------------------------------------------------ mi2
  realityFlow('mi2_cut_not_charged_history', 'Mock interview',
      'A cut AI reply: whole lines only + "no credits were used", balance unchanged; Try again -> full feedback, 1 credit; history row has the feedback',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await f.step('ফ্রেশার -> answer -> AI reply is CUT -> whole lines only, no credit used', () async {
      await _openRole(f, 'ফ্রেশার (প্রথম চাকরি)');
      await _answer(f, 'আমি বিশ্ববিদ্যালয়ে পড়াশোনা শেষ করেছি, একটি প্রজেক্টে দক্ষতা দেখিয়েছি। CUT-CI');
      await _submit(f);
      await f.waitFor(_scoreText(), seconds: 15, what: 'rubric');
      final before = await _balance(f, api);
      await _askAi(f);
      await f.waitFor(find.byKey(const ValueKey('mi-ai-cut')), seconds: 20, what: 'the cut note');
      f.expectVisible(_sees('কোনো ক্রেডিট কাটা হয়নি'), '"no credits were used"');
      final shown = f.tester.widget<Text>(find.byKey(const ValueKey('mi-ai-text'))).data ?? '';
      final lines = shown.split('\n');
      if (lines.length != 2 || !lines.every((l) => l.trim().endsWith('(CI)'))) {
        throw TestFailure('cut reply shown mid-word: "$shown"');
      }
      await f.shot('mi-ai-cut');
      if (await _balance(f, api) != before) throw TestFailure('a cut AI reply was charged');
    });
    await f.step('fix the answer -> Try again -> full feedback, exactly 1 credit', () async {
      final before = await _balance(f, api);
      await _answer(f, 'আমি বিশ্ববিদ্যালয়ে পড়াশোনা শেষ করেছি, একটি প্রজেক্টে দক্ষতা দেখিয়েছি। আমার লক্ষ্য হিসাবের কাজে দক্ষ হওয়া।');
      await _askAi(f, label: _bn.cm29AiAgain);
      await f.eventually('the full feedback', () async =>
          find.byKey(const ValueKey('mi-ai-cut')).evaluate().isEmpty &&
          ((f.tester.widget<Text>(find.byKey(const ValueKey('mi-ai-text'))).data ?? '').split('\n').length == 5));
      await f.shot('mi-ai-full');
      final after = await _balance(f, api);
      if (after != before - 1) throw TestFailure('the full reply charged ${before - after}, expected 1');
      await f.eventually('the fresher row keeps the AI feedback', () async {
        final s = await _rows(api, 'interview/sessions');
        final r = s.where((x) => x['role'] == 'fresher' && x['question_id'] == 'fr1').toList();
        return r.length == 1 && '${r.single['ai_feedback']}'.split('\n').length == 5;
      });
    });
    await f.step('history shows both roles', () async {
      await f.back();
      await f.waitFor(find.text(_bn.miHistoryTitle), seconds: 15, what: 'history');
      await f.scrollToBuilt(find.text('ফ্রেশার (প্রথম চাকরি)'), what: 'fresher row in the history');
      await f.shot('mi-history-2');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ mi3
  realityFlow('mi3_offline_retry_bn200', 'Mock interview',
      'Answer sent offline -> honest error + Try again, answer kept -> online -> score; home opened offline -> Try again; Bangla 200% question/feedback/history',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    const ans = 'রাগী গ্রাহকের কথা মন দিয়ে শুনব, শান্ত থাকব, সমাধান দেব এবং পরে ফলো আপ করব। যেমন একবার ২ দিনে সমাধান করেছি।';
    await f.step('no network -> send answer -> honest error + Try again; the answer stays', () async {
      await _openRole(f, 'ব্যাংক অফিসার');
      await f.tap(find.text(_bn.crrSubmit), settleSeconds: 1); // empty -> hint
      await _answer(f, ans);
      await _net(f, 'block');
      await _submit(f);
      await f.waitFor(find.byKey(const ValueKey('mi-send-failed')), seconds: 40, what: 'send failed + Try again');
      f.expectVisible(_sees(_bn.cm29InterviewFailed), 'the honest Bangla reason');
      f.expectVisible(_sees(ans), 'the answer is kept');
      await f.shot('mi-offline');
    });
    await f.step('online -> Try again -> score', () async {
      await _net(f, 'unblock');
      await f.tap(find.widgetWithText(SnackBarAction, _bn.retry), settleSeconds: 4);
      await f.waitFor(_scoreText(), seconds: 20, what: 'score after Try again');
    });
    await f.step('মক ইন্টারভিউ opened with NO network -> honest error + Try again', () async {
      await f.backToHome();
      await _net(f, 'block');
      await _openMi(f);
      await f.waitFor(find.text(_bn.loadFailed), seconds: 40, what: 'load failed');
      await f.shot('mi-open-offline');
      await _net(f, 'unblock');
      await f.tap(find.text(_bn.retry).hitTestable(), settleSeconds: 4);
      await f.waitFor(find.text(_bn.miPickCategory), seconds: 20, what: 'the home after Try again');
    });
    await f.step('Bangla at 200% text: home + history, question, rubric, AI feedback', () async {
      await f.backToHome();
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      try {
        await f.pumpFor(const Duration(seconds: 1));
        await _openMi(f);
        await f.shot('mi-200-home');
        await f.scrollToBuilt(find.text(_bn.miHistoryTitle), what: 'history at 200%');
        await f.shot('mi-200-history');
        _noLayoutError(f, 'home');
        await f.backToHome();
        await _openRole(f, 'ব্যাংক অফিসার');
        await f.shot('mi-200-question');
        await _answer(f, ans);
        await _submit(f);
        await f.scrollToBuilt(_scoreText(), what: 'score at 200%');
        await f.shot('mi-200-rubric');
        await _askAi(f);
        await f.scrollToBuilt(find.byKey(const ValueKey('mi-ai-text')), seconds: 20, what: 'AI feedback at 200%');
        await f.shot('mi-200-ai');
        _noLayoutError(f, 'question / feedback');
      } finally {
        f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      }
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));
}
