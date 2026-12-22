// aichat-reliab (board row 1, reliability): a stream that breaks after the
// first sentences is NOT shown as the whole answer — the app asks /send with
// the same client id (the server replays the saved answer, charged once); a
// regenerate tells the server which answer it replaces (a repeated tap after
// a lost reply is replayed, not paid twice). bn + en.
import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/screens/ai_chat_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';

import 'fake_api.dart';

class _Api extends FakeApi {
  _Api({String lang = 'en'}) : super(mode: FakeMode.data, lang: lang);

  final ctl = StreamController<Map<String, dynamic>>();
  final streamIds = <String?>[];
  final sendIds = <String?>[];
  final regenExtras = <Map<String, Object?>>[];
  String sendText = '';

  @override
  Future<Map<String, dynamic>> chatStatus() async =>
      {'ai_available': true, 'reason': null, 'free': []};

  @override
  Future<Map<String, dynamic>> chatCreateSession({String? title}) async =>
      {'id': 78, 'title': ''};

  @override
  Stream<Map<String, dynamic>> chatStream(String sessionId, String text,
      {String? clientId}) {
    streamIds.add(clientId);
    return ctl.stream;
  }

  @override
  Future<Map<String, dynamic>> chatSend(String sessionId, String text,
      {String? clientId}) async {
    sendIds.add(clientId);
    return ApiClient.flattenChatReply({
      'message': {
        'id': 777,
        'role': 'assistant',
        'text': sendText,
        'meta': {'source': 'ai', 'credits': 1, 'cut': true, 'continue_free': true},
      },
      'cards': [],
      'replayed': true,
    });
  }

  @override
  Future<Map<String, dynamic>> chatRegenerate(String sessionId, {String? edit}) async {
    regenExtras.add(Map<String, Object?>.from(chatExtra));
    return ApiClient.flattenChatReply({
      'message': {'id': 778, 'role': 'assistant', 'text': sendText,
        'meta': {'source': 'ai', 'credits': 1}},
      'cards': [],
    });
  }
}

AppState _stub(ApiClient api, String lang) {
  final s = AppState();
  s.api = api;
  s.user = AppUser(
      id: 1, name: 'Rahim', phone: '01700000000', email: '', autonomyLevel: 2,
      language: lang);
  s.locale = Locale(lang);
  s.loading = false;
  return s;
}

Widget _app(AppState s, String lang) => ChangeNotifierProvider<AppState>.value(
      value: s,
      child: MaterialApp(
        locale: Locale(lang),
        supportedLocales: AppLocalizations.supportedLocales,
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        theme: AssistoTheme.light,
        home: const Scaffold(body: AiChatScreen()),
      ),
    );

Finder _sees(String s) => find.byWidgetPredicate((w) {
      if (w is Text) return (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s);
      if (w is RichText) return w.text.toPlainText().contains(s);
      if (w is SelectableText) return (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s);
      return false;
    });

Future<void> _settle(WidgetTester tester, [int n = 8]) async {
  for (var i = 0; i < n; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

Future<_Api> _open(WidgetTester tester, String lang) async {
  tester.view.physicalSize = const Size(400 * 3, 860 * 3);
  tester.view.devicePixelRatio = 3;
  addTearDown(tester.view.reset);
  final api = _Api(lang: lang);
  await tester.pumpWidget(_app(_stub(api, lang), lang));
  await _settle(tester);
  await tester.enterText(find.byType(TextField), 'plan');
  await tester.pump();
  await tester.tap(find.byTooltip(lookupAppLocalizations(Locale(lang)).aichatSend));
  await _settle(tester, 3);
  return api;
}

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  for (final lang in ['en', 'bn']) {
    final first = lang == 'bn' ? 'সংক্ষেপে: আজই শুরু করা যায়।' : 'In short: you can start today.';
    final last = lang == 'bn' ? 'পরের ধাপ: আজ জায়গা দেখুন।' : 'Next step: see the spot today.';

    for (final how in ['closed', 'error']) {
      testWidgets('[$lang] stream $how after the first sentence -> the saved answer via /send, same client id',
          (tester) async {
        final api = await _open(tester, lang);
        api.sendText = '$first\n\n$last';
        api.ctl.add(ApiClient.chatSseRecord('token', jsonEncode({'chunk': first})));
        await _settle(tester, 3);
        expect(_sees(first), findsWidgets);
        if (how == 'error') {
          api.ctl.addError(Exception('connection reset'));
        }
        await api.ctl.close();
        await _settle(tester);
        expect(api.sendIds, hasLength(1));                  // asked once more
        expect(api.sendIds.single, api.streamIds.single);   // same id -> replay, no 2nd charge
        expect(_sees(last), findsWidgets);                   // the whole answer
        expect(find.byKey(const ValueKey('aichat_continue')), findsOneWidget); // cut -> Continue
        expect(tester.takeException(), isNull);
      });
    }

    testWidgets('[$lang] a finished stream is not asked again', (tester) async {
      final api = await _open(tester, lang);
      api.ctl.add(ApiClient.chatSseRecord('token', jsonEncode({'chunk': first})));
      api.ctl.add(ApiClient.chatSseRecord('done', jsonEncode({
        'message_id': 501, 'cards': [], 'source': 'ai', 'text': first,
        'meta': {'source': 'ai', 'credits': 1}})));
      await api.ctl.close();
      await _settle(tester);
      expect(api.sendIds, isEmpty);
      expect(_sees(first), findsWidgets);
    });

    testWidgets('[$lang] regenerate names the answer it replaces', (tester) async {
      final api = await _open(tester, lang);
      api.sendText = last;
      api.ctl.add(ApiClient.chatSseRecord('done', jsonEncode({
        'message_id': 501, 'cards': [], 'source': 'ai', 'text': first,
        'meta': {'source': 'ai', 'credits': 1}})));
      await api.ctl.close();
      await _settle(tester);
      final regen = find.text(lookupAppLocalizations(Locale(lang)).aichatRegenerate);
      await tester.ensureVisible(regen.last);
      await tester.tap(regen.last);
      await _settle(tester);
      expect(api.regenExtras, hasLength(1));
      expect(api.regenExtras.single['replaces'], '501');
      expect(_sees(last), findsWidgets);
      expect(tester.takeException(), isNull);
    });
  }
}
