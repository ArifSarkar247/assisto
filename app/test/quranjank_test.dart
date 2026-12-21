// quranjank (row 31): the Quran screens' jank fixes change NO pixel.
//
//  * DsSliverGroup (the lazy sura list) draws exactly what DsGroup drew —
//    pixel for pixel, lite + full look, light + dark, at rest and scrolled
//  * the sura list builds only the rows on screen (not all 114) and still
//    reaches the last sura by scrolling
import 'dart:ui' as ui;

import 'package:assisto/ds/ds.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/quran/quran_glyph_warmup.dart';
import 'package:assisto/screens/quran_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'fake_api.dart' show FakeMode;
import 'quran_fixture.dart';
import 'screenshots_test.dart' as gallery;

Widget _row(int i) => ListTile(
      key: Key('row-$i'),
      minTileHeight: 56,
      leading: CircleAvatar(child: Text('$i')),
      title: Text('Row $i'),
      subtitle: const Text('subtitle'),
      trailing: const Icon(Icons.chevron_right_rounded),
      onTap: () {},
    );

Future<List<int>> _shot(WidgetTester tester, {required bool sliver, required ThemeData theme,
    required double offset, required int rows}) async {
  final key = GlobalKey();
  final ctl = ScrollController(initialScrollOffset: offset);
  await tester.pumpWidget(MaterialApp(
    theme: theme,
    home: Scaffold(
      body: Center(
        child: RepaintBoundary(
          key: key,
          child: SizedBox(
            width: 360,
            height: 640,
            child: CustomScrollView(controller: ctl, slivers: [
              SliverPadding(
                padding: const EdgeInsets.all(Gap.md),
                sliver: SliverMainAxisGroup(slivers: [
                  const SliverToBoxAdapter(child: SizedBox(height: 40)),
                  if (sliver)
                    DsSliverGroup(itemCount: rows, itemBuilder: (_, i) => _row(i))
                  else
                    SliverToBoxAdapter(
                        child: DsGroup(
                            margin: EdgeInsets.zero,
                            children: [for (var i = 0; i < rows; i++) _row(i)])),
                ]),
              ),
            ]),
          ),
        ),
      ),
    ),
  ));
  await tester.pump();
  final ro = key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
  final bytes = await tester.runAsync(() async {
    final img = await ro.toImage();
    final b = await img.toByteData(format: ui.ImageByteFormat.rawRgba);
    img.dispose();
    return b!.buffer.asUint8List().toList();
  });
  ctl.dispose();
  return bytes!;
}

void main() {
  tearDown(() => DsPerf.debugLite = null);

  for (final lite in [true, false]) {
    for (final dark in [false, true]) {
      for (final offset in [0.0, 300.0]) {
        testWidgets(
            'DsSliverGroup == DsGroup pixel for pixel (lite=$lite dark=$dark offset=$offset)',
            (tester) async {
          DsPerf.debugLite = lite;
          final theme = dark ? AssistoTheme.dark : AssistoTheme.light;
          final a = await _shot(tester, sliver: false, theme: theme, offset: offset, rows: 14);
          final b = await _shot(tester, sliver: true, theme: theme, offset: offset, rows: 14);
          expect(a.length, b.length);
          // a real picture (card, shadow, text), not a blank frame
          final colours = <int>{
            for (var i = 0; i + 3 < a.length; i += 4)
              a[i] << 24 | a[i + 1] << 16 | a[i + 2] << 8 | a[i + 3]
          };
          expect(colours.length, greaterThan(20));
          var diff = 0;
          for (var i = 0; i < a.length; i++) {
            if (a[i] != b[i]) diff++;
          }
          expect(diff, 0, reason: '$diff bytes differ');
        });
      }
    }
  }

  test('glyph warm-up covers every Arabic letter and mark of the Uthmani text', () {
    final d = realQuranData();
    final warm = QuranGlyphWarmup.pieces(d).join().runes.toSet();
    final used = d.uthmani.join().runes.where((r) => r >= 0x0600 && r <= 0x06FF).toSet();
    expect(used.difference(warm), isEmpty);
    // short pieces: each one is a small raster job
    expect(QuranGlyphWarmup.pieces(d).every((p) => p.length < 400), isTrue);
  });

  testWidgets('sura list: only the rows on screen are built; the last sura still reachable',
      (tester) async {
    SharedPreferences.setMockInitialValues({});
    preloadRealQuran();
    final app = gallery.galleryStub(lang: 'en', mode: FakeMode.data);
    await tester.binding.setSurfaceSize(const Size(400, 900));
    addTearDown(() => tester.binding.setSurfaceSize(null));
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
        home: const QuranScreen(),
      ),
    ));
    for (var i = 0; i < 6; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(find.byKey(const Key('quran-sura-1')), findsOneWidget);
    final built = find.byWidgetPredicate(
        (w) => w.key is ValueKey<String> && '${(w.key as ValueKey<String>).value}'.startsWith('quran-sura-'),
        skipOffstage: false);
    expect(built.evaluate().length, lessThan(30));
    expect(find.byKey(const Key('quran-sura-114'), skipOffstage: false), findsNothing);
    await tester.scrollUntilVisible(find.byKey(const Key('quran-sura-114')), 600,
        scrollable: find.descendant(
            of: find.byKey(const Key('quran-suras')), matching: find.byType(Scrollable)).first);
    expect(find.byKey(const Key('quran-sura-114')), findsOneWidget);
  });
}
