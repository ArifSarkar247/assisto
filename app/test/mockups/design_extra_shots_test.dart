// design-1-6-55 (owner rule: a visible UI change needs a mockup + the
// owner's "yes" BEFORE it reaches main). Extra STATES of gallery screens that
// test/screenshots_test.dart cannot reach by building a widget alone (a
// second tab, the sign-up form, a failed sign-in) — reached here by tapping,
// exactly as a user would.
//
// This file must compile on main too: .github/workflows/design-shots.yml
// copies it into the main checkout and runs it there ("before") and on the
// design branch ("after"), so both halves of a mockup are real screenshots of
// real app code. It only uses APIs that exist on both.
//
// ASSISTO_DESIGN_SIDE=before also renders main's start-up loading view (the
// plain spinner in main.dart's _Root, copied verbatim below) under the same
// file names the branch's gallery uses for its proposed loading screen.
//
// Without ASSISTO_DESIGN_SIDE (normal checks) every test is skipped.
import 'dart:io';
import 'dart:ui' as ui;

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/login_screen.dart';
import 'package:assisto/screens/notification_centre_screen.dart';
import 'package:assisto/screens/onboarding_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

import '../fake_api.dart' show FakeMode;
import '../screenshots_test.dart' show galleryPump, gallerySetUpAll;

final _out = Platform.environment['ASSISTO_SHOT_DIR'];
final _only = Platform.environment['ASSISTO_SHOT_ONLY'];
final _side = Platform.environment['ASSISTO_DESIGN_SIDE']; // before | after
final _before = _side == 'before';

typedef _Act = Future<void> Function(WidgetTester tester, AppLocalizations t);

class _Extra {
  const _Extra(
    this.build, {
    this.mode = FakeMode.data,
    this.act,
    this.beforeOnly = false,
  });
  final Widget Function() build;
  final FakeMode mode;
  final _Act? act;
  final bool beforeOnly;
}

Future<void> _settle(WidgetTester tester) async {
  await tester.runAsync(
    () => Future<void>.delayed(const Duration(milliseconds: 400)),
  );
  for (var i = 0; i < 6; i++) {
    await tester.pump(const Duration(milliseconds: 80));
  }
}

final _extras = <String, _Extra>{
  // Bell screen, second tab (the notification feed).
  'notif_feed': _Extra(
    () => const NotificationCentreScreen(),
    act: (tester, t) async {
      await tester.tap(
        find
            .descendant(
              of: find.byType(TabBar),
              matching: find.text(t.notifTabNotifications),
            )
            .first,
      );
      await _settle(tester);
      await tester.pump(const Duration(milliseconds: 400));
    },
  ),
  // First onboarding page, re-shot once its images are decoded (the gallery
  // shoots it before the page replaces its first spinner, so a logo would
  // still be blank there).
  'onboarding': _Extra(
    () => OnboardingScreen(onDone: () {}),
    act: (tester, t) async {
      await _settle(tester);
      await tester.runAsync(() async {
        for (final el in find.byType(Image).evaluate()) {
          final img = el.widget as Image;
          await precacheImage(
            img.image,
            el,
          ).timeout(const Duration(seconds: 5), onTimeout: () {});
        }
      });
      await _settle(tester);
    },
  ),
  // Sign-in screen switched to "create an account".
  'login_register': _Extra(
    () => const LoginScreen(),
    act: (tester, t) async {
      await tester.ensureVisible(find.text(t.noAccount));
      await tester.tap(find.text(t.noAccount));
      await _settle(tester);
    },
  ),
  // Sign-in that fails (no network in the gallery): the error line.
  'login_error': _Extra(
    () => const LoginScreen(),
    act: (tester, t) async {
      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), '01712345678');
      await tester.enterText(fields.at(1), 'rahim-1234');
      await tester.pump();
      await tester.ensureVisible(find.byType(FilledButton));
      await tester.tap(find.byType(FilledButton));
      await _settle(tester);
      await _settle(tester);
      FocusManager.instance.primaryFocus?.unfocus();
      await tester.pump();
      final scroll = find.byType(Scrollable);
      if (scroll.evaluate().isNotEmpty) {
        await tester.drag(scroll.first, const Offset(0, 1200));
        await tester.pump(const Duration(milliseconds: 300));
      }
    },
  ),
  // main's start-up view while the saved sign-in is read (main.dart _Root,
  // `if (app.loading)`), verbatim. The branch draws its proposal under the
  // same names in its gallery.
  'app_loading': _Extra(
    () => const Scaffold(body: Center(child: CircularProgressIndicator())),
    beforeOnly: true,
  ),
  'app_loading_safe': _Extra(
    () => const Scaffold(body: Center(child: CircularProgressIndicator())),
    beforeOnly: true,
  ),
};

void main() {
  final skip = _out == null || _side == null;
  final o = _only;
  final only = (o == null || o.isEmpty) ? null : o.split(',').toSet();

  setUpAll(() async {
    if (skip) return;
    await gallerySetUpAll();
    Directory(_out!).createSync(recursive: true);
  });

  _extras.forEach((name, x) {
    if (only != null && !only.contains(name)) return;
    if (x.beforeOnly && !_before) return;
    for (final lang in ['bn', 'en']) {
      for (final br in [Brightness.light, Brightness.dark]) {
        testWidgets('extra shot $name $lang ${br.name}', skip: skip, (
          tester,
        ) async {
          debugDisableShadows = false;
          final key = GlobalKey();
          await galleryPump(
            tester,
            name,
            lang,
            br,
            x.build(),
            x.mode,
            key: key,
          );
          if (x.act != null) {
            // touch phone: no keyboard-focus glow on the tapped button
            FocusManager.instance.highlightStrategy =
                FocusHighlightStrategy.alwaysTouch;
            addTearDown(
              () => FocusManager.instance.highlightStrategy =
                  FocusHighlightStrategy.automatic,
            );
            await x.act!(tester, lookupAppLocalizations(Locale(lang)));
            // a phone shows no focus / hover glow after a tap: drop both
            FocusManager.instance.primaryFocus?.unfocus();
            await tester.pump(const Duration(milliseconds: 400));
          }
          final boundary =
              key.currentContext!.findRenderObject() as RenderRepaintBoundary;
          final image = await tester.runAsync(
            () => boundary.toImage(pixelRatio: 2.0),
          ) as ui.Image;
          final bytes = await tester.runAsync(
            () => image.toByteData(format: ui.ImageByteFormat.png),
          );
          File(
            '$_out/${name}_${lang}_${br == Brightness.light ? 'light' : 'dark'}.png',
          ).writeAsBytesSync(bytes!.buffer.asUint8List());
          image.dispose();
          debugDisableShadows = true;
        });
      }
    }
  });
}
