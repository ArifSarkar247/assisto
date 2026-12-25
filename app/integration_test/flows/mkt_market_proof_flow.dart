// e2e-23-24 (board rows 23: marketing engine "প্রচার", 24: Assisto Market) —
// emulator E2E proof. Run by e2e.yml with group=start+mktmarket
// (settings_e2eproof + the seed_mkt_market seed: A = Rahim Store's owner on
// the Business plan with CI test credits; a Bangla product ৳৩৫০ sold to
// customers B and E 2.5 days ago; E said STOP at A's shop; A and B are
// owner-approved grocery sellers; D has an open need). The REAL app against
// the REAL server; only the AI model's words (backend/ci_e2e/fakes.py
// fake_mkt_polish: TRAP-CI adds "২০% ছাড়", TRAP2-CI adds "ফ্রি ডেলিভারি",
// CUT-CI is cut) and the phone's own hand-offs (share sheet) are fakes.
// The other people (B seller, D buyer, E group-buy joiner) act through the
// same public API their phones use.
//
//   mk1  Bangla questionnaire (10 steps, audience = families + office) ->
//        plan built from the shop's REAL numbers: post with "মিনিকেট চাল
//        ৫ কেজি" at ৳৩৫০ (Bangla digits), no offer the owner never gave;
//        facts panel = the real sales count
//   mk2  AI polish: the fake adds "২০% ছাড়" -> refused (number) + no credit;
//        adds "ফ্রি ডেলিভারি" -> refused (offer) + no credit; cut -> refused +
//        no credit; a clean rewrite keeps ৳৩৫০ -> exactly 1 credit; approve
//   mk3  share -> the share sheet gets the post + its tracked code; schedule
//        -> a reminder at the best hour (server row, Bangla time); stats:
//        the weekly report shows the server's real numbers, no invented
//        "best post"
//   mk4  follow-up (thank-you) approved -> switched on -> the real retention
//        job runs (fake clock 11:30 Dhaka): B gets it, E (opted out) gets
//        NOTHING; in-app is free (0 credits, as priced); a second run sends
//        nothing more
//   mk5  offline: polish with no network -> honest Bangla message, no credit;
//        opened offline -> error + Try again; Bangla 200% plan + questions
//   mm1  Market need via the form in Bangla digits (৪ কেজি, budget ৳১০০০,
//        group-buy on) -> the server row; B (seller) sees it WITHOUT A's name
//        or phone; B bids ৳৩০০ (৳২৫০ from ১০ kg)
//   mm2  ranking: "৬ more unlock ৳২৫০"; E joins ৬ -> bulk price on; accept
//        sheet says the seller will see my number -> COD deals for A and E
//        at ৳২৫০; E's number NOT in B's order, A's is
//   mm3  COD status: B delivered -> A's deal delivered + B's order delivered;
//        A rates 5; E cancels (order cancelled), cancel twice / a delivered
//        deal refused; A reports a need (server row)
//   mm4  seller side: A sees D's need (no D name / phone), bids ৯৫০ typed in
//        Bangla digits -> ৳950 on the server; D accepts -> A marks delivered
//        -> A's Business order delivered; careermkt: a note asking for an
//        advance or carrying a phone number is refused in Bangla, nothing stored
//   mm5  offline: Market opened offline -> honest Bangla error + Try again;
//        need form offline -> error, text kept; Bangla 200% tabs/need/form
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/bizai/weekly_report_screen.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/market/market_need_form.dart';
import 'package:assisto/screens/market/market_need_screen.dart';
import 'package:assisto/screens/market/market_screen.dart';
import 'package:assisto/screens/market/market_source.dart';
import 'package:assisto/screens/market/seller_verify_screen.dart';
import 'package:assisto/screens/mktengine/mkt_engine_screen.dart';
import 'package:assisto/screens/mktengine/mkt_questionnaire.dart';
import 'package:assisto/screens/mktengine/offer_codes_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = 'M${DateTime.now().millisecondsSinceEpoch % 100000}';
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

const _shareCh = MethodChannel('dev.fluttercommunity.plus/share');
const _rice = 'মিনিকেট চাল ৫ কেজি';
const _price = '৳৩৫০';
const _phoneD = '01700000004';
const _phoneE = '01700000006';
/// mock08-20: run a server call that may be REFUSED; f.net swallows an
/// exception (runAsync -> null), so the refusal comes back as a value.
Future<({Map<String, dynamic>? ok, ApiException? err})> _try(
    RFlow f, Future<Map<String, dynamic>> Function() call) async {
  final r = await f.net(() async {
    try {
      return (ok: await call(), err: null);
    } on ApiException catch (e) {
      return (ok: null, err: e);
    }
  });
  return r;
}

// mock08-20: the CI-only fake SMS code (settings_e2eproof.E2E_TEST_OTP)
const _otpCode = String.fromEnvironment('E2E_TEST_OTP', defaultValue: '135790');

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is EditableText && w.controller.text.contains(s)));

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'bn';
  return c;
}

final _tokens = <String, String>{};

/// Another seeded person's phone, signed in on its own harness device (the
/// app's session is never touched).
Future<ApiClient> _person(RFlow f, String phone) async {
  final tok = _tokens[phone] ??= await f.net(() async {
    final keep = AppConfig.authToken;
    final dev = AppConfig.deviceId;
    AppConfig.deviceId = 'mktmarket-$phone';
    try {
      return (await ApiClient().login(identifier: phone, password: Seed.password)).token;
    } finally {
      AppConfig.deviceId = dev;
      AppConfig.authToken = keep;
    }
  });
  return ApiClient.detached(tok)..lang = 'bn';
}

Future<int> _uid(RFlow f, ApiClient api) async {
  final me = await f.net(() => api.getJson('/me'));
  return ((me['id'] ?? (me['user'] as Map?)?['id']) as num).toInt();
}

Future<String> _nameOf(RFlow f, ApiClient api) async {
  final me = await f.net(() => api.getJson('/me'));
  return '${me['name'] ?? (me['user'] as Map?)?['name'] ?? ''}';
}

/// The share sheet, faked behind its platform channel.
class _Phone {
  final WidgetTester tester;
  _Phone(this.tester);
  final shared = <Map>[];

  void install() {
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(_shareCh, (call) async {
      final a = call.arguments is Map ? call.arguments as Map : const {};
      shared.add({'method': call.method, ...a});
      return 'dev.fluttercommunity.plus/share/success';
    });
  }

  void remove() => tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(_shareCh, null);
}

/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'mm_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

void _noLayoutError(RFlow f, String where) {
  final e = f.tester.takeException();
  if (e != null) throw TestFailure('layout error at 200% ($where): ${'$e'.split('\n').first}');
}

Future<void> _snackGone(RFlow f) async {
  final s = find.byType(SnackBar);
  if (s.evaluate().isNotEmpty) {
    ScaffoldMessenger.of(f.tester.element(s.first)).removeCurrentSnackBar();
    await f.pumpFor(const Duration(milliseconds: 500));
  }
}

Future<int> _balance(RFlow f, ApiClient api) async =>
    ((await f.net(() => api.getJson('/credits/history')))['balance'] as num).toInt();

// ============================================================ marketing
Future<void> _openMkt(RFlow f) async {
  await f.backToHome();
  try {
    await f.openFromDrawer(_bn.mktTitle);
  } catch (e) {
    f.note('drawer path failed ($e); pushed the screen');
    await f.backToHome();
    await f.pushScreen(const MktEngineScreen());
  }
  await f.waitFor(find.byType(MktEngineScreen), seconds: 20, what: 'marketing engine');
}

Future<Map<String, dynamic>> _mkt(RFlow f, ApiClient api) async => await f.net(() => api.getJson('/mkt'));

Future<Map<String, dynamic>> _item(RFlow f, ApiClient api, String id) async {
  final plan = (await _mkt(f, api))['plan'] as Map?;
  if (plan == null) throw TestFailure('no marketing plan on the server');
  return ((plan['items'] as List).cast<Map>().firstWhere((i) => i['id'] == id)).cast<String, dynamic>();
}

/// The card of plan item [id] (mkt_engine_screen keys every item card).
Finder _card(String id) => find.byKey(ValueKey('mkt-item-$id'));

Future<void> _tapIn(RFlow f, String id, Finder what, String label, {double settle = 3}) async {
  final card = _card(id);
  await f.scrollToBuilt(card, what: 'the card $id ("$label")');
  final b = find.descendant(of: card, matching: what);
  if (b.evaluate().isEmpty) {
    await f.tester.ensureVisible(card);
    await f.scrollToBuilt(b, what: '"$label" in card $id');
  }
  await f.tester.ensureVisible(b.first);
  await f.pumpFor(const Duration(milliseconds: 400));
  await f.tap(b.first, settleSeconds: settle);
}

/// The plan exists (mk1 makes it; this keeps mk2..mk5 runnable alone).
Future<void> _ensurePlan(RFlow f, ApiClient api) async {
  final ov = await _mkt(f, api);
  if (ov['plan'] != null) return;
  await f.net(() => api.postJson('/mkt/profile', {
        'answers': {
          'business_type': 'grocery', 'area': 'মিরপুর ১০, ঢাকা', 'delivery': 'city',
          'customers': ['families', 'office'], 'price_level': 'mid', 'goals': ['more_sales', 'repeat'],
          'budget': '0', 'channels': ['facebook', 'whatsapp'], 'tone': 'friendly', 'offers': ['none'],
        },
      }));
  await f.net(() => api.postJson('/mkt/generate'));
}

Future<void> _setBody(RFlow f, ApiClient api, String id, String body) async {
  await f.net(() => api.patchJson('/mkt/items/$id', {'body': body}));
}

Future<void> _polishUi(RFlow f, String id) async {
  await _snackGone(f);
  // the answer arrives as a 4-second message: look right away
  await _tapIn(f, id, find.byTooltip(_bn.mktPolish), 'AI polish', settle: 0.3);
}

/// Raw server reads for f.eventually probes (they already run off the
/// fake-async zone — no f.net inside a probe).
Future<Map<String, dynamic>> _itemRaw(ApiClient api, String id) async {
  final plan = (await api.getJson('/mkt'))['plan'] as Map?;
  final items = ((plan?['items'] as List?) ?? const []).cast<Map>();
  return items.firstWhere((i) => i['id'] == id, orElse: () => const {}).cast<String, dynamic>();
}

void registerMktMarketProofFlows() {
  // ------------------------------------------------------------ mk1
  realityFlow('mk1_questionnaire_plan_real_prices_bn', 'Marketing engine',
      'Bangla questionnaire (audience families + office, no offers) -> plan from REAL numbers: post with মিনিকেট চাল at ৳৩৫০ (Bangla digits), no invented offer; facts = real sales',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await f.step('open মার্কেটিং ইঞ্জিন -> welcome -> start', () async {
      await _openMkt(f);
      final start = find.text(_bn.mktStart).hitTestable();
      await f.waitFor(start, seconds: 20, what: 'welcome "start" (fresh seed)');
      await f.shot('mk-welcome');
      await f.tap(start, settleSeconds: 3);
      await f.waitFor(find.byType(MktQuestionnaireScreen), what: 'questionnaire');
    });
    Future<void> pick(List<String> labels) async {
      for (final l in labels) {
        final o = find.text(l);
        await f.scrollToBuilt(o, what: 'option "$l"');
        await f.tester.ensureVisible(o.first);
        await f.tap(o.first, settleSeconds: 0.8);
      }
    }

    Future<void> next({bool last = false}) async {
      final b = find.text(last ? _bn.mktBuildPlan : _bn.mktNext);
      await f.scrollToBuilt(b, what: last ? 'build plan' : 'next step');
      await f.tester.ensureVisible(b.first);
      await f.tap(b.first, settleSeconds: last ? 6 : 2);
    }

    Future<void> typeText(String s) async {
      final tf = find.descendant(of: find.byType(MktQuestionnaireScreen), matching: find.byType(TextField));
      await f.waitFor(tf, what: 'text answer');
      await f.tester.enterText(tf.first, s);
      await f.pumpFor(const Duration(milliseconds: 400));
    }

    await f.step('10 Bangla steps: type, area, delivery, audience, price, goals, budget, channels, tone, offers', () async {
      await pick(['মুদি / নিত্যপণ্য']);
      await next();
      await typeText('মিরপুর ১০, ঢাকা');
      await next();
      await pick(['পুরো শহরে ডেলিভারি']);
      await next();
      await pick(['পরিবার / গৃহিণী', 'অফিসের চাকরিজীবী']); // the audience
      await f.shot('mk-q-audience');
      await next();
      await pick(['মাঝারি দাম, ভালো মান']);
      await next();
      await pick(['বিক্রি বাড়ানো', 'পুরোনো গ্রাহক বারবার আসুক']);
      await next();
      await pick(['এখন কিছু না (ফ্রি পোস্ট)']);
      await next();
      await pick(['Facebook পেজ', 'WhatsApp (মেসেজ ও স্ট্যাটাস)']);
      await next();
      await pick(['বন্ধুর মতো, আপন']);
      await next();
      await pick(['এখন কোনো অফার না']);
      await next();
      await typeText('১০ বছরের পুরোনো দোকান');
      await next(last: true);
      await f.eventually('the plan on the server', () async => (await api.getJson('/mkt'))['plan'] != null,
          seconds: 30);
    });
    await f.step('server: answers kept exactly; the post uses the REAL catalog price; no invented offer', () async {
      final ov = await _mkt(f, api);
      final ans = (ov['answers'] as Map).cast<String, dynamic>();
      if ('${ans['customers']}' != '[families, office]' || ans['area'] != 'মিরপুর ১০, ঢাকা' ||
          '${ans['offers']}' != '[none]') {
        throw TestFailure('answers on the server: $ans');
      }
      final items = ((ov['plan'] as Map)['items'] as List).cast<Map>();
      final posts = items.where((i) => i['section'] == 'content' && i['kind'] != 'calendar').toList();
      if (!posts.any((p) => '${p['body']}'.contains(_rice) && '${p['body']}'.contains(_price))) {
        throw TestFailure('no post with $_rice at $_price: ${posts.map((p) => p['body']).toList()}');
      }
      for (final p in posts) {
        final b = '${p['body']}';
        if (RegExp('ছাড়|ছাড়|ফ্রি ডেলিভারি|উপহার|%').hasMatch(b)) {
          throw TestFailure('an offer the owner never gave: $b');
        }
      }
      final strategy = items.where((i) => i['section'] == 'strategy').map((i) => '${i['body']}').join('\n');
      if (!strategy.contains('পরিবার / গৃহিণী')) throw TestFailure('the chosen audience is not in the strategy');
    });
    await f.step('the plan on screen: the post with ৳৩৫০ in Bangla digits; facts = the real sales', () async {
      await f.waitFor(find.byType(MktEngineScreen), what: 'plan screen');
      await f.scrollToBuilt(_sees(_price), what: 'a post with $_price');
      await f.shot('mk-plan-post');
      final facts = ((await _mkt(f, api))['plan'] as Map)['facts'] as List;
      final sales = facts.cast<Map>().firstWhere((x) => x['key'] == 'sales_90d', orElse: () => const {});
      if ('${sales['value']}'.isEmpty || !RegExp('[০-৯]').hasMatch('${sales['value']}')) {
        throw TestFailure('sales fact not in Bangla digits: $facts');
      }
      final ft = find.text(_bn.mktFactsTitle);
      await f.scrollToBuilt(ft, what: 'facts panel');
      await f.tap(ft.first, settleSeconds: 1.5);
      await f.scrollToBuilt(_sees('${sales['value']}'), what: 'the real sales number');
      await f.shot('mk-facts');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

  // ------------------------------------------------------------ mk2
  realityFlow('mk2_polish_guard_refund_once', 'Marketing engine',
      'AI polish: adds ২০% ছাড় -> refused, no credit; adds ফ্রি ডেলিভারি -> refused, no credit; cut -> refused, no credit; clean rewrite keeps ৳৩৫০ -> exactly 1 credit; approve',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await _ensurePlan(f, api);
    final own = '$_rice এখন $_price — মিরপুর ১০-এ আমাদের দোকানে ($_tag)';
    await f.step('edit post 1 in the app: the owner\'s own Bangla words with the price', () async {
      await _setBody(f, api, 'post1', own);
      await _openMkt(f);
      await f.scrollToBuilt(_card('post1'), what: 'post 1');
      await _tapIn(f, 'post1', find.byTooltip(_bn.mktEdit), 'edit');
      final tf = find.byType(TextField);
      await f.waitFor(tf, what: 'edit sheet');
      await f.tester.enterText(tf.last, '$own TRAP-CI');
      await f.pumpFor(const Duration(milliseconds: 400));
      await f.tap(find.text(_bn.mktSave).hitTestable(), settleSeconds: 3);
      if ((await _item(f, api, 'post1'))['body'] != '$own TRAP-CI') throw TestFailure('edit not saved');
    });
    await f.step('the fake ADDS "২০% ছাড়" -> refused in Bangla, no credit, text unchanged', () async {
      final before = await _balance(f, api);
      await _polishUi(f, 'post1');
      await f.waitFor(_sees('ক্রেডিট কাটা হয়নি'), seconds: 20, what: 'refusal "no credits were used"');
      f.expectVisible(_sees('দাম বা সংখ্যা'), 'names the changed number');
      await f.shot('mk-polish-number-refused');
      if (await _balance(f, api) != before) throw TestFailure('a refused polish was charged');
      if ((await _item(f, api, 'post1'))['body'] != '$own TRAP-CI') throw TestFailure('text changed');
    });
    await f.step('the fake ADDS "ফ্রি ডেলিভারি" (no number) -> refused, no credit', () async {
      await _setBody(f, api, 'post1', '$own TRAP2-CI');
      await _openMkt(f);
      final before = await _balance(f, api);
      await _polishUi(f, 'post1');
      await f.waitFor(_sees('অফার যোগ করছিল'), seconds: 20, what: 'refusal "added an offer"');
      await f.shot('mk-polish-offer-refused');
      if (await _balance(f, api) != before) throw TestFailure('an invented-offer polish was charged');
    });
    await f.step('a CUT reply -> refused, no credit', () async {
      await _setBody(f, api, 'post1', '$own CUT-CI');
      await _openMkt(f);
      final before = await _balance(f, api);
      await _polishUi(f, 'post1');
      await f.waitFor(_sees('কেটে গেছে'), seconds: 20, what: 'cut reply message');
      if (await _balance(f, api) != before) throw TestFailure('a cut polish was charged');
      if ((await _item(f, api, 'post1'))['body'] != '$own CUT-CI') throw TestFailure('cut text was used');
    });
    await f.step('clean rewrite keeps ৳৩৫০ -> exactly 1 credit -> approve', () async {
      await _setBody(f, api, 'post1', own);
      await _openMkt(f);
      final before = await _balance(f, api);
      await _polishUi(f, 'post1');
      await f.waitFor(find.text(_bn.mktPolished), seconds: 20, what: '"rewritten" message');
      final it = await _item(f, api, 'post1');
      final body = '${it['body']}';
      if (!body.contains(_price) || !body.contains(_rice) || it['polished'] != true || it['status'] != 'draft') {
        throw TestFailure('polished item: $it');
      }
      final after = await _balance(f, api);
      if (after != before - 1) throw TestFailure('polish charged ${before - after}, expected 1');
      await f.pumpFor(const Duration(seconds: 1));
      await _snackGone(f);
      await f.scrollToBuilt(_card('post1'), what: 'the polished post');
      await f.shot('mk-polished');
      await _tapIn(f, 'post1', find.text(_bn.mktApprove), 'approve');
      await f.eventually('approved on the server',
          () async => (await _itemRaw(api, 'post1'))['status'] == 'approved');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

  // ------------------------------------------------------------ mk3
  realityFlow('mk3_share_schedule_stats_bn', 'Marketing engine',
      'Share -> the share sheet gets the post + tracked code; schedule -> reminder at the best hour (server); weekly stats = the server\'s real numbers, no invented best post',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await _ensurePlan(f, api);
    final phone = _Phone(f.tester)..install();
    try {
      await f.step('share post 1 -> the target app gets the text + its tracked code', () async {
        await _openMkt(f);
        await _tapIn(f, 'post1', find.byTooltip(_bn.mktShare), 'share');
        await f.eventually('the share sheet got the post', () async => phone.shared.isNotEmpty, seconds: 15);
        final text = '${phone.shared.last['text']}';
        if (!text.contains(_price) || !RegExp(r'কোড P[A-Z0-9]{4}').hasMatch(text)) {
          throw TestFailure('shared text: $text');
        }
        final clip = await f.net(() => Clipboard.getData('text/plain'));
        if (!'${clip?.text}'.contains(_price)) throw TestFailure('clipboard: ${clip?.text}');
        await f.shot('mk-shared');
      });
      await f.step('schedule: "remind me at the best time" -> a reminder on the server, Bangla time', () async {
        await _snackGone(f);
        await _tapIn(f, 'post1', find.byKey(const ValueKey('gbz-remind-post1')), 'remind');
        await f.waitFor(_sees('মনে করিয়ে দেব'), seconds: 15, what: 'reminder confirmation');
        f.expectVisible(_sees('রাত ৮টা'), 'the best hour in Bangla (default evening: too few chats)');
        await f.shot('mk-reminder');
        final list = await f.net(() => api.listItems('reminders'));
        if (!list.any((r) => '${r['title']}'.startsWith('পোস্ট দিন:') &&
            '${r['notes']}'.contains(_price))) {
          throw TestFailure('no prochar reminder with the post text: $list');
        }
      });
      await f.step('stats: the weekly report shows the server\'s numbers, no invented best post', () async {
        final p = await f.net(() => api.getJson('/bizai/prochar'));
        final weekly = (p['weekly'] as Map).cast<String, dynamic>();
        if ((p['attribution'] as Map)['best'] != null) throw TestFailure('a best post with no orders: $p');
        await f.pushScreen(const WeeklyReportScreen(), settleSeconds: 5);
        final first = '${(weekly['lines'] as List).first}';
        await f.waitFor(_sees(first), seconds: 15, what: 'the first line "$first"');
        if (_sees('সেরা পোস্ট').evaluate().isNotEmpty) throw TestFailure('a best post is shown');
        await f.shot('mk-weekly');
      });
    } finally {
      phone.remove();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ mk4
  realityFlow('mk4_followup_optout_charged_once', 'Marketing engine',
      'Thank-you follow-up approved + switched on -> the real retention job (11:30 Dhaka): B gets it, E (said STOP) gets nothing; in-app send takes 0 credits as priced; second run sends nothing',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await _ensurePlan(f, api);
    final b = await f.h.backend(userB: true);
    final bId = await _uid(f, b);
    final eId = await _uid(f, await _person(f, _phoneE));
    final fu = await _item(f, api, 'fu_thanks_review');
    await f.step('ফলো-আপ ও বিক্রি -> thank-you follow-up -> approve -> switch on', () async {
      await _openMkt(f);
      final chip = find.text(_bn.mktSecConversion);
      await f.scrollToBuilt(chip, what: 'conversion chip');
      await f.tap(chip.first, settleSeconds: 2);
      if (fu['status'] != 'approved') await _tapIn(f, 'fu_thanks_review', find.text(_bn.mktApprove), 'approve');
      await _tapIn(f, 'fu_thanks_review', find.text(_bn.mktFollowActivate), 'switch on', settle: 4);
      // the screen reloads from the top: scroll back to the follow-up card
      await f.scrollToBuilt(
          find.descendant(of: _card('fu_thanks_review'), matching: _sees(_bn.mktFollowOn.substring(0, 10))),
          seconds: 20, what: '"on" note');
      await f.shot('mk-followup-on');
    });
    final before = await _balance(f, api);
    late double since;
    await f.step('the real retention job at 11:30 Dhaka: B gets it, E (STOP) gets nothing', () async {
      final now = DateTime.now().toUtc().add(const Duration(hours: 6));
      var target = DateTime.utc(now.year, now.month, now.day, 11, 30);
      if (!target.isAfter(now)) target = target.add(const Duration(days: 1));
      final adv = target.difference(now).inMinutes + 1;
      final out = await f.net(() => api.getJson('/ci-e2e/outbox?kind=push'));
      since = (out['now'] as num).toDouble();
      final r = await f.net(() => api.postJson('/ci-e2e/tick', {'job': 'retention_run', 'advance_min': adv}));
      f.note('tick: ${r['fake_now']} ${r['output']}');
      var rows = <Map>[];
      await f.eventually('the follow-up push to B (outbox)', () async {
        rows = ((await api.getJson('/ci-e2e/outbox?kind=push&since=$since'))['rows'] as List).cast<Map>();
        return rows.any((x) => x['user_id'] == bId);
      }, seconds: 20);
      await f.pumpFor(const Duration(seconds: 3));
      rows = ((await f.net(() => api.getJson('/ci-e2e/outbox?kind=push&since=$since')))['rows'] as List)
          .cast<Map>();
      final toB = rows.where((x) => x['user_id'] == bId).toList();
      final toE = rows.where((x) => x['user_id'] == eId).toList();
      if (toB.length != 1 || '${toB.single['title_bn']}'.isEmpty) throw TestFailure('to B: $toB (all: $rows)');
      if (toE.isNotEmpty) throw TestFailure('PRIVACY: E said STOP but got $toE');
    });
    await f.step('free in-app send (0 credits, as priced); a second run sends nothing more', () async {
      // in-app follow-ups are FREE (pricing row retention_in_app = 0 credits):
      // nothing may be taken for the send, nor for the second run
      final mid = await _balance(f, api);
      if (mid != before) throw TestFailure('an in-app follow-up took credits ($before -> $mid)');
      await f.net(() => api.postJson('/ci-e2e/tick', {'job': 'retention_run', 'advance_min': 0}));
      final now = DateTime.now().toUtc().add(const Duration(hours: 6));
      var target = DateTime.utc(now.year, now.month, now.day, 12, 0);
      if (!target.isAfter(now)) target = target.add(const Duration(days: 1));
      await f.net(() => api.postJson('/ci-e2e/tick',
          {'job': 'retention_run', 'advance_min': target.difference(now).inMinutes + 1}));
      final rows = ((await f.net(() => api.getJson('/ci-e2e/outbox?kind=push&since=$since')))['rows'] as List)
          .cast<Map>();
      if (rows.where((x) => x['user_id'] == bId).length != 1) throw TestFailure('B got it twice: $rows');
      if (await _balance(f, api) != mid) throw TestFailure('charged again on the second run');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ mk5
  realityFlow('mk5_offline_bn200', 'Marketing engine',
      'Polish with no network -> honest Bangla "no internet, no credit"; opened offline -> error + Try again; Bangla 200% plan + questionnaire',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await _ensurePlan(f, api);
    await f.step('no network -> AI polish -> honest Bangla message, no credit', () async {
      await _openMkt(f);
      await f.scrollToBuilt(_card('post2'), what: 'post 2');
      final before = await _balance(f, api);
      await _net(f, 'block');
      await _polishUi(f, 'post2');
      await f.waitFor(find.text(_bn.mktOffline), seconds: 40, what: 'offline message');
      await f.shot('mk-polish-offline');
      await _net(f, 'unblock');
      if (await _balance(f, api) != before) throw TestFailure('charged while offline');
    });
    await f.step('opened with NO network -> honest error + Try again', () async {
      await f.backToHome();
      await _net(f, 'block');
      await _openMkt(f);
      await f.waitFor(find.text(_bn.mktRetry).hitTestable(), seconds: 40, what: 'Try again');
      await f.shot('mk-open-offline');
      await _net(f, 'unblock');
      await f.tap(find.text(_bn.mktRetry).hitTestable(), settleSeconds: 5);
      await f.waitFor(find.text(_bn.mktRebuild), seconds: 20, what: 'the plan after Try again');
    });
    await f.step('Bangla at 200% text: plan + questionnaire', () async {
      await f.backToHome();
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      try {
        await f.pumpFor(const Duration(seconds: 1));
        await _openMkt(f);
        await f.waitFor(find.text(_bn.mktRebuild), seconds: 20, what: 'plan at 200%');
        await f.shot('mk-200-plan');
        await f.scrollToBuilt(_sees(_price), what: 'a post at 200%');
        await f.shot('mk-200-post');
        _noLayoutError(f, 'plan');
        await f.tap(find.byTooltip(_bn.mktEditAnswers).first, settleSeconds: 3);
        await f.waitFor(find.byType(MktQuestionnaireScreen), what: 'questionnaire at 200%');
        await f.shot('mk-200-questions');
        _noLayoutError(f, 'questionnaire');
      } finally {
        f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      }
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ============================================================ MARKET
  Future<void> openMarket(RFlow f, {int tab = 0}) async {
    await f.backToHome();
    await f.pushScreen(MarketScreen(initialTab: tab), settleSeconds: 4);
    await f.waitFor(find.byType(MarketScreen), what: 'Assisto মার্কেট');
  }

  Future<int?> myNeedId(RFlow f, ApiClient api, String title) async {
    final ov = await f.net(() => api.getJson('/market'));
    for (final n in (ov['needs'] as List).cast<Map>()) {
      if (n['title'] == title) return (n['id'] as num).toInt();
    }
    return null;
  }

  final needTitle = 'মিনিকেট চাল $_tag';

  /// mm1 makes the group-buy need + B's bid; this keeps mm2/mm3 runnable alone.
  Future<int> ensureNeed(RFlow f, ApiClient api) async {
    var id = await myNeedId(f, api, needTitle);
    if (id == null) {
      final r = await f.net(() => api.postJson('/market/needs', {
            'category': 'grocery', 'title': needTitle, 'quantity': 4, 'unit': 'kg', 'area': 'badda',
            'deadline_hours': 72, 'budget_max': 1000, 'group_open': true,
          }));
      id = ((r['need'] as Map)['id'] as num).toInt();
    }
    final b = await f.h.backend(userB: true);
    final n = await f.net(() => b.getJson('/market/needs/$id'));
    if ((n['need'] as Map)['my_bid'] == null) {
      await f.net(() => b.postJson('/market/needs/$id/bid',
          {'unit_price': 300, 'delivery_hours': 24, 'bulk_unit_price': 250, 'bulk_min_qty': 10}));
    }
    return id;
  }

  // ------------------------------------------------------------ mm1
  realityFlow('mm1_need_bn_digits_seller_blind', 'Assisto Market',
      'Need via the form in Bangla digits (৪ কেজি, budget ৳১০০০, group-buy) -> server row; seller B sees it WITHOUT A\'s name/phone; B bids ৳৩০০ (৳২৫০ from ১০)',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await f.step('Market -> চাহিদা দিন -> the form in Bangla digits', () async {
      await openMarket(f);
      final post = find.text(_bn.amkPostNeed).hitTestable();
      await f.waitFor(post, seconds: 15, what: '"post a need"');
      await f.tap(post.first, settleSeconds: 3);
      await f.waitFor(find.byType(MarketNeedForm), what: 'need form');
      await f.tap(find.byKey(const Key('amk-f-cat')), settleSeconds: 1.5);
      await f.tap(find.text('মুদি ও খাবার').last, settleSeconds: 1.5);
      await f.tester.enterText(find.byKey(const Key('amk-f-title')), needTitle);
      await f.tester.enterText(find.byKey(const Key('amk-f-desc')), 'চিকন চাল, বস্তা নয় — খোলা');
      await f.tester.enterText(find.byKey(const Key('amk-f-qty')), '৪');
      await f.pumpFor(const Duration(milliseconds: 400));
      await f.tap(find.byKey(const Key('amk-f-unit')), settleSeconds: 1.5);
      await f.tap(find.text('কেজি').last, settleSeconds: 1.5);
      await f.tester.ensureVisible(find.byKey(const Key('amk-f-area')));
      await f.tap(find.byKey(const Key('amk-f-area')), settleSeconds: 1.5);
      await f.tap(find.text('বাড্ডা').last, settleSeconds: 1.5);
      await f.tester.ensureVisible(find.byKey(const Key('amk-f-bmax')));
      await f.tester.enterText(find.byKey(const Key('amk-f-bmax')), '১০০০');
      await f.pumpFor(const Duration(milliseconds: 400));
      final g = find.byKey(const Key('amk-f-group'));
      await f.tester.ensureVisible(g);
      await f.tap(g, settleSeconds: 1);
      await f.shot('mm-form');
      final send = find.byKey(const Key('amk-f-submit'));
      await f.tester.ensureVisible(send);
      await f.tap(send, settleSeconds: 4);
      await f.waitFor(find.byType(MarketNeedScreen), seconds: 20, what: 'the posted need');
    });
    late int id;
    await f.step('server row: 4 kg, budget ৳1000 (100000 poisha), group-buy on; screen in Bangla digits', () async {
      id = (await myNeedId(f, api, needTitle)) ?? (throw TestFailure('need not on the server'));
      final n = ((await f.net(() => api.getJson('/market/needs/$id')))['need'] as Map);
      if (n['quantity'] != 4 || n['unit'] != 'kg' || n['budget_max'] != 100000 || n['group_open'] != true) {
        throw TestFailure('need on the server: $n');
      }
      f.expectVisible(_sees('৪'), 'quantity in Bangla digits');
      f.expectVisible(_sees('৳১,০০০'), 'budget in Bangla digits');
      await f.shot('mm-need');
    });
    await f.step('seller B sees the need with NO buyer name or phone; bids ৳৩০০ (৳২৫০ from ১০)', () async {
      final b = await f.h.backend(userB: true);
      final feed = await f.net(() => b.getJson('/market/sell'));
      final raw = '$feed';
      if (!raw.contains(needTitle)) throw TestFailure('B (approved grocery seller) does not see the need');
      final detail = '${await f.net(() => b.getJson('/market/needs/$id'))}';
      final aName = await _nameOf(f, api);
      for (final secret in [Seed.phoneA, '1700000001', if (aName.isNotEmpty) aName]) {
        if (detail.contains(secret) || raw.contains(secret)) throw TestFailure('PRIVACY: seller sees "$secret"');
      }
      await f.net(() => b.postJson('/market/needs/$id/bid',
          {'unit_price': 300, 'delivery_hours': 24, 'bulk_unit_price': 250, 'bulk_min_qty': 10}));
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ mm2
  realityFlow('mm2_group_target_bulk_accept_cod', 'Assisto Market',
      'Ranking "৬ more unlock ৳২৫০"; E joins ৬ -> bulk price on; accept (sheet says seller sees my number) -> COD deals at ৳২৫০ for A and E; E\'s number NOT in B\'s order',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final id = await ensureNeed(f, api);
    await f.step('A opens the need: B\'s offer ranked, "৬ more units unlock ৳২৫০"', () async {
      await f.pushScreen(MarketNeedScreen(source: _src(f), needId: id), settleSeconds: 4);
      final need = find.byWidgetPredicate((w) => w.key is ValueKey && '${(w.key as ValueKey).value}'.startsWith('amk-bulk-need-'));
      await f.scrollToBuilt(need, what: 'the "more units unlock" line');
      f.expectVisible(_sees('আর ৬ একক'), '"৬ more" in Bangla digits');
      f.expectVisible(_sees('৳২৫০'), 'the bulk price');
      await f.shot('mm-rank-before');
    });
    await f.step('E joins with ৬ -> the pool reaches ১০ -> group price on, total ৳১,০০০ for A', () async {
      final e = await _person(f, _phoneE);
      await f.net(() => e.postJson('/market/needs/$id/join', {'quantity': 6}));
      await f.backToHome();
      await f.pushScreen(MarketNeedScreen(source: _src(f), needId: id), settleSeconds: 4);
      final on = find.byWidgetPredicate((w) => w.key is ValueKey && '${(w.key as ValueKey).value}'.startsWith('amk-bulk-on-'));
      await f.scrollToBuilt(on, what: 'the "group price on" line');
      f.expectVisible(_sees('৳৩০০-এর বদলে'), 'instead of ৳৩০০');
      f.expectVisible(_sees('৳১,০০০'), 'A\'s total at the group price (4 x ৳২৫০)');
      await f.shot('mm-rank-bulk-on');
    });
    await f.step('accept: the sheet says the seller will see my number -> COD deal + chat', () async {
      final take = find.text(_bn.amkTakeOffer);
      await f.scrollToBuilt(take, what: 'take this offer');
      await f.tap(take.first, settleSeconds: 2);
      await f.waitFor(find.byKey(const Key('amk-accept-sheet')), what: 'accept sheet');
      f.expectVisible(_sees('ফোন নম্বর দেখবেন'), 'the sheet tells me the seller sees my number');
      await f.shot('mm-accept-sheet');
      await f.tap(find.byKey(const Key('amk-accept-yes')), settleSeconds: 6);
      await f.backToHome();
    });
    await f.step('server: deals for A (4) and E (6) at ৳250 each; E\'s number not in B\'s orders', () async {
      final deals = ((await f.net(() => api.getJson('/market/deals')))['deals'] as List).cast<Map>();
      final mine = deals.firstWhere((d) => d['need_id'] == id, orElse: () => const {});
      if (mine['unit_price'] != 25000 || mine['total'] != 100000 || mine['payment'] != 'cod' ||
          mine['status'] != 'confirmed') {
        throw TestFailure('A\'s deal: $mine');
      }
      final e = await _person(f, _phoneE);
      final eDeals = ((await f.net(() => e.getJson('/market/deals')))['deals'] as List).cast<Map>();
      final ed = eDeals.firstWhere((d) => d['need_id'] == id, orElse: () => const {});
      if (ed['unit_price'] != 25000 || ed['quantity'] != 6) throw TestFailure('E\'s deal: $ed');
      final b = await f.h.backend(userB: true);
      final orders = ((await f.net(() => b.getJson('/business/orders')))['orders'] as List).cast<Map>();
      final eUser = await f.net(() => e.getJson('/me'));
      final eName = '${eUser['name'] ?? (eUser['user'] as Map?)?['name']}';
      final eo = orders.firstWhere((o) => o['customer_name'] == eName, orElse: () => const {});
      final aName = await _nameOf(f, api);
      final ao = orders.firstWhere((o) => o['customer_name'] == aName, orElse: () => const {});
      if (eo.isEmpty || ao.isEmpty) throw TestFailure('B\'s orders: $orders');
      final eDetail = await f.net(() => b.getJson('/business/orders/${eo['id']}'));
      final aDetail = await f.net(() => b.getJson('/business/orders/${ao['id']}'));
      if ('${eDetail['customer_phone']}'.isNotEmpty) throw TestFailure('PRIVACY: joiner E\'s number given: $eDetail');
      if ('${aDetail['customer_phone']}'.isEmpty) throw TestFailure('the poster accepted, the seller has no number');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ mm3
  realityFlow('mm3_cod_status_rate_cancel_report', 'Assisto Market',
      'COD: B delivered -> A sees delivered + B\'s order delivered; A rates ৫; E cancels -> order cancelled; cancel twice / delivered refused; report a need',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final b = await f.h.backend(userB: true);
    final aName = await _nameOf(f, api);
    final deals = ((await f.net(() => api.getJson('/market/deals')))['deals'] as List).cast<Map>();
    final mine = deals.where((d) => d['title'] == needTitle && d['role'] == 'buyer').toList();
    if (mine.isEmpty) throw SkipFlow('mm2 made no deal (see mm2)');
    final dealId = (mine.first['id'] as num).toInt();
    await f.step('Deals tab: COD, confirmed (Bangla)', () async {
      await openMarket(f, tab: 3);
      await f.scrollToBuilt(find.byKey(Key('amk-deal-$dealId')), what: 'the deal card');
      f.expectVisible(find.text(_bn.amkCod), 'cash on delivery badge');
      await f.shot('mm-deal-confirmed');
    });
    await f.step('B marks delivered -> A sees delivered -> rate ৫ -> server; B\'s order delivered', () async {
      final bDeals = ((await f.net(() => b.getJson('/market/deals')))['deals'] as List).cast<Map>();
      final bd = bDeals.firstWhere((d) => d['id'] == dealId);
      await f.net(() => b.postJson('/market/deals/${bd['id']}/act', {'action': 'delivered'}));
      await openMarket(f, tab: 3);
      final rate = find.descendant(of: find.byKey(Key('amk-deal-$dealId')), matching: find.text(_bn.amkRate));
      await f.scrollToBuilt(rate, what: 'rate button');
      await f.tap(rate.first, settleSeconds: 2);
      await f.tap(find.byKey(const Key('amk-star-5')), settleSeconds: 3);
      await f.waitFor(find.text(_bn.amkThanksRating), seconds: 10, what: 'thanks for rating');
      await f.shot('mm-deal-rated');
      final d = ((await f.net(() => api.getJson('/market/deals')))['deals'] as List)
          .cast<Map>().firstWhere((x) => x['id'] == dealId);
      if (d['status'] != 'delivered' || d['rating'] != 5) throw TestFailure('deal: $d');
      final orders = ((await f.net(() => b.getJson('/business/orders')))['orders'] as List).cast<Map>();
      final ao = orders.firstWhere((o) => o['customer_name'] == aName && o['status'] != 'cancelled');
      if (ao['status'] != 'delivered') throw TestFailure('B\'s Business order did not follow: $ao');
      final r = await f.net(() async {
        try {
          await api.postJson('/market/deals/$dealId/act', {'action': 'cancel'});
          return 200;
        } on ApiException catch (e) {
          return e.status ?? 0;
        }
      });
      if (r != 409) throw TestFailure('a delivered deal could be cancelled ($r)');
    });
    await f.step('E cancels his deal -> his order cancelled; cancelling twice is refused', () async {
      final e = await _person(f, _phoneE);
      final ed = ((await f.net(() => e.getJson('/market/deals')))['deals'] as List)
          .cast<Map>().firstWhere((d) => d['title'] == needTitle);
      await f.net(() => e.postJson('/market/deals/${ed['id']}/act', {'action': 'cancel'}));
      final again = await f.net(() async {
        try {
          await e.postJson('/market/deals/${ed['id']}/act', {'action': 'cancel'});
          return 200;
        } on ApiException catch (x) {
          return x.status ?? 0;
        }
      });
      if (again != 409) throw TestFailure('cancel twice: $again');
      final orders = ((await f.net(() => b.getJson('/business/orders')))['orders'] as List).cast<Map>();
      if (!orders.any((o) => o['status'] == 'cancelled' && o['customer_name'] != aName)) {
        throw TestFailure('E\'s order not cancelled: $orders');
      }
    });
    await f.step('report D\'s need (flag) -> "Assisto team will look" -> server accepted', () async {
      final d = await _person(f, _phoneD);
      final r = await f.net(() => d.postJson('/market/needs', {
            'category': 'grocery', 'title': 'সন্দেহজনক অফার $_tag', 'quantity': 1, 'unit': 'piece',
            'area': 'badda', 'deadline_hours': 24,
          }));
      final nid = ((r['need'] as Map)['id'] as num).toInt();
      await f.backToHome();
      await f.pushScreen(MarketNeedScreen(source: _src(f), needId: nid), settleSeconds: 4);
      await f.tap(find.byTooltip(_bn.amkReportBlock).first, settleSeconds: 2);
      await f.tap(find.text(_bn.amkRepSpam).hitTestable(), settleSeconds: 3);
      await f.waitFor(find.text(_bn.amkReported), seconds: 10, what: 'reported');
      await f.shot('mm-reported');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ mm4
  realityFlow('mm4_seller_bid_bn_digits_delivered', 'Assisto Market',
      'A as seller: D\'s need without D\'s name/phone; bid ৯৫০ typed in Bangla digits -> ৳950 on the server; D accepts -> A marks delivered -> A\'s Business order delivered',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    const oil = 'সয়াবিন তেল ৫ লিটার';
    await f.step('বিক্রেতা tab: D\'s need, no buyer name or phone', () async {
      await openMarket(f, tab: 2);
      await f.scrollToBuilt(find.text(oil), what: 'D\'s need in Sell');
      final dName = await _nameOf(f, await _person(f, _phoneD));
      for (final s in [_phoneD, if (dName.isNotEmpty) dName]) {
        if (_sees(s).evaluate().isNotEmpty) throw TestFailure('PRIVACY: "$s" shown to the seller');
      }
      await f.shot('mm-sell-feed');
      await f.tap(find.text(oil).first, settleSeconds: 4);
      await f.waitFor(find.byType(MarketNeedScreen), what: 'need (seller view)');
    });
    late int nid;
    // careermkt (COD only / sealed offers): a note asking for an advance, or
    // carrying a phone number, is refused by the server with a Bangla reason
    // and NO offer is stored; "অগ্রিম লাগবে না" is allowed
    for (final bad in const [
      ['অগ্রিম ২০০ টাকা বিকাশে দিন', 'advance'],
      ['ফোন দিন ০১৭১১ ২২৩৩৪৪', 'phone'],
    ]) {
      await f.step('note "${bad[0]}" -> refused in Bangla (${bad[1]}), no offer on the server', () async {
        await f.tester.enterText(find.byKey(const Key('amk-b-price')), '৯৫০');
        await f.tester.enterText(find.byKey(const Key('amk-b-hours')), '২৪');
        await f.tester.enterText(find.byKey(const Key('amk-b-notes')), bad[0]);
        await f.pumpFor(const Duration(milliseconds: 500));
        final send = find.byKey(const Key('amk-b-send'));
        await f.tester.ensureVisible(send);
        await f.tap(send, settleSeconds: 3);
        final why = bad[1] == 'advance' ? 'শুধু ক্যাশ অন ডেলিভারি' : 'নোটে ফোন নম্বর দেবেন না';
        await f.waitFor(_sees(why), seconds: 15, what: 'the Bangla refusal ($why)');
        await f.shot('mm-bid-refused-${bad[1]}');
        final sell = ((await f.net(() => api.getJson('/market/sell')))['needs'] as List).cast<Map>();
        final n = sell.firstWhere((x) => x['title'] == oil);
        if (n['my_bid'] != null) throw TestFailure('an offer was stored despite the refusal: ${n['my_bid']}');
        await f.pumpFor(const Duration(seconds: 4));      // let the snack bar go
      });
    }
    await f.step('bid ৯৫০ per litre, ২৪ hours typed in Bangla digits, note "অগ্রিম লাগবে না" -> ৳950 on the server', () async {
      await f.tester.enterText(find.byKey(const Key('amk-b-price')), '৯৫০');
      await f.tester.enterText(find.byKey(const Key('amk-b-hours')), '২৪');
      await f.tester.enterText(find.byKey(const Key('amk-b-notes')), 'অগ্রিম লাগবে না');
      await f.pumpFor(const Duration(milliseconds: 500));
      await f.shot('mm-bid-form');
      final send = find.byKey(const Key('amk-b-send'));
      await f.tester.ensureVisible(send);
      await f.tap(send, settleSeconds: 4);
      await f.waitFor(find.text(_bn.amkUpdateOffer), seconds: 15, what: 'offer sent (button now "update")');
      final sell = ((await f.net(() => api.getJson('/market/sell')))['needs'] as List).cast<Map>();
      final n = sell.firstWhere((x) => x['title'] == oil);
      nid = (n['id'] as num).toInt();
      final mb = (n['my_bid'] as Map?) ?? const {};
      if (mb['unit_price'] != 95000 || mb['delivery_hours'] != 24 || mb['notes'] != 'অগ্রিম লাগবে না') {
        throw TestFailure('A\'s bid: $mb');
      }
    });
    await f.step('D accepts -> A (seller) sees the COD deal -> marks delivered -> Business order delivered', () async {
      final d = await _person(f, _phoneD);
      final need = (await f.net(() => d.getJson('/market/needs/$nid')))['need'] as Map;
      final bid = ((need['ranking'] as Map)['bids'] as List).cast<Map>().first;
      await f.net(() => d.postJson('/market/needs/$nid/accept', {'bid_id': bid['id']}));
      await openMarket(f, tab: 3);
      final deal = ((await f.net(() => api.getJson('/market/deals')))['deals'] as List)
          .cast<Map>().firstWhere((x) => x['need_id'] == nid);
      final card = find.byKey(Key('amk-deal-${deal['id']}'));
      await f.scrollToBuilt(card, what: 'the seller deal');
      final done = find.descendant(of: card, matching: find.text(_bn.amkDelivered));
      await f.tap(done.first, settleSeconds: 3);
      await f.waitFor(find.text(_bn.amkMarkedDelivered), seconds: 10, what: 'marked delivered');
      await f.shot('mm-seller-delivered');
      final orders = ((await f.net(() => api.getJson('/business/orders')))['orders'] as List).cast<Map>();
      final dName = await _nameOf(f, d);
      if (!orders.any((o) => o['customer_name'] == dName && o['status'] == 'delivered')) {
        throw TestFailure('A\'s Business order did not follow: $orders');
      }
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ mm5
  realityFlow('mm5_offline_bn200', 'Assisto Market',
      'Market opened offline -> honest Bangla error + Try again; need form offline -> error, text kept; Bangla 200% tabs / need / form',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    await f.step('opened with NO network -> "ইন্টারনেট নেই" + Try again -> online', () async {
      await f.backToHome();
      await _net(f, 'block');
      await f.pushScreen(const MarketScreen(), settleSeconds: 4);
      await f.waitFor(find.text(_bn.amkOffline), seconds: 40, what: 'offline message');
      await f.shot('mm-open-offline');
      await _net(f, 'unblock');
      await f.tap(find.text(_bn.amkRetry).hitTestable(), settleSeconds: 5);
      await f.waitFor(find.text(_bn.amkTabDeals), seconds: 20, what: 'Market after Try again');
    });
    await f.step('need form with NO network -> honest error, the text stays', () async {
      await f.tap(find.text(_bn.amkPostNeed).hitTestable().first, settleSeconds: 3);
      await f.waitFor(find.byType(MarketNeedForm), what: 'form');
      await f.tap(find.byKey(const Key('amk-f-cat')), settleSeconds: 1.5);
      await f.tap(find.text('মুদি ও খাবার').last, settleSeconds: 1.5);
      await f.tester.enterText(find.byKey(const Key('amk-f-title')), 'ডিম ৩০টি $_tag');
      await f.tester.ensureVisible(find.byKey(const Key('amk-f-area')));
      await f.tap(find.byKey(const Key('amk-f-area')), settleSeconds: 1.5);
      await f.tap(find.text('বাড্ডা').last, settleSeconds: 1.5);
      final send = find.byKey(const Key('amk-f-submit'));
      await f.scrollToBuilt(send, what: 'post button');
      await f.tester.ensureVisible(send);
      await _net(f, 'block');
      await f.tap(send, settleSeconds: 4);
      await f.waitFor(find.byKey(const Key('amk-f-error')), seconds: 40, what: 'form error');
      f.expectVisible(find.text(_bn.amkOffline), 'honest "no internet"');
      final typed = _sees('ডিম ৩০টি $_tag');
      for (var i = 0; i < 12 && typed.evaluate().isEmpty; i++) {
        await f.tester.drag(find.byKey(const Key('amk-form')), const Offset(0, 400), warnIfMissed: false);
        await f.tester.pump(const Duration(milliseconds: 350));
      }
      f.expectVisible(typed, 'the typed text stays');
      await f.shot('mm-form-offline');
      await _net(f, 'unblock');
    });
    await f.step('Bangla at 200% text: tabs, a need, the form', () async {
      await f.backToHome();
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      try {
        await f.pumpFor(const Duration(seconds: 1));
        for (final tab in [0, 1, 2, 3]) {
          await f.backToHome();
          await f.pushScreen(MarketScreen(initialTab: tab), settleSeconds: 4);
          await f.shot('mm-200-tab$tab');
          _noLayoutError(f, 'tab $tab');
        }
        await f.tap(find.byKey(const Key('amk-guide-btn')).first, settleSeconds: 2);
        await f.shot('mm-200-guide');
        _noLayoutError(f, 'guide');
      } finally {
        f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      }
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));
  // ============================================================ mock08-20
  // mk6: Prochar offer codes (mockup 08_prochar_offer_code)
  realityFlow('mk6_offer_code_post_attribution_bn', 'Marketing engine',
      'Offer code made in Bangla on the phone (৳৫০ off over ৳৩০০, once per customer) + a WhatsApp post variant; till sales: one with the code, one with the WhatsApp code, one without; the same customer again refused; the screen shows the ledger numbers per post in Bangla digits (no guesses)',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    // unique per run (codes are unique per shop; a retried flow makes a new one)
    final code = 'SH$_tag';
    await f.step('marketing engine -> অফার কোড -> new code form in Bangla', () async {
      await _ensurePlan(f, api);
      await _openMkt(f);
      final entry = find.byKey(const Key('mkt-offer-codes'));
      await f.scrollToBuilt(entry, what: 'the offer codes button');
      await f.tester.ensureVisible(entry);
      await f.tap(entry, settleSeconds: 4);
      await f.waitFor(find.byType(OfferCodesScreen), what: 'offer codes screen');
      await f.waitFor(find.byKey(const Key('ofc-new')), seconds: 20, what: 'new code button');
      await f.shot('ofc-start');
      await f.tap(find.byKey(const Key('ofc-new')), settleSeconds: 2);
      await f.waitFor(find.byKey(const Key('ofc-form')), what: 'form');
      await f.tester.enterText(find.byKey(const Key('ofc-f-code')), code);
      await f.tester.enterText(find.byKey(const Key('ofc-f-amount')), '৫০');
      await f.tester.enterText(find.byKey(const Key('ofc-f-min')), '৩০০');
      await f.pumpFor(const Duration(milliseconds: 400));
      final fb = find.byKey(const ValueKey('ofc-f-ch-facebook'));
      await f.tester.ensureVisible(fb);
      await f.tap(fb, settleSeconds: 0.6);
      await f.tester.enterText(find.byKey(const Key('ofc-f-title')), 'শীতের চাদর — নতুন স্টক');
      await f.pumpFor(const Duration(milliseconds: 400));
      await f.shot('ofc-form');
      final save = find.byKey(const Key('ofc-f-save'));
      await f.tester.ensureVisible(save);
      await f.tap(save, settleSeconds: 4);
      await f.waitFor(find.byKey(const Key('ofc-results')), seconds: 20, what: 'the code card');
    });
    late int rootId;
    await f.step('server row: the code, ৳50 off (5000 poisha) over ৳300, once per customer; Bangla terms', () async {
      final codes = ((await f.net(() => api.getJson('/bizai/offers')))['codes'] as List).cast<Map>();
      final c = codes.firstWhere((x) => x['code'] == code, orElse: () => const {});
      if (c['amount'] != 5000 || c['min_order'] != 30000 || c['once_per_customer'] != true || c['status'] != 'live') {
        throw TestFailure('offer code on the server: $c');
      }
      rootId = (c['id'] as num).toInt();
      f.expectVisible(_sees('৳৫০ ছাড়'), 'terms in Bangla digits');
      f.expectVisible(_sees('একজন একবার'), 'once per customer');
    });
    await f.step('add the WhatsApp status post -> <code>-WA on the server', () async {
      final add = find.byKey(const Key('ofc-add-post'));
      await f.scrollToBuilt(add, what: 'add a post');
      await f.tester.ensureVisible(add);
      await f.tap(add, settleSeconds: 2);
      await f.waitFor(find.byKey(const Key('ofc-post-form')), what: 'post form');
      await f.tap(find.byKey(const ValueKey('ofc-p-ch-whatsapp')), settleSeconds: 0.6);
      final save = find.byKey(const Key('ofc-p-save'));
      await f.tester.ensureVisible(save);
      await f.tap(save, settleSeconds: 4);
      await f.waitFor(_sees('$code-WA'), seconds: 15, what: 'the WhatsApp code row');
      final d = (await f.net(() => api.getJson('/bizai/offers/$rootId')))['code'] as Map;
      final codes = [for (final s in (d['sources'] as List)) (s as Map)['code']];
      if (!codes.contains('$code-WA')) throw TestFailure('variant not on the server: $codes');
    });
    await f.step('till: the code (customer B), the WhatsApp code (customer E), one sale without a code; B again refused', () async {
      final pr = await f.net(() => api.getJson('/business/products'));
      final products = ((pr['products'] ?? pr['results']) as List).cast<Map>();
      final rice = products.firstWhere((p) => p['name'] == _rice);
      Future<({Map<String, dynamic>? ok, ApiException? err})> sell(String code, String phone) async {
        final cart = (await f.net(() => api.postJson('/business/cart/add',
            {'cart': <String, dynamic>{}, 'product': rice['id'], 'qty': 1})))['cart'];
        return _try(
            f,
            () => api.postJson('/business/sales/checkout', {
                  'cart': cart,
                  'payment_method': 'cash',
                  if (code.isNotEmpty) 'offer_code': code,
                  'customer_phone': phone,
                }));
      }

      // the seeded rice has its minimum price = its price: the code would sell
      // below the floor -> refused (never "applied" for ৳0)
      await f.net(() => api.postJson('/business/products/${rice['id']}', {'min_price': '350'}));
      final r0 = await sell(code, '01700000002');
      if (r0.err == null || '${r0.err!.body?['error']}' != 'offer_below_floor') {
        throw TestFailure('below-floor code not refused: ${r0.ok ?? r0.err?.body}');
      }
      await f.net(() => api.postJson('/business/products/${rice['id']}', {'min_price': '250'}));
      final s1 = (await sell(code.toLowerCase(), '01700000002')).ok ?? (throw TestFailure('sale 1 refused'));
      if ((s1['offer'] as Map?)?['discount'] != 5000 || s1['total'] != 30000) throw TestFailure('sale 1: $s1');
      final s2 = (await sell('$code-WA', _phoneE)).ok ?? (throw TestFailure('sale 2 refused'));
      if ((s2['offer'] as Map?)?['code'] != '$code-WA') throw TestFailure('sale 2: $s2');
      final s3 = (await sell('', _phoneD)).ok ?? (throw TestFailure('sale 3 refused'));
      if (s3['offer'] != null) throw TestFailure('sale 3 counted a code: $s3');
      final again = await sell(code, '+8801700000002');
      if (again.err == null) throw TestFailure('the same customer used the code twice');
      if (!'${again.err!.body?['detail'] ?? again.err!.message}'.contains('আগেই')) {
        throw TestFailure('refusal: ${again.err!.body}');
      }
    });
    await f.step('results on the phone: ২টি orders, ৳৬০০ sales, ৳১০০ discount; Facebook ১টি, WhatsApp ১টি', () async {
      final d = (await f.net(() => api.getJson('/bizai/offers/$rootId')))['code'] as Map;
      final r = d['results'] as Map;
      if (r['orders'] != 2 || r['sales'] != 60000 || r['discount'] != 10000) throw TestFailure('results: $r');
      await f.backToHome();
      await f.pushScreen(const OfferCodesScreen(), settleSeconds: 5);
      await f.waitFor(find.byKey(const Key('ofc-results')), seconds: 20, what: 'results');
      f.expectVisible(find.descendant(of: find.byKey(const Key('ofc-results')), matching: _sees('২টি')), '২টি orders');
      f.expectVisible(_sees('৳৬০০'), 'sales ৳৬০০');
      f.expectVisible(_sees('৳১০০'), 'discount ৳১০০');
      await f.scrollToBuilt(find.byKey(ValueKey('ofc-src-$code-WA')), what: 'WhatsApp row');
      f.expectVisible(find.descendant(of: find.byKey(ValueKey('ofc-src-$code-WA')), matching: _sees('১টি')), 'WA ১টি');
      f.expectVisible(_sees('শুধু যে অর্ডারে কোড লেখা হয়েছে'), 'the honest line');
      await f.shot('ofc-results');
    });
    await f.step('Bangla at 200%: the offer code screen', () async {
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      try {
        await f.backToHome();
        await f.pushScreen(const OfferCodesScreen(), settleSeconds: 5);
        await f.shot('ofc-200');
        _noLayoutError(f, 'offer codes');
      } finally {
        f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      }
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // mm6: seller verification + safety line (mockups 08_market_seller_verify, 20)
  realityFlow('mm6_seller_verify_camera_private_safety_bn', 'Assisto Market',
      'Seller A: 4 steps in Bangla; NID both sides + live shop photo (camera only, no gallery button; the server refuses a non-camera upload); bKash number proven by the SMS code (CI fake gateway) -> in review, never "done" without the owner; files never readable by B or D; buyers see no badge yet; the guide shows the safety line (১৬১২১); delete my documents -> gone',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final asked = <bool>[];
    // the phone's own camera hand-off is faked (the emulator has no camera):
    // a made-up JPEG, recorded as camera / gallery
    Future<(List<int>, String)?> picker(bool camera) async {
      asked.add(camera);
      return (<int>[0xFF, 0xD8, 0xFF, 0xE0, ...List.filled(64, camera ? 7 : 9)], camera ? 'cam.jpg' : 'gal.jpg');
    }

    await f.step('বিক্রেতা tab -> বিক্রেতা যাচাই -> 4 steps, nothing sent yet', () async {
      await f.net(() => api.postJson('/market/verify/delete'));
      await openMarket(f, tab: 2);
      final tile = find.byKey(const Key('amk-verify'));
      await f.scrollToBuilt(tile, what: 'seller verification tile');
      await f.shot('svf-tile');
      // the real tile opens the screen; the camera hand-off is swapped below
      await f.backToHome();
      await f.pushScreen(SellerVerifyScreen(picker: picker), settleSeconds: 4);
      await f.waitFor(find.byKey(const Key('svf-next')), seconds: 20, what: 'next-step button');
      f.expectVisible(find.text(_bn.svfSteps), '৪টি ধাপ');
      f.expectVisible(find.text(_bn.svfBadge), 'badge preview');
      f.expectVisible(_sees('৯০ দিন'), '90-day deletion line in Bangla digits');
      await f.shot('svf-start');
    });
    await f.step('NID: front (camera) + back (gallery) -> server: submitted, encrypted', () async {
      await f.tap(find.byKey(const ValueKey('svf-step-nid')), settleSeconds: 2);
      await f.waitFor(find.byKey(const ValueKey('svf-sheet-nid')), what: 'NID sheet');
      await f.tap(find.byKey(const ValueKey('svf-cam-0')), settleSeconds: 0.8);
      await f.tap(find.byKey(const ValueKey('svf-gal-1')), settleSeconds: 0.8);
      await f.shot('svf-nid');
      await f.tap(find.byKey(const Key('svf-send')), settleSeconds: 4);
      final v = await f.net(() => api.getJson('/market/verify'));
      final nid = (v['steps'] as List).cast<Map>().firstWhere((s) => s['step'] == 'nid');
      if (nid['state'] != 'submitted' || nid['has_files'] != true) throw TestFailure('nid: $nid');
      if ('$v'.contains('mktverify') || '$v'.contains('/m/')) throw TestFailure('a file path leaked: $v');
      f.expectVisible(find.text(_bn.svfInReview), 'দেখা হচ্ছে');
    });
    await f.step('shop photo: camera ONLY (no gallery button); the server refuses a non-camera upload', () async {
      await f.tap(find.byKey(const ValueKey('svf-step-shop_photo')), settleSeconds: 2);
      await f.waitFor(find.byKey(const ValueKey('svf-sheet-shop_photo')), what: 'shop photo sheet');
      if (find.byKey(const ValueKey('svf-gal-0')).evaluate().isNotEmpty) throw TestFailure('a gallery button');
      f.expectVisible(_sees('গ্যালারির ছবি নেওয়া হয় না'), 'camera-only line');
      final before = asked.length;
      await f.tap(find.byKey(const ValueKey('svf-cam-0')), settleSeconds: 0.8);
      if (asked.sublist(before).any((c) => !c)) throw TestFailure('the gallery was opened');
      await f.shot('svf-shop');
      await f.tap(find.byKey(const Key('svf-send')), settleSeconds: 4);
      final v = await f.net(() => api.getJson('/market/verify'));
      final s = (v['steps'] as List).cast<Map>().firstWhere((s) => s['step'] == 'shop_photo');
      if (s['state'] != 'submitted') throw TestFailure('shop photo: $s');
      final g = await _try(
          f,
          () => api.postMultipart('/market/verify/shop_photo',
              fields: {'source': 'gallery'}, files: {'file': (<int>[0xFF, 0xD8, 0xFF, 0xE0, 1, 2, 3, 4, 5], 'g.jpg')}));
      if (g.err == null) throw TestFailure('a gallery shop photo was accepted: ${g.ok}');
      if (!'${g.err!.body?['reason']}'.contains('camera_only')) throw TestFailure('refusal: ${g.err!.body}');
    });
    await f.step('bKash number: SMS code (CI fake gateway) -> proven -> "in review", never done by itself', () async {
      await f.tap(find.byKey(const ValueKey('svf-step-wallet')), settleSeconds: 2);
      await f.waitFor(find.byKey(const ValueKey('svf-sheet-wallet')), what: 'wallet sheet');
      await f.tester.enterText(find.byKey(const Key('svf-number')), '০১৭০০০০০০১১');
      await f.pumpFor(const Duration(milliseconds: 400));
      await f.tap(find.byKey(const Key('svf-send-code')), settleSeconds: 4);
      final v0 = await f.net(() => api.getJson('/market/verify'));
      if (v0['sms_ready'] == true) {
        await f.waitFor(find.byKey(const Key('svf-code')), seconds: 15, what: 'code field');
        await f.tester.enterText(find.byKey(const Key('svf-code')), _otpCode);
        await f.pumpFor(const Duration(milliseconds: 400));
        await f.tap(find.byKey(const Key('svf-confirm')), settleSeconds: 4);
        final w = (((await f.net(() => api.getJson('/market/verify')))['steps']) as List)
            .cast<Map>()
            .firstWhere((s) => s['step'] == 'wallet');
        if (w['state'] != 'submitted' || w['proven'] != true || w['last4'] != '0011') throw TestFailure('wallet: $w');
      } else {
        f.note('SMS gateway off on this run: the honest waiting state is checked');
        final w = ((v0['steps']) as List).cast<Map>().firstWhere((s) => s['step'] == 'wallet');
        if (w['state'] != 'pending_sms') throw TestFailure('wallet: $w');
        f.expectVisible(find.text(_bn.svfWaitSms), 'SMS-এর অপেক্ষায়');
      }
      final v = await f.net(() => api.getJson('/market/verify'));
      if (v['verified'] == true) throw TestFailure('verified without the owner');
      if (find.text(_bn.svfDone).evaluate().isNotEmpty) throw TestFailure('a step shows done without the owner');
      await f.shot('svf-wallet');
    });
    await f.step('privacy: B and D never see A\'s documents or number; buyers see no badge yet', () async {
      final b = await f.h.backend(userB: true);
      final bv = await f.net(() => b.getJson('/market/verify'));
      if ((bv['steps'] as List).any((s) => (s as Map)['state'] != 'none')) throw TestFailure('B sees: $bv');
      final d = await _person(f, _phoneD);
      final dv = await _try(f, () => d.getJson('/market/verify'));
      if (dv.err == null) throw TestFailure('D (not a seller) got verification data: ${dv.ok}');
      if (dv.err!.status != 403) throw TestFailure('D: ${dv.err!.status} ${dv.err!.body}');
      // D's need with A's offer (mm4 made one) never carries the badge yet
      final needs = ((await f.net(() => api.getJson('/market/sell')))['needs'] as List).cast<Map>();
      for (final n in needs.where((n) => n['my_bid'] != null)) {
        final r = await _try(f, () => d.getJson('/market/needs/${n['id']}'));
        final nd = r.ok;
        if (nd == null) continue; // not D's need
        final bids = ((((nd['need'] as Map?)?['ranking'] as Map?)?['bids'] as List?) ?? const []).cast<Map>();
        if (bids.any((b) => b['verified'] == true) || '$nd'.contains('0011')) {
          throw TestFailure('need ${n['id']}: $nd');
        }
      }
    });
    await f.step('Market guide: the safety line in Bangla (১৬১২১)', () async {
      await openMarket(f);
      await f.tap(find.byKey(const Key('amk-guide-btn')).first, settleSeconds: 2);
      await f.waitFor(find.byKey(const Key('amk-guide-safety')), what: 'safety line');
      f.expectVisible(_sees('১৬১২১'), 'consumer rights hotline');
      f.expectVisible(_sees('bKash বা Nagad-এ আগে টাকা পাঠাবেন না'), 'no advance line');
      await f.shot('amk-guide-safety');
    });
    await f.step('delete my documents -> everything gone on the server', () async {
      await f.backToHome();
      await f.pushScreen(SellerVerifyScreen(picker: picker), settleSeconds: 4);
      final del = find.byKey(const Key('svf-delete'));
      await f.scrollToBuilt(del, what: 'delete button');
      await f.tester.ensureVisible(del);
      await f.tap(del, settleSeconds: 2);
      await f.tap(find.byKey(const Key('svf-delete-yes')), settleSeconds: 4);
      final v = await f.net(() => api.getJson('/market/verify'));
      if ((v['steps'] as List).any((s) => (s as Map)['state'] != 'none')) throw TestFailure('left: $v');
      await f.shot('svf-deleted');
    });
    await f.step('Bangla at 200%: verification screen + guide', () async {
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      try {
        await f.backToHome();
        await f.pushScreen(SellerVerifyScreen(picker: picker), settleSeconds: 4);
        await f.shot('svf-200');
        _noLayoutError(f, 'seller verification');
      } finally {
        f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      }
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

}

/// The Market screens' own server seam (the same the app builds).
MarketSource _src(RFlow f) => ApiMarketSource(f.app.api);
