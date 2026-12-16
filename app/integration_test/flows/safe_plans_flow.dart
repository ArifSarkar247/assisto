// e2e-49-31 (board row 49: safety plan, map cost, two guardians) — emulator
// E2E proof. Run by e2e.yml with group=start+safeplans (settings_e2eproof +
// the seed_safe_faith seed: `safe_plans` allow-listed for demo user A; E
// "Reality Dipu" is A's child who accepted A's school mode). Everything is
// the REAL app against the REAL server code; B (the second phone) acts
// through its own API session, like every two-account flow here.
//
//   sp1  Safety plans page: server numbers on screen (plan, requests left,
//        "safety is always free"); buying closed = honest line, never a
//        wrong price; backend unreachable -> honest error + Try again ->
//        back online -> the page loads (no dead end)
//   sp2  Credits: a real "Request Location" to B spends 3 of the 3 free
//        requests (server + page agree); the next one opens the
//        "requests used up" sheet (never charged, never sent) whose button
//        opens Safety plans; SOS at 0 requests still reaches B (always free)
//   sp3  Two guardians: A invites a second guardian for E -> code on screen
//        -> B joins with it -> A approves on the Guardians page -> B is a
//        guardian (server) and "Also looking after" shows B; a third
//        guardian is refused with the honest limit line (free = 2);
//        A removes B again (everyone told)
//   sp4  rows-31-49-43, in Bangla: B approved as E's second guardian -> E
//        (the child's own phone, its own session) presses SOS -> BOTH
//        guardians get it with E's name (server), then the all-clear; E's
//        "Remove" cannot silence B (server keeps B, E's page shows no
//        remove button for B); Guardians + Safety plans pages in Bangla at
//        200% text without layout errors; tidy: A removes B
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/guardian_request_screen.dart';
import 'package:assisto/widgets/emergency_sos_panel.dart';
import 'package:assisto/widgets/journey_api.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = (DateTime.now().millisecondsSinceEpoch % 100000).toString().padLeft(5, '0');

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'en';
  return c;
}

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)));

/// Ask the CI host (tools/reality/run_flows.sh) to block / unblock the test
/// backend for the phone (real TCP resets on the runner) and wait for its ack.
Future<void> _net(RFlow f, String arg) async {
  final file = 'sp_netspeed_${arg}_$_tag';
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

/// Does the test backend answer an HTTP request (any status)?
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

final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));
const _phoneE = '01700000006'; // seed_safe_faith: E = A's child (school mode)

/// The child's own phone: E signed in on its own harness device (the app's
/// session is never touched).
Future<ApiClient> _child(RFlow f) async {
  final tok = await f.net(() async {
    final keep = AppConfig.authToken;
    final dev = AppConfig.deviceId;
    AppConfig.deviceId = 'safeplans-child-e';
    try {
      return (await ApiClient().login(identifier: _phoneE, password: Seed.password)).token;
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

void _noLayoutError(RFlow f, String where) {
  final e = f.tester.takeException();
  if (e != null) throw TestFailure('layout error at 200% ($where): ${'$e'.split('\n').first}');
}

Future<int> _left(RFlow f, ApiClient api) async {
  final s = await f.net(() => api.getJson('/safe-plans'));
  return ((s['balance'] as Map)['total'] as num).toInt();
}

void registerSafePlansFlows() {
  realityFlow('sp1_safety_plan_page', 'Safety plans proof',
      'Safety plans: server numbers on screen, safety always free, honest "buying closed", backend down -> error + Try again -> loads',
      (f) async {
    await f.home();
    final api = _apiA(f);
    final st = await f.net(() => api.getJson('/safe-plans'));
    final left = ((st['balance'] as Map)['total'] as num).toInt();
    await f.step('open Safety plans: plan + requests left = the server', () async {
      await f.openRoute('safe_plans', settleSeconds: 4);
      await f.waitFor(_sees(f.t.spCurrentPlan), seconds: 20, what: 'the "your plan" card');
      await f.waitFor(_sees(f.t.spRequestsLeft('$left')), what: 'requests left = server ($left)');
      f.expectVisible(_sees(f.t.spAlwaysFreeTitle), '"Safety is always free" card');
      f.expectVisible(_sees(f.t.spPlanFree), 'current plan = Free');
      await f.shot('safe-plans');
    });
    await f.step('plan cards: server numbers; buying closed = honest line, no price', () async {
      final plans = st['plans'] as Map;
      final child = plans['child'] as Map;
      await f.scrollToBuilt(_sees(f.t.spPlanChild), what: 'Child Plan card');
      await f.scrollToBuilt(
          _sees(f.t.spChildF3('${child['requests']}')), what: 'Child Plan requests from the server');
      if (st['on_sale'] == true) {
        f.note('on_sale is ON in this DB: the buy buttons show Play prices or "price retry"');
      } else {
        await f.scrollToBuilt(_sees(f.t.spNotOnSale), what: 'buying-closed line');
        // no price is ever invented while Play is not selling
        for (final p in [plans['child'], plans['family']]) {
          final bdt = '${(p as Map)['price_bdt']}';
          if (find.textContaining('৳$bdt').evaluate().isNotEmpty) {
            throw TestFailure('a made-up price ৳$bdt is on screen while buying is closed');
          }
        }
      }
      await f.shot('safe-plans-cards');
      await f.back();
    });
    await f.step('backend unreachable: honest error + Try again (no endless spinner)', () async {
      await _net(f, 'block');
      try {
        await f.openRoute('safe_plans', settleSeconds: 3);
        await f.waitFor(_sees(f.t.spLoadFailed), seconds: 40, what: 'load-failed message');
        await f.waitFor(find.text(f.t.spRetry), what: 'Try again button');
        await f.shot('safe-plans-offline');
      } finally {
        await _net(f, 'unblock');
      }
      await f.tap(find.text(f.t.spRetry), settleSeconds: 4);
      await f.waitFor(_sees(f.t.spAlwaysFreeTitle), seconds: 30, what: 'page after Try again');
      await f.shot('safe-plans-back-online');
      await f.back();
    });
  }, timeout: const Duration(minutes: 5));

  realityFlow('sp2_requests_out_sos_free', 'Safety plans proof',
      'Credits: a real Request Location spends the free requests; the next opens "used up" (not charged, not sent) -> Safety plans; SOS at 0 still reaches B',
      (f) async {
    await f.home();
    final api = _apiA(f);
    final apiB = await f.h.backend(userB: true);
    // a clean pair: no pending request A -> B left by another flow
    final before = await f.net(() => api.journeyRequests());
    // only A's requests to B (never the standing school mode with child E
    // that sp3 needs: run 49443337309 cancelled it here)
    for (final r in (before['outgoing'] as List? ?? const [])) {
      if ((r as Map)['standing'] == true || r['name'] != Seed.nameB) continue;
      await f.net(() => api.postJson('/journey/requests/${r['id']}/cancel'));
    }
    final people = [
      for (final p in ((await f.net(() => api.journeyRequests()))['people'] as List? ?? const []))
        (p as Map).cast<String, dynamic>()
    ];
    final b = people.firstWhere((p) => p['name'] == Seed.nameB,
        orElse: () => throw TestFailure('B is not in A\'s people list: $people'));
    final left0 = await _left(f, api);
    final cost = ((await f.net(() => api.getJson('/safe-plans')))['costs'] as Map)['live_trip'] as num;
    if (left0 < cost) throw TestFailure('A starts with $left0 requests < cost $cost (seed?)');
    Future<void> ask(String shot) async {
      await f.pushScreen(GuardianRequestScreen(people: people, locationOnly: true), settleSeconds: 3);
      await f.tap(find.byKey(ValueKey('gj_person_${b['member_id']}')), settleSeconds: 1);
      await f.shot(shot);
      final send = find.byKey(const ValueKey('gj_send'));
      await f.scrollToBuilt(send, what: 'Send button');
      await f.tap(send, settleSeconds: 4);
    }

    await f.step('Request Location to B: sent, ${cost.toInt()} requests taken (server)', () async {
      final mark = f.httpMark;
      await ask('ask-location');
      f.expectHttp('POST', '/journey/requests', since: mark);
      await f.eventually('B got the request', () async {
        final rb = await apiB.getJson('/journey/requests');
        return (rb['incoming'] as List).isNotEmpty;
      });
      final now = await _left(f, api);
      if (now != left0 - cost.toInt()) throw TestFailure('balance $left0 -> $now, expected -$cost');
    });
    await f.step('Safety plans page shows the new balance', () async {
      final now = await _left(f, api);
      await f.openRoute('safe_plans', settleSeconds: 4);
      await f.waitFor(_sees(f.t.spRequestsLeft('$now')), seconds: 20, what: 'requests left = $now');
      await f.shot('balance-after');
      await f.back();
    });
    await f.step('next request: "requests used up" sheet; nothing charged, nothing sent', () async {
      // the first request is cancelled so only the balance can refuse the next
      final out = await f.net(() => api.journeyRequests());
      for (final r in (out['outgoing'] as List? ?? const [])) {
        if ((r as Map)['standing'] == true || r['other_user_id'] != b['peer_user_id']) continue;
        await f.net(() => api.postJson('/journey/requests/${r['id']}/cancel'));
      }
      final leftNow = await _left(f, api);
      if (leftNow >= cost) {
        // a bigger free allowance in this DB: spend the rest through the server first
        for (var i = 0; i < 50 && await _left(f, api) >= cost; i++) {
          await f.net(() => api.postJson('/safe-plans/use', {'action': 'live_trip'}));
        }
      }
      final mark = f.httpMark;
      final incomingB = ((await f.net(() => apiB.getJson('/journey/requests')))['incoming'] as List).length;
      await ask('ask-again');
      await f.waitFor(_sees(f.t.spOutTitle), seconds: 15, what: '"requests used up" sheet');
      f.expectVisible(_sees(f.t.spOutBody), 'the sheet says SOS + safety alerts still work');
      await f.shot('requests-used-up');
      if (!f.h.recorder.hits.skip(mark).any((h) =>
          h.method == 'POST' && h.path.startsWith('/journey/requests') && h.status == 402)) {
        throw TestFailure('the refusal was not the server\'s 402 safe_credits_out');
      }
      final incomingB2 = ((await f.net(() => apiB.getJson('/journey/requests')))['incoming'] as List).length;
      if (incomingB2 != incomingB) throw TestFailure('a refused request still reached B');
      final options = find.text(f.t.spOutBuy);
      if (options.evaluate().isNotEmpty) {
        await f.tap(options.first, settleSeconds: 4);
        await f.waitFor(_sees(f.t.spAlwaysFreeTitle), seconds: 20, what: 'Safety plans from the sheet');
        await f.shot('sheet-to-plans');
        await f.back();
      } else {
        f.note('buying closed in this DB: the sheet offers no buy button (honest), only "Not now"');
        await f.tap(find.text(f.t.spNotNow).last, settleSeconds: 2);
      }
      await f.back();
    });
    await f.step('0 requests: hold SOS -> B gets it, nothing charged', () async {
      final left = await _left(f, api);
      await f.openFeature(f.t.moduleEmergency, 'emergency');
      final btn = find.byKey(const ValueKey('sosat-sos-hold'));
      await f.waitFor(btn, what: 'SOS hold button');
      await f.tester.ensureVisible(btn);
      final g = await f.tester.startGesture(f.tester.getCenter(btn));
      await f.pumpFor(const Duration(milliseconds: EmergencySosPanel.holdMs + 600));
      await g.up();
      await f.eventually('SOS sent (POST /family/sos 2xx)', () async =>
          f.h.recorder.hits.any((h) => h.method == 'POST' && h.path.startsWith('/family/sos') &&
              h.status >= 200 && h.status < 300), seconds: 30);
      await f.shot('sos-at-zero');
      await f.eventually('B received the SOS', () async {
        final rb = await apiB.getJson('/family/alerts');
        return (rb['received'] as List).cast<Map>().any((x) => x['kind'] == 'sos' && x['active'] != false);
      });
      if (await _left(f, api) != left) throw TestFailure('SOS changed the request balance');
      await f.net(() => api.postJson('/family/sos/resolve'));
    });
  }, timeout: const Duration(minutes: 6));

  realityFlow('sp3_two_guardians', 'Safety plans proof',
      'Two guardians: invite code for child E -> B joins -> A approves -> B guards E (server + screen); 3rd = honest limit; remove B',
      (f) async {
    await f.home();
    final api = _apiA(f);
    final apiB = await f.h.backend(userB: true);
    final kids = ((await f.net(() => api.getJson('/guardians/children')))['children'] as List)
        .cast<Map>();
    final e = kids.firstWhere((k) => k['child_user_id'] != null,
        orElse: () => throw TestFailure('A has no child account to invite for (seed_safe_faith?): $kids'));
    final key = '${e['key']}';
    final eId = (e['child_user_id'] as num).toInt();
    String code = '';
    await f.step('Guardians page: child card -> "Invite a second guardian" -> code', () async {
      await f.openRoute('guardians', settleSeconds: 4);
      final btn = find.byKey(ValueKey('g2-invite-btn-$key'));
      await f.scrollToBuilt(btn, seconds: 20, what: 'invite button on ${e['name']}\'s card');
      await f.shot('guardians');
      await f.tap(btn, settleSeconds: 3);
      final c = await f.waitFor(find.byKey(const Key('g2-invite-code')), what: 'invite code');
      code = (f.tester.widget<SelectableText>(c).data ?? '').trim();
      if (code.length < 6) throw TestFailure('bad code "$code"');
      await f.shot('invite-code');
    });
    await f.step('B joins with the code (gets nothing yet)', () async {
      final r = await f.net(() => apiB.postJson('/guardians/join', {'code': code}));
      if (r['state'] != 'pending') throw TestFailure('join answered $r');
      final kidsB = ((await f.net(() => apiB.getJson('/guardians/children')))['children'] as List)
          .cast<Map>();
      if (kidsB.any((k) => k['child_user_id'] == eId)) {
        throw TestFailure('B sees E before any approval');
      }
      // close the code sheet: the panel reloads and shows the request
      await f.back();
      await f.pumpFor(const Duration(seconds: 3));
    });
    await f.step('A approves on the Guardians page -> B guards E', () async {
      final links = await f.net(() => api.getJson('/guardians/links'));
      final req = (links['to_approve'] as List).cast<Map>().firstWhere(
          (l) => l['guardian_name'] != null,
          orElse: () => throw TestFailure('no request to approve: $links'));
      final id = (req['id'] as num).toInt();
      final approve = find.byKey(ValueKey('g2-approve-$id'));
      await f.scrollToBuilt(approve, seconds: 20, what: 'Approve button');
      await f.shot('to-approve');
      await f.tap(approve, settleSeconds: 4);
      await f.eventually('server: B is a guardian of E', () async {
        final kidsB = ((await apiB.getJson('/guardians/children'))['children'] as List).cast<Map>();
        return kidsB.any((k) => k['child_user_id'] == eId);
      });
      await f.scrollToBuilt(find.byKey(ValueKey('g2-remove-$id')), seconds: 20,
          what: 'B listed as co-guardian');
      final co = await f.scrollToBuilt(find.byKey(ValueKey('cga-co-$key')),
          what: '"Also looking after" on the child card');
      final coText = f.tester.widget<Text>(co).data ?? '';
      if (!coText.contains(Seed.nameB)) throw TestFailure('child card says "$coText", not B');
      await f.shot('two-guardians');
    });
    await f.step('a third guardian: honest limit line (free plan = 2)', () async {
      final btn = find.byKey(ValueKey('g2-invite-btn-$key'));
      await f.scrollToBuilt(btn, what: 'invite button');
      await f.tap(btn, settleSeconds: 3);
      final mx = ((await f.net(() => api.getJson('/safe-plans')))['plans'] as Map);
      f.note('plans: $mx');
      await f.waitFor(_sees(f.t.g2Limit('2')), what: 'limit line');
      if (find.byKey(const Key('g2-invite-code')).evaluate().isNotEmpty) {
        throw TestFailure('a third invite code was made');
      }
      await f.shot('limit');
    });
    await f.step('A removes B -> B no longer guards E', () async {
      final links = await f.net(() => api.getJson('/guardians/links'));
      final co = (links['co_guardians'] as List).cast<Map>();
      if (co.isEmpty) throw TestFailure('no co-guardian to remove: $links');
      final id = (co.first['id'] as num).toInt();
      final rm = find.byKey(ValueKey('g2-remove-$id'));
      await f.scrollToBuilt(rm, what: 'remove button');
      await f.tap(rm, settleSeconds: 2);
      await f.tap(find.byKey(const Key('g2-confirm-yes')), settleSeconds: 4);
      await f.eventually('server: B is not a guardian of E', () async {
        final kidsB = ((await apiB.getJson('/guardians/children'))['children'] as List).cast<Map>();
        return !kidsB.any((k) => k['child_user_id'] == eId);
      });
      await f.shot('removed');
    });
  }, timeout: const Duration(minutes: 5));

  realityFlow('sp4_both_guardians_bn200', 'Safety plans proof',
      'Bangla: E\'s SOS reaches BOTH guardians (A + approved B) + all-clear; E cannot silence B; Guardians + Safety plans in Bangla at 200%',
      (f) async {
    await f.home();
    final api = _apiA(f);
    final apiB = await f.h.backend(userB: true);
    final apiE = await _child(f);
    final eId = await _uid(f, apiE);
    final bId = await _uid(f, apiB);
    final kids = ((await f.net(() => api.getJson('/guardians/children')))['children'] as List)
        .cast<Map>();
    final e = kids.firstWhere((k) => k['child_user_id'] == eId,
        orElse: () => throw TestFailure('E is not A\'s child here (seed_safe_faith?): $kids'));
    final key = '${e['key']}';
    if (f.app.locale?.languageCode != 'bn') {
      await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
      await f.pumpFor(const Duration(seconds: 2));
    }
    int? linkId;
    try {
      await f.step('B becomes E\'s second guardian (code -> join -> A approves)', () async {
        // a clean pair: any old link of B for E goes first (re-runs)
        final old = await f.net(() => api.getJson('/guardians/links'));
        for (final l in [...(old['co_guardians'] as List), ...(old['to_approve'] as List)]
            .cast<Map>()) {
          if (l['child_id'] == eId) {
            await f.net(() => api.postJson('/guardians/links/${l['id']}/remove'));
          }
        }
        final inv = await f.net(() => api.postJson('/guardians/invites', {'child_id': eId}));
        final j = await f.net(() => apiB.postJson('/guardians/join', {'code': inv['code']}));
        linkId = (j['id'] as num).toInt();
        await f.net(() => api.postJson('/guardians/links/$linkId/approve'));
        await f.eventually('server: B guards E', () async {
          final kb = ((await apiB.getJson('/guardians/children'))['children'] as List).cast<Map>();
          return kb.any((k) => k['child_user_id'] == eId);
        });
      });
      await f.step('E presses SOS on the child\'s phone -> BOTH A and B get it (server)', () async {
        final cid = 'sp4-$_tag';
        final r = await f.net(() => apiE.postJson('/family/sos',
            {'lat': 23.7806, 'lng': 90.4071, 'client_id': cid, 'source': 'e2e'}));
        f.note('SOS answer: $r');
        for (final (who, c) in [('A', api), ('B', apiB)]) {
          await f.eventually('$who received E\'s SOS', () async {
            final rows = ((await c.getJson('/family/alerts'))['received'] as List).cast<Map>();
            return rows.any((x) => x['kind'] == 'sos' && x['from_user_id'] == eId && x['active'] != false);
          });
        }
        // A's own screen: the SOS card names E
        await f.openRoute('family_alerts', settleSeconds: 4);
        await f.waitFor(_sees('Dipu'), seconds: 20, what: 'E\'s SOS on A\'s alerts screen');
        await f.shot('sos-both-guardians-bn');
        await f.back();
      });
      await f.step('E: "I am safe" -> both guardians get the all-clear', () async {
        await f.net(() => apiE.postJson('/family/sos/resolve'));
        for (final (who, c) in [('A', api), ('B', apiB)]) {
          await f.eventually('$who got the all-clear', () async {
            final rows = ((await c.getJson('/family/alerts'))['received'] as List).cast<Map>();
            return rows.any((x) => x['kind'] == 'sos_resolved' && x['from_user_id'] == eId);
          });
        }
      });
      await f.step('E cannot silence B: no remove button, and the server keeps B', () async {
        final mine = ((await f.net(() => apiE.getJson('/guardians/mine')))['guardians'] as List)
            .cast<Map>();
        final b = mine.firstWhere((g) => g['id'] == bId,
            orElse: () => throw TestFailure('E does not see B as a guardian: $mine'));
        f.note('E sees B: removable=${b['removable']} sources=${b['sources']}');
        if (b['removable'] == true) throw TestFailure('E is offered "Remove" for B: $b');
        final r = await f.net(() => apiE.postJson('/guardians/mine/$bId/remove'));
        final kept = (r['kept'] as List? ?? const []).cast<Map>();
        if (!kept.any((k) => k['kind'] == 'co_guardian')) {
          throw TestFailure('the answer does not say B stays: $r');
        }
        final kb = ((await f.net(() => apiB.getJson('/guardians/children')))['children'] as List)
            .cast<Map>();
        if (!kb.any((k) => k['child_user_id'] == eId)) throw TestFailure('B lost E after E\'s remove');
      });
      await f.step('Bangla at 200%: Guardians page (E\'s card names B) + Safety plans', () async {
        await f.backToHome();
        f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
        try {
          await f.pumpFor(const Duration(seconds: 1));
          await f.openRoute('guardians', settleSeconds: 4);
          final co = await f.scrollToBuilt(find.byKey(ValueKey('cga-co-$key')), seconds: 20,
              what: '"Also looking after" on E\'s card at 200%');
          final coText = f.tester.widget<Text>(co).data ?? '';
          if (!coText.contains(Seed.nameB)) throw TestFailure('E\'s card says "$coText", not B');
          await f.shot('guardians-bn-200');
          _noLayoutError(f, 'guardians');
          await f.back();
          await f.openRoute('safe_plans', settleSeconds: 4);
          await f.waitFor(_sees(_bn.spCurrentPlan), seconds: 20, what: 'Safety plans in Bangla');
          await f.scrollToBuilt(_sees(_bn.spAlwaysFreeTitle), what: '"safety is always free" at 200%');
          await f.shot('safe-plans-bn-200');
          _noLayoutError(f, 'safe plans');
          await f.back();
        } finally {
          f.tester.platformDispatcher.clearTextScaleFactorTestValue();
        }
      });
    } finally {
      if (linkId != null) {
        try {
          await f.net(() => api.postJson('/guardians/links/$linkId/remove'));
        } catch (_) {}
      }
      await f.backToHome();
      await f.net(() => f.app.setLocale(const Locale('en'), syncServer: false));
      await f.pumpFor(const Duration(seconds: 2));
    }
  }, timeout: const Duration(minutes: 6));
}
