// remote support (board row 60, mockup 04 yes 24 Dec) — emulator E2E proof.
// Run by e2e.yml with group=start+row60 next to the nominee + meeting flows
// (seed_row60 puts A and B in each other's Circle and turns remote_support
// on for both). The REAL app against the REAL server, in Bangla.
// See screen + draw arrows + talk ONLY — no phone control anywhere.
//
//   rs1  B (helper) offers help -> A's 04_remote_ask shows the SERVER's
//        Bangla can / cannot list ("আপনার হয়ে কিছু চাপতে পারবেন না"), the
//        covered line; the snapshot says view_only + can_control=false and
//        a /control call is 404 for both; A taps "না" -> the server closes
//        it (declined) and nothing was shared
//   rs2  A gets help with a CODE: the code page shows 6 digits from the
//        server; B types it (server) -> A's page turns to "হ্যাঁ, দেখাব"
//        by itself; A says yes -> the server is live (her yes is the only
//        step that starts sharing); B's pointer reaches A only while live;
//        A ends -> closed; the call/screen part is calls-2emu's
//        circle_screenshare_flow; the blackout rule is the unit-tested
//        ScreenGuard (remote_support_test.dart)
import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/remote_support/remote_ask_screen.dart';
import 'package:assisto/remote_support/remote_support_api.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

Finder _sees(String s) => find.byWidgetPredicate(
  (w) =>
      (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
      (w is RichText && w.text.toPlainText().contains(s)),
);

Future<void> _bangla(RFlow f) async {
  if (f.app.locale?.languageCode != 'bn') {
    await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
    await f.pumpFor(const Duration(seconds: 2));
  }
}

Future<int> _status(RFlow f, Future<Object?> Function() fn) async {
  final st = await f.net<int?>(() async {
    try {
      await fn();
      return 200;
    } on ApiException catch (e) {
      return e.status ?? 0;
    } catch (_) {
      return -1;
    }
  });
  return st ?? -2;
}

RemoteSupportApi _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'bn';
  return RemoteSupportApi(c);
}

Future<RemoteSupportApi> _apiB(RFlow f) async {
  final b = await f.h.backend(userB: true);
  b.lang = 'bn';
  return RemoteSupportApi(b);
}

/// Ends every open session of A (a re-run never starts "busy").
Future<void> _clean(RFlow f, RemoteSupportApi a) async {
  final open = await f.net(() => a.open()) ?? const [];
  for (final s in open) {
    final id = (s['session_id'] as num?)?.toInt();
    if (id != null) await f.net(() => a.end(id));
  }
}

void registerRemoteRow60Flows() {
  // ------------------------------------------------------------ rs1
  realityFlow(
    'rs1_offer_consent_no_control_decline',
    'Remote support',
    'B offers help -> A sees the server Bangla can/cannot list + covered line; view only, no control endpoint (404); No -> declined, nothing shared',
    (f) async {
      await f.home();
      await _bangla(f);
      final a = _apiA(f);
      final b = await _apiB(f);
      final aId = f.app.user?.id;
      if (aId == null) throw TestFailure('A is not signed in');
      await _clean(f, a);
      late int sid;
      await f.step('B offers help (server)', () async {
        final s = await f.net(() => b.ask(aId, iHelp: true));
        if (s == null || s['state'] != 'consent' || s['my_side'] != 'helper') {
          throw TestFailure('offer on the server: $s');
        }
        sid = (s['session_id'] as num).toInt();
      });
      await f.step("A's page: the server's can / cannot + covered", () async {
        await f.pushScreen(RemoteAskScreen(sessionId: sid));
        await f.waitFor(
          find.byKey(const Key('rs-ask-card')),
          seconds: 20,
          what: 'the consent page',
        );
        await f.waitFor(
          _sees('আপনার হয়ে কিছু চাপতে পারবেন না'),
          what: 'Cannot tap anything for you',
        );
        await f.waitFor(_sees('কথা বলতে পারবেন'), what: 'Can talk to you');
        await f.waitFor(
          find.byKey(const Key('rs-covered')),
          what: 'covered line',
        );
        await f.waitFor(_sees(_bn.rsYesShow), what: 'Yes, show');
        await f.shot('rs-ask');
        final s = (await f.net(() => a.get(sid)))!;
        if (s['view_only'] != true || s['can_control'] != false) {
          throw TestFailure('snapshot is not view only: $s');
        }
        if (s.containsKey('control_allowed')) {
          throw TestFailure('the snapshot still has a control field');
        }
      });
      await f.step('no control endpoint for either side (404)', () async {
        final api = ApiClient.detached(f.app.api.token ?? '');
        final bc = await f.h.backend(userB: true);
        for (final c in [api, bc]) {
          final st = await _status(
            f,
            () => c.postJson('/remote-support/$sid/control', {'allowed': true}),
          );
          if (st != 404) throw TestFailure('/control answered $st (want 404)');
        }
      });
      await f.step('No -> declined on the server, nothing shared', () async {
        await f.tap(find.byKey(const Key('rs-no')), settleSeconds: 3);
        await f.eventually('server: closed / declined', () async {
          final s = await a.get(sid);
          return s['state'] == 'closed' && s['end_reason'] == 'declined';
        });
        final s = (await f.net(() => a.get(sid)))!;
        if (s['accepted_at'] != null) {
          throw TestFailure('the screen was shared without her yes: $s');
        }
      });
    },
  );

  // ------------------------------------------------------------ rs2
  realityFlow(
    'rs2_code_yes_live_pointer_end',
    'Remote support',
    'A shows a code -> B types it -> the page of A offers Yes by itself -> Yes -> live (her yes only) -> B points while live -> A ends -> closed',
    (f) async {
      await f.home();
      await _bangla(f);
      final a = _apiA(f);
      final b = await _apiB(f);
      await _clean(f, a);
      Map<String, dynamic>? live;
      late String code;
      late int sid;
      await f.step(
        'A: get help with a code (6 digits from the server)',
        () async {
          await f.pushScreen(
            RemoteAskScreen(makeCode: true, onShare: (_, l) => live = l),
          );
          await f.waitFor(
            find.byKey(const Key('rs-code')),
            seconds: 20,
            what: 'the code',
          );
          final open = (await f.net(() => a.open())) ?? const [];
          final mine = open.where((s) => s['my_side'] == 'helped').toList();
          if (mine.isEmpty) throw TestFailure('no code session on the server');
          sid = (mine.first['session_id'] as num).toInt();
          code = '${(mine.first['consent'] as Map?)?['code'] ?? ''}'.replaceAll(
            ' ',
            '',
          );
          if (!RegExp(r'^\d{6}$').hasMatch(code)) {
            throw TestFailure('code on the server: "$code"');
          }
          await f.shot('rs-code');
        },
      );
      await f.step(
        'B types the code -> A\'s page offers Yes by itself',
        () async {
          final s = await f.net(() => b.joinCode(code));
          if (s == null || '${s['session_id']}' != '$sid') {
            throw TestFailure('join-code: $s');
          }
          await f.waitFor(_sees(_bn.rsYesShow), seconds: 20, what: 'Yes, show');
          // the helper can never start it
          final st = await _status(f, () => b.accept(sid));
          if (st != 409)
            throw TestFailure('helper accept answered $st (want 409)');
        },
      );
      await f.step('B cannot point before her yes', () async {
        final st = await _status(
          f,
          () => b.guide(sid, 'arrow', x: 0.4, y: 0.3),
        );
        if (st == 200 || st == 201)
          throw TestFailure('pointer accepted before live');
      });
      await f.step('Yes -> live on the server', () async {
        await f.tap(find.byKey(const Key('rs-yes')), settleSeconds: 3);
        await f.eventually('server: live', () async {
          final s = await a.get(sid);
          return s['state'] == 'live' && s['sharing'] == true;
        });
        if (live?['state'] != 'live')
          throw TestFailure('the page did not go live: $live');
      });
      await f.step('B points while live; A ends -> closed', () async {
        final st = await _status(
          f,
          () => b.guide(sid, 'arrow', x: 0.4, y: 0.3),
        );
        if (st != 200 && st != 201)
          throw TestFailure('pointer while live answered $st');
        await f.net(() => a.end(sid));
        await f.eventually('server: closed', () async {
          final s = await a.get(sid);
          return s['state'] == 'closed';
        });
        final after = await _status(
          f,
          () => b.guide(sid, 'arrow', x: 0.4, y: 0.3),
        );
        if (after == 200 || after == 201) {
          throw TestFailure('pointer accepted after the end');
        }
      });
    },
  );
}
