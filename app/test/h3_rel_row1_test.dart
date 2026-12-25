// h3-rel row 1 (AI chat, privacy): a chat the user deletes leaves nothing
// on this phone either.
//
// Found 24 Dec (each failed before the fix):
// 1. Deleting a chat (chats page or the history sheet) removed it on the
//    server but kept the phone's offline copy (up to 60 messages) under
//    aichat_cache_v1_<id> for ever.
// 2. A chat deleted on ANOTHER phone (server 404) was shown from that
//    offline copy as if it still existed.
// 3. Deleting the chat that is open in the history sheet left it on screen;
//    the next message went to a deleted chat.
// 4. Sign-out / account swap did not wipe the offline chat copies.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/screens/ai_chat_screen.dart';
import 'package:assisto/screens/assisto_chats_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';

import 'fake_api.dart';

const _copy =
    '[{"id":1,"role":"user","text":"private question","meta":{}},'
    '{"id":2,"role":"assistant","text":"private answer","meta":{"source":"brain"}}]';

class _Api extends FakeApi {
  _Api() : super(mode: FakeMode.data, lang: 'en');

  bool gone = false; // the server says 404 for the transcript

  @override
  Future<Map<String, dynamic>> chatStatus() async => {
    'ai_available': true,
    'reason': null,
    'free': [],
  };

  @override
  Future<List<Map<String, dynamic>>> chatMessages(String sessionId) async {
    if (gone) throw ApiException('Not found.', 404);
    return [
      {'id': 1, 'role': 'user', 'text': 'private question', 'meta': {}},
      {
        'id': 2,
        'role': 'assistant',
        'text': 'private answer',
        'meta': {'source': 'brain'},
      },
    ];
  }
}

AppState _stub(FakeApi api) {
  final s = AppState();
  s.api = api;
  s.user = AppUser(
    id: 1,
    name: 'Arif',
    phone: '01700000000',
    email: '',
    autonomyLevel: 2,
    language: 'en',
  );
  s.locale = const Locale('en');
  s.loading = false;
  return s;
}

Widget _app(AppState s, Widget child) => ChangeNotifierProvider<AppState>.value(
  value: s,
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
    home: child,
  ),
);

Future<void> _settle(WidgetTester tester, [int n = 12]) async {
  for (var i = 0; i < n; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

Future<void> _phone(WidgetTester tester) async {
  tester.view.physicalSize = const Size(400 * 3, 860 * 3);
  tester.view.devicePixelRatio = 3;
  addTearDown(tester.view.reset);
}

AppLocalizations _t() => lookupAppLocalizations(const Locale('en'));

Future<String?> _stored(String k) async => (await SharedPreferences.getInstance()).getString(k);

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    Settings.resetForTest();
  });

  test('sign-out / account swap wipes the offline AI chat copies', () {
    for (final k in ['aichat_cache_v1_9', 'aichat_cache_v1_123']) {
      expect(kAccountLocalPrefixes.any(k.startsWith), isTrue, reason: k);
    }
  });

  testWidgets('chats page: Delete removes the phone copy of THAT chat only', (tester) async {
    await _phone(tester);
    await Settings.setString('aichat_cache_v1_12', _copy);
    await Settings.setString('aichat_cache_v1_1', _copy);
    final api = _Api();
    await tester.pumpWidget(_app(_stub(api), const AssistoChatsScreen()));
    await _settle(tester);
    await tester.tap(find.byKey(const ValueKey('chat_menu_12')));
    await _settle(tester, 5);
    await tester.tap(find.text(_t().aichatDelete).last);
    await _settle(tester, 5);
    await tester.tap(find.widgetWithText(FilledButton, _t().aichatDelete));
    await _settle(tester, 5);
    expect(api.chatCalls, contains('delete:12'));
    expect(await _stored('aichat_cache_v1_12'), isNull); // was kept for ever
    expect(await _stored('aichat_cache_v1_1'), _copy); // chat 1 is not chat 12
  });

  testWidgets('a chat deleted on another phone (404) is never shown from the copy', (tester) async {
    await _phone(tester);
    await Settings.setString('aichat_cache_v1_9', _copy);
    final api = _Api()..gone = true;
    await tester.pumpWidget(
      _app(_stub(api), const AiChatScreen(initialSession: {'id': 9, 'title': 'Spending'})),
    );
    await _settle(tester);
    expect(find.text('private answer'), findsNothing);
    expect(find.byKey(const ValueKey('aichat_offline_strip')), findsNothing);
    expect(find.text(_t().aichatLoadFailed), findsOneWidget);
    expect(await _stored('aichat_cache_v1_9'), isNull);
  });

  testWidgets('no network (not a 404) still shows the honest offline copy', (tester) async {
    await _phone(tester);
    await Settings.setString('aichat_cache_v1_9', _copy);
    final api = _OfflineApi();
    await tester.pumpWidget(
      _app(_stub(api), const AiChatScreen(initialSession: {'id': 9, 'title': 'Spending'})),
    );
    await _settle(tester);
    expect(find.byKey(const ValueKey('aichat_offline_strip')), findsOneWidget);
    expect(find.text('private answer'), findsOneWidget);
    expect(await _stored('aichat_cache_v1_9'), isNotNull);
  });

  testWidgets('history sheet: deleting the OPEN chat clears it from the screen + phone', (
    tester,
  ) async {
    await _phone(tester);
    final api = _Api();
    await tester.pumpWidget(
      _app(
        _stub(api),
        const AiChatScreen(initialSession: {'id': 13, 'title': 'Write a shop offer post'}),
      ),
    );
    await _settle(tester);
    expect(find.text('private answer'), findsOneWidget);
    expect(await _stored('aichat_cache_v1_13'), isNotNull); // the offline copy was made
    await tester.tap(find.byIcon(Icons.history_rounded));
    await _settle(tester);
    final menu = find.descendant(
      of: find.widgetWithText(ListTile, 'Write a shop offer post'),
      matching: find.byType(PopupMenuButton<String>),
    );
    await tester.tap(menu.first);
    await _settle(tester, 5);
    await tester.tap(find.text(_t().aichatDelete).last);
    await _settle(tester, 5);
    await tester.tap(find.widgetWithText(FilledButton, _t().aichatDelete));
    await _settle(tester, 5);
    expect(api.chatCalls, contains('delete:13'));
    expect(await _stored('aichat_cache_v1_13'), isNull);
    expect(find.text('private answer'), findsNothing); // was still on screen
  });
}

class _OfflineApi extends _Api {
  @override
  Future<List<Map<String, dynamic>>> chatMessages(String sessionId) async =>
      throw Exception('offline');
}
