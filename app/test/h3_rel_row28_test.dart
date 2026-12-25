// h3-rel row 28 (CV builder, reliability): ONE CV on the server, however
// the user taps.
//
// Found 24 Dec (failed before the fix):
// 1. Save, then Export (or Back -> Save) before the first answer came: both
//    saves found no CV row yet and each created one — two CVs on the server
//    (the print page / PDF then used the other one).
// 2. The first create carried no Idempotency-Key, so a create whose answer
//    was lost and was sent again could not be recognised by the server.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/feature_flags.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/screens/cv_builder_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';

import 'fake_api.dart';

class _Api extends FakeApi {
  _Api() : super(lang: 'en');
  final rows = <Map<String, dynamic>>[];
  final keys = <String?>[];
  int creates = 0;
  Completer<void>? gate; // holds the first create's answer

  @override
  Future<List<Map<String, dynamic>>> listItems(String path) async {
    if (path == 'cv') return [for (final r in rows) Map.of(r)];
    return super.listItems(path);
  }

  @override
  Future<Map<String, dynamic>> createItemOnce(String path, Map<String, dynamic> body, String key) {
    if (path == 'cv') keys.add(key);
    return super.createItemOnce(path, body, key);
  }

  @override
  Future<Map<String, dynamic>> createItem(String path, Map<String, dynamic> body) async {
    if (path != 'cv') return super.createItem(path, body);
    creates++;
    final g = gate;
    if (g != null) await g.future;
    final row = {'id': 500 + creates, ...body};
    rows.add(row);
    return row;
  }

  @override
  Future<void> updateItem(String path, int id, Map<String, dynamic> body) async {
    if (path != 'cv') return super.updateItem(path, id, body);
  }
}

Future<void> _settle(WidgetTester tester, [int n = 12]) async {
  for (var i = 0; i < n; i++) {
    await tester.pump(const Duration(milliseconds: 60));
  }
}

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));
  tearDown(() => FeatureFlags.instance.debugOverride = null);

  testWidgets('Save then Export before the answer = ONE CV, with a create key', (tester) async {
    tester.view.physicalSize = const Size(360 * 3, 2400 * 3);
    tester.view.devicePixelRatio = 3.0;
    addTearDown(tester.view.reset);
    FeatureFlags.instance.debugOverride = {'career_plus': true};
    final api = _Api()..gate = Completer<void>();
    final s = AppState()
      ..api = api
      ..user = AppUser(
        id: 1,
        name: 'A',
        phone: '01712345678',
        email: '',
        autonomyLevel: 2,
        language: 'en',
      )
      ..locale = const Locale('en')
      ..loading = false
      ..online = true;
    await tester.pumpWidget(
      ChangeNotifierProvider<AppState>.value(
        value: s,
        child: MaterialApp(
          locale: const Locale('en'),
          theme: AssistoTheme.light,
          supportedLocales: AppLocalizations.supportedLocales,
          localizationsDelegates: const [
            AppLocalizations.delegate,
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
          home: const CvBuilderScreen(),
        ),
      ),
    );
    await _settle(tester);
    final en = AppLocalizations.of(tester.element(find.byType(CvBuilderScreen)));
    if (find.text(en.cvStart).evaluate().isNotEmpty) {
      await tester.tap(find.text(en.cvStart));
      await _settle(tester);
    }
    await tester.enterText(find.byType(TextField).first, 'Nusrat Jahan');
    await _settle(tester, 4);

    await tester.tap(find.byType(FloatingActionButton)); // Save (answer held)
    await _settle(tester, 4);
    await tester.tap(find.text(en.crrCvExportAction)); // Export saves first
    await _settle(tester, 4);
    api.gate!.complete();
    await _settle(tester);

    expect(api.creates, 1); // before: 2 CVs on the server
    expect(api.rows.length, 1);
    expect(api.keys, isNotEmpty); // before: no Idempotency-Key at all
    expect(api.keys.toSet().length, 1);
    expect(RegExp(r'^[A-Za-z0-9._:\-]{8,64}$').hasMatch(api.keys.first!), isTrue);
  });
}
