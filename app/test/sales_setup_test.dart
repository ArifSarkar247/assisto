// sales-setup (mockup 81; owner yes inbox 031): the 5-minute AI sales shop
// setup page over a fake source. Nothing is saved before "See what I
// understood" + Save; "Later" skips; progress; delivery fields compose one
// answer; honest error text; Bangla + dark + 200% without overflow.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/api.dart';
import 'package:assisto/bizai/sales_setup_screen.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/theme.dart';

class _Fake implements SalesSetupSource {
  final order = ['delivery', 'address', 'hours', 'payment', 'returns'];
  final answered = <String>[];
  final skipped = <String>[];
  final saves = <String>[];
  final previews = <String>[];

  Map<String, dynamic> _st() {
    final todo = [...order.where((k) => !answered.contains(k) && !skipped.contains(k)), ...skipped];
    return {
      'answered': answered,
      'skipped': skipped,
      'total': 5,
      'done': answered.length,
      'next': todo.isEmpty ? null : todo.first,
      'question': todo.isEmpty ? null : 'Question about ${todo.first}',
      'complete': todo.isEmpty,
    };
  }

  @override
  Future<Map<String, dynamic>> state() async => _st();

  @override
  Future<Map<String, dynamic>> preview(String key, String text) async {
    previews.add('$key|$text');
    if (key == 'delivery' && !RegExp(r'\d').hasMatch(text)) {
      throw ApiException('no_amount', 400, null, 'no_amount');
    }
    return {'ok': true, 'preview': 'P:$text'};
  }

  @override
  Future<Map<String, dynamic>> save(String key, String text) async {
    saves.add('$key|$text');
    if (text == 'later') {
      skipped.add(key);
    } else {
      skipped.remove(key);
      answered.add(key);
    }
    return {'ok': true, 'saved': 'S:$text', 'state': _st()};
  }
}

Widget _app(Widget home, {String lang = 'en', bool dark = false, double scale = 1}) => MaterialApp(
      locale: Locale(lang),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: AssistoTheme.light,
      darkTheme: AssistoTheme.dark,
      themeMode: dark ? ThemeMode.dark : ThemeMode.light,
      builder: (ctx, w) =>
          MediaQuery(data: MediaQuery.of(ctx).copyWith(textScaler: TextScaler.linear(scale)), child: w!),
      home: home,
    );

void main() {
  testWidgets('delivery: Save only after the preview; nothing saved before', (tester) async {
    final f = _Fake();
    await tester.pumpWidget(_app(SalesSetupScreen(source: f)));
    await tester.pumpAndSettle();
    expect(find.text('Question 1 of 5'), findsOneWidget);
    final save = tester.widget<FilledButton>(
        find.descendant(of: find.byKey(const ValueKey('ss-save')), matching: find.byType(FilledButton)).first);
    expect(save.onPressed, isNull); // no preview yet -> cannot save
    await tester.enterText(find.byKey(const ValueKey('ss-inside')), '60');
    await tester.enterText(find.byKey(const ValueKey('ss-outside')), '120');
    await tester.tap(find.byKey(const ValueKey('ss-check')));
    await tester.pumpAndSettle();
    expect(f.previews, ['delivery|inside 60, outside 120']);
    expect(f.saves, isEmpty);
    expect(find.byKey(const ValueKey('ss-preview')), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('ss-save')));
    await tester.pumpAndSettle();
    expect(f.saves, ['delivery|inside 60, outside 120']);
    expect(find.text('Question 2 of 5'), findsOneWidget);
    expect(find.byKey(const ValueKey('ss-answer')), findsOneWidget);
  });

  testWidgets('Later skips and the question comes back at the end; complete line', (tester) async {
    final f = _Fake();
    await tester.pumpWidget(_app(SalesSetupScreen(source: f)));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('ss-later')));
    await tester.pumpAndSettle();
    expect(f.saves, ['delivery|later']);
    expect(find.text('Question about address'), findsOneWidget);
    for (final k in ['address', 'hours', 'payment', 'returns']) {
      await tester.enterText(find.byKey(const ValueKey('ss-answer')), 'answer for $k');
      await tester.tap(find.byKey(const ValueKey('ss-check')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('ss-save')));
      await tester.pumpAndSettle();
    }
    expect(find.text('Question about delivery'), findsOneWidget); // the skipped one is back
    await tester.enterText(find.byKey(const ValueKey('ss-inside')), '50');
    await tester.tap(find.byKey(const ValueKey('ss-check')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('ss-save')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('ss-done')), findsOneWidget);
  });

  testWidgets('honest error when no amount was written', (tester) async {
    final f = _Fake();
    await tester.pumpWidget(_app(SalesSetupScreen(source: f)));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('ss-check')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('ss-error')), findsOneWidget);
    expect(find.textContaining('No amount found'), findsOneWidget);
    expect(f.saves, isEmpty);
  });

  testWidgets('Bangla, dark, 200% text: no overflow, Bangla digits', (tester) async {
    await tester.binding.setSurfaceSize(const Size(360, 800));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(_app(SalesSetupScreen(source: _Fake()), lang: 'bn', dark: true, scale: 2));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    final p = tester.widget<Text>(find.byKey(const ValueKey('ss-progress'))).data!;
    expect(RegExp(r'[0-9]').hasMatch(p), isFalse, reason: p);
  });
}
