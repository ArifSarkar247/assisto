// e2e-48-50: the message long-press sheet at 200% text in Bangla on a
// 360-dp phone — the quick-reaction strip overflowed by 117 px (emulator).
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/widgets/circle_message_actions.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('reaction strip fits at 200% Bangla on a narrow phone', (tester) async {
    tester.view.physicalSize = const Size(1080, 2340);
    tester.view.devicePixelRatio = 3.0; // 360 x 780 dp
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MaterialApp(
      locale: const Locale('bn'),
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      supportedLocales: AppLocalizations.supportedLocales,
      builder: (c, child) => MediaQuery(
          data: MediaQuery.of(c).copyWith(textScaler: const TextScaler.linear(2.0)),
          child: child!),
      home: Builder(
        builder: (ctx) => Scaffold(
          body: Center(
            child: TextButton(
              onPressed: () => showCircleMessageActions(ctx,
                  mine: false,
                  canEdit: false,
                  isStarred: false,
                  isPinned: false,
                  canDeleteEveryone: false,
                  onReact: (_) {},
                  protectedContent: true),
              child: const Text('open'),
            ),
          ),
        ),
      ),
    ));
    await tester.tap(find.text('open'));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    expect(find.byKey(const Key('c3-react-more')), findsOneWidget);
  });
}
