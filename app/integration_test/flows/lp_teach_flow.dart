// lpteach: the German teaching engine on the emulator, through the UI,
// against the in-runner Django (seed_reality allow-lists demo user A for
// language_packs; the course files ship with the backend). Start page ->
// Germany chip -> course path (server) -> first lesson -> intro -> lesson
// card: Listen, quick check (server says right/wrong), Write (server
// compares), Speak (or the honest "phone cannot hear German" when the
// emulator has no German speech engine) -> Next only after the SERVER passed
// the card -> the server counts the card for today's goal -> a locked lesson
// explains itself. Quality board row 30 (Language Partner), group "lp".
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/api.dart';

import '../support/harness.dart';

void registerLpTeachFlows() {
  realityFlow(
    'lp2_teach_de_a1_card',
    'Language Partner',
    'Germany chip -> course path -> lesson card: check, write, speak -> server passes the card -> Next',
    (f) async {
      await f.home();
      await f.step('open Language Partner -> Germany -> course path from the server', () async {
        await f.openFeature(f.t.lpTitle, 'language_partner');
        final chip = find.byKey(const ValueKey('lp2-chip-de'));
        await f.scrollToBuilt(chip, what: 'the Germany chip');
        final mark = f.httpMark;
        await f.tap(chip, settleSeconds: 4);
        await f.waitFor(find.byKey(const Key('lt-path')), seconds: 25, what: 'the German course path');
        f.expectHttp('GET', '/lp/teach/catalog', since: mark);
        f.expectHttp('GET', '/lp/teach/path/de/', since: mark);
        await f.shot('lt-path');
      });
      await f.step('first lesson -> intro -> the first lesson card', () async {
        await f.tap(find.byKey(const ValueKey('lt-lesson-de-a1-u01-l01')), settleSeconds: 4);
        await f.waitFor(find.byKey(const Key('lt-intro-start')), seconds: 20, what: 'the lesson intro');
        await f.tap(find.byKey(const Key('lt-intro-start')));
        await f.waitFor(find.byKey(const ValueKey('lt-target-de-a1-u01-a01')), what: 'card A a');
        await f.waitFor(find.byKey(const ValueKey('lt-pron-de-a1-u01-a01')), what: 'Bangla pronunciation');
        await f.tap(find.byKey(const ValueKey('lt-listen-de-a1-u01-a01')));
        await f.shot('lt-card');
      });
      await f.step('quick check: the server says wrong / right', () async {
        for (var i = 0; i < 4; i++) {
          final opt = find.byKey(ValueKey('lt-check-de-a1-u01-a01-$i'));
          await f.scrollToBuilt(opt);
          final mark = f.httpMark;
          await f.tap(opt, settleSeconds: 2);
          f.expectHttp('POST', '/lp/teach/card', since: mark);
          if (find.text(f.t.ltTryAgain).evaluate().isEmpty) break;
        }
        expect(find.text(f.t.ltTryAgain), findsNothing);
      });
      await f.step('write it (the server compares the typed text)', () async {
        await f.tap(find.byKey(const ValueKey('lt-write-de-a1-u01-a01')));
        final field = find.byKey(const ValueKey('lt-type-de-a1-u01-a01'));
        await f.scrollToBuilt(field);
        await f.tester.enterText(field, 'A');
        await f.tap(find.byKey(const ValueKey('lt-type-check-de-a1-u01-a01')), settleSeconds: 2);
        await f.waitFor(find.text(f.t.ltWriteExact), what: 'exact write feedback');
      });
      await f.step('speak (or the honest "phone cannot hear German")', () async {
        final hold = find.byKey(const Key('lp2-hold'));
        await f.scrollToBuilt(hold);
        final bind = f.h.binding;
        final was = bind.shouldPropagateDevicePointerEvents;
        bind.shouldPropagateDevicePointerEvents = true; // a real press, as on a phone
        try {
          await f.tester.longPress(hold.hitTestable().first, warnIfMissed: false);
          await f.pumpFor(const Duration(seconds: 3));
        } finally {
          bind.shouldPropagateDevicePointerEvents = was;
        }
        // the app's own microphone reason sheet: decline it here — then the
        // phone did not listen and the card offers the honest choice
        final no = find.byKey(const Key('perm-reason-no'));
        if (no.evaluate().isNotEmpty) await f.tap(no, settleSeconds: 2);
        final none = find.byKey(const ValueKey('lt-nospeech-de-a1-u01-a01'));
        if (none.evaluate().isNotEmpty) {
          await f.tap(none, settleSeconds: 2);
          await f.waitFor(find.text(f.t.ltSpeakNotChecked), what: 'speaking marked not checked');
        }
        await f.shot('lt-card-checked');
      });
      await f.step('Next only after the server passed the card', () async {
        final next = find.byKey(const ValueKey('lt-next-de-a1-u01-a01'));
        await f.scrollToBuilt(next);
        await f.waitFor(
          find.descendant(of: next, matching: find.text(f.t.ltNext)),
          what: 'Next enabled',
        );
        await f.tap(next, settleSeconds: 2);
        await f.waitFor(find.byKey(const ValueKey('lt-target-de-a1-u01-a02')), what: 'card B b');
        final api = ApiClient.detached(f.app.api.token ?? '');
        await f.eventually('the card is counted on the server', () async {
          final s = await api.getJson('/lp/teach/summary/de');
          return ((s['today'] as num?) ?? 0) >= 1;
        });
        await f.eventually('the lesson progress has one passed card', () async {
          final l = await api.getJson('/lp/teach/lesson/de-a1-u01-l01');
          return (((l['progress'] as Map?)?['cards_passed'] as num?) ?? 0) >= 1;
        });
      });
      await f.step('back on the path, a locked lesson explains itself', () async {
        await f.back();
        final locked = find.byKey(const ValueKey('lt-lesson-de-a1-u01-l03'));
        await f.waitFor(find.byKey(const Key('lt-path')), seconds: 20);
        await f.scrollToBuilt(locked);
        await f.tap(locked);
        await f.waitFor(find.text(f.t.ltLockedHint), what: 'the locked hint');
        await f.shot('lt-path-after');
      });
    },
  );

  // English A1 (mockup 78 — YES, inbox 028): its own course card first on the
  // Language Partner start page -> the English path from the server -> the
  // first lesson card; "write from memory" hides the pronunciation and the
  // example until Check, then shows them again.
  realityFlow(
    'lp2_teach_en_a1_card',
    'Language Partner',
    'English course card -> course path -> lesson card: write from memory hides the answer until Check',
    (f) async {
      await f.home();
      await f.step('open Language Partner -> English course card -> course path from the server', () async {
        await f.openFeature(f.t.lpTitle, 'language_partner');
        final card = find.byKey(const Key('lp2-en-course'));
        await f.scrollToBuilt(card, what: 'the English course card');
        final mark = f.httpMark;
        await f.tap(card, settleSeconds: 4);
        await f.waitFor(find.byKey(const Key('lt-path')), seconds: 25, what: 'the English course path');
        f.expectHttp('GET', '/lp/teach/catalog', since: mark);
        f.expectHttp('GET', '/lp/teach/path/en/', since: mark);
        await f.shot('lt-en-path');
      });
      await f.step('first lesson -> intro -> the first card (v: van)', () async {
        await f.tap(find.byKey(const ValueKey('lt-lesson-en-a1-u01-l01')), settleSeconds: 4);
        await f.waitFor(find.byKey(const Key('lt-intro-start')), seconds: 20, what: 'the lesson intro');
        await f.tap(find.byKey(const Key('lt-intro-start')));
        await f.waitFor(find.byKey(const ValueKey('lt-target-en-a1-u01-a01')), what: 'card v: van');
        await f.waitFor(find.byKey(const ValueKey('lt-pron-en-a1-u01-a01')), what: 'Bangla pronunciation');
        await f.shot('lt-en-card');
      });
      await f.step('write from memory: pronunciation + example hidden until Check', () async {
        await f.tap(find.byKey(const ValueKey('lt-write-en-a1-u01-a01')));
        expect(find.byKey(const ValueKey('lt-pron-en-a1-u01-a01')), findsNothing);
        await f.waitFor(find.byKey(const ValueKey('lt-pron-hidden-en-a1-u01-a01')), what: 'pronunciation hidden');
        final field = find.byKey(const ValueKey('lt-type-en-a1-u01-a01'));
        await f.scrollToBuilt(field);
        expect(find.byKey(const ValueKey('lt-example-listen-en-a1-u01-a01')), findsNothing);
        await f.tester.enterText(field, 'van');
        final mark = f.httpMark;
        await f.tap(find.byKey(const ValueKey('lt-type-check-en-a1-u01-a01')), settleSeconds: 2);
        f.expectHttp('POST', '/lp/teach/card', since: mark);
        await f.waitFor(find.text(f.t.ltWriteExact), what: 'exact write feedback');
        await f.scrollToBuilt(find.byKey(const ValueKey('lt-example-en-a1-u01-a01')), what: 'the example, shown again');
        await f.shot('lt-en-card-checked');
      });
    },
  );
}
