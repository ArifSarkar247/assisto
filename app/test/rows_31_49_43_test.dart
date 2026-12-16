// rows-31-49-43 (board row 31): the Quran reader's "last read" is the first
// verse really on screen. It measured from the whole screen's top + a
// toolbar height, ignoring the status bar: a verse hidden under the app bar
// counted as "on screen", so Continue reading reopened too early.
// Row 43: the life-diary edit form shows an amount in Bangla digits.

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/quran/quran_store.dart';
import 'package:assisto/screens/life/life_common.dart';
import 'package:assisto/screens/quran_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'fake_api.dart' show FakeMode;
import 'quran_fixture.dart';
import 'screenshots_test.dart' as gallery;

/// One verse's row in the reader (the Container carrying its GlobalKey).
Finder _tile(int aya) => find.ancestor(
    of: find.byKey(Key('quran-bm-$aya'), skipOffstage: false),
    matching: find.byWidgetPredicate((w) => w is Container && w.key is GlobalKey));

void main() {
  testWidgets('last read = the first verse visible below the app bar (status bar too)',
      (tester) async {
    SharedPreferences.setMockInitialValues({'quran_translation_v1': 'en'});
    final d = realQuranData();
    // a phone with a tall status bar / notch
    tester.view.padding = const FakeViewPadding(top: 120);
    tester.view.physicalSize = const Size(1080, 2340);
    tester.view.devicePixelRatio = 2.7;
    addTearDown(tester.view.reset);
    final app = gallery.galleryStub(lang: 'en', mode: FakeMode.data);
    await tester.pumpWidget(ChangeNotifierProvider<AppState>.value(
      value: app,
      child: MaterialApp(
        locale: const Locale('en'),
        supportedLocales: AppLocalizations.supportedLocales,
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        theme: AssistoTheme.light,
        home: QuranReaderScreen(data: d, sura: 2),
      ),
    ));
    for (var i = 0; i < 6; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    final list = find.byKey(const Key('quran-reader'));
    final listTop = tester.getTopLeft(list).dy;
    var checked = 0;
    for (var step = 0; step < 14; step++) {
      await tester.drag(list, const Offset(0, -173));
      await tester.pumpAndSettle();
      final last = await QuranPrefs.lastRead();
      expect(last, isNotNull);
      expect(last!.sura, 2);
      final k = last.aya;
      // the saved verse is (at least partly) visible below the app bar ...
      final tile = _tile(k);
      expect(tile, findsOneWidget, reason: 'step $step: verse 2:$k is not even built');
      expect(tester.getRect(tile).bottom, greaterThan(listTop),
          reason: 'step $step: 2:$k is hidden under the app bar (list top $listTop)');
      // ... and no earlier verse is
      final prev = _tile(k - 1);
      if (k > 1 && prev.evaluate().isNotEmpty) {
        expect(tester.getRect(prev).bottom, lessThanOrEqualTo(listTop + 0.5),
            reason: 'step $step: 2:${k - 1} is still on screen but 2:$k was saved');
      }
      checked++;
    }
    expect(checked, 14);
  });

  // row 43: editing an amount in the Bangla app showed ASCII digits
  testWidgets('Bangla edit form shows the amount in Bangla digits; save keeps the poisha',
      (tester) async {
    Map<String, dynamic>? out;
    await tester.pumpWidget(MaterialApp(
      locale: const Locale('bn'),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: AssistoTheme.light,
      home: Builder(
          builder: (c) => Scaffold(
                body: Center(
                  child: TextButton(
                    onPressed: () async => out = await showLifeForm(c,
                        title: 'x',
                        fields: const [LifeField('amount', 'টাকা', kind: LifeFieldKind.money)],
                        existing: const {'amount': 12345678}),
                    child: const Text('open'),
                  ),
                ),
              )),
    ));
    await tester.tap(find.text('open'));
    await tester.pumpAndSettle();
    final fld = tester.widget<TextField>(find.byKey(const ValueKey('life-field-amount')));
    expect(fld.controller!.text, '১২৩৪৫৬.৭৮');
    await tester.tap(find.byKey(const ValueKey('life-form-save')));
    await tester.pumpAndSettle();
    expect(out, {'amount': 12345678});
  });
}
