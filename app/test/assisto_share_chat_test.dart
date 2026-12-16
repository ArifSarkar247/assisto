// Assisto Share — inside a real My Circle group chat: the bot's E2E message
// with content_type "card" is drawn as a Share card (never raw JSON), the
// pinned VIP offer stays in view above the messages, a "card" message this
// build cannot read becomes an honest plain card, and normal text is untouched.
import 'dart:convert';

import 'package:assisto/api.dart';
import 'package:assisto/assisto_share/share_card_view.dart';
import 'package:assisto/crypto/e2e.dart';
import 'package:assisto/crypto/plain_cache.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/messaging/outbox.dart';
import 'package:assisto/screens/circle_group_chat_screen.dart';
import 'package:assisto/state.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

final _e2e = SoftwareE2E();

class _Api extends ApiClient {
  _Api() {
    token = 'test';
  }
  final Map<String, Object> replies = {};
  final gets = <String>[];

  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    gets.add(path);
    final r = replies[path] ?? replies[path.split('?').first] ?? const {};
    return Map<String, dynamic>.from(r as Map);
  }

  @override
  Future<Map<String, dynamic>> postJson(String path,
          [Map<String, dynamic> body = const {}]) async =>
      {};

  @override
  Future<Map<String, dynamic>> postJsonRaw(String path,
          [Map<String, dynamic> body = const {}]) async =>
      {'_status': 200};
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    PlainCache.instance.resetForTests();
    Outbox.instance.stop();
    ShareCardView.refreshAll();
  });

  testWidgets('bot card messages render as Share cards; pinned VIP offer in view',
      (tester) async {
    final me = _e2e.generateIdentity();
    final bot = _e2e.generateIdentity();
    Map<String, dynamic> msg(int id, String ct, String text, {bool pinned = false}) {
      final c = _e2e.encrypt(self: bot, recipientPublicKey: me.publicKey, plaintext: text);
      return {
        'id': id,
        'sender_id': 9,
        'mine': false,
        'content_type': ct,
        'pinned': pinned,
        'created_at': DateTime(2026, 12, 16, 9, id).toIso8601String(),
        'per_recipient': {
          '1': {'ciphertext': c.ciphertextB64, 'nonce': c.nonceB64}
        },
        'sender_key_id': bot.keyId,
        'scheme': c.scheme,
      };
    }

    String env(Map<String, dynamic> card) =>
        jsonEncode({'type': 'card', 'v': 1, 'card_id': card['id'], 'card': card});

    final api = _Api();
    api.replies['/circle/groups/77/members'] = {
      'results': [
        {'id': 1, 'user_id': 1, 'name': 'Me', 'is_self': true, 'public_key': ''},
        {'id': 9, 'user_id': 9, 'name': 'Assisto Share Bot', 'public_key': bot.publicKeyB64},
      ]
    };
    api.replies['/circle/groups/77/messages'] = {
      'results': [
        msg(1, 'card', env({
          'id': 3,
          'kind': 'vip_offer',
          'title': 'Assisto Share VIP offer',
          'disclaimer': 'Not investment advice.',
          'actions': [],
        }), pinned: true),
        msg(2, 'card', env({
          'id': 5,
          'kind': 'signal',
          'title': 'GP - Buy setup',
          'levels': {'side': 'buy', 'entry': 312.5, 'stop_loss': 300, 'target': 340},
          'disclaimer': 'Not investment advice.',
          'state_url': '/api/v1/share/cards/5',
        })),
        msg(3, 'card', '{not json'),
        msg(4, 'text', 'Good morning everyone'),
      ],
    };
    api.replies['/share/vip'] = {'active': false, 'can_buy': false, 'price': {'credits': null}};

    await tester.binding.setSurfaceSize(const Size(420, 1400));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(ChangeNotifierProvider<AppState>.value(
      value: AppState()..api = api,
      child: MaterialApp(
        locale: const Locale('en'),
        supportedLocales: AppLocalizations.supportedLocales,
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        home: CircleGroupChatScreen(
            group: const {'id': 77, 'name': 'Assisto Share Market Analysis', 'my_member_id': 1},
            identity: me),
      ),
    ));
    for (var i = 0; i < 30; i++) {
      await tester.pump(const Duration(milliseconds: 50));
    }
    expect(find.byType(ShareCardView), findsWidgets);
    expect(find.text('GP - Buy setup'), findsOneWidget);
    // pinned VIP offer: above the list AND in the history
    expect(find.byKey(const ValueKey('share-pin-1')), findsOneWidget);
    expect(find.text('Assisto Share VIP offer'), findsNWidgets(2));
    // unreadable card -> honest plain card, never raw JSON
    expect(find.byKey(const ValueKey('share-card-plain')), findsOneWidget);
    expect(find.textContaining('{not json'), findsNothing);
    expect(find.textContaining('"type"'), findsNothing);
    expect(find.text('Good morning everyone', findRichText: true), findsOneWidget);
    // the card asked the server for its current state
    expect(api.gets, contains('/share/cards/5'));
    // collapse the pinned card
    await tester.tap(find.byKey(const ValueKey('share-pin-toggle')));
    await tester.pump();
    expect(find.byKey(const ValueKey('share-pin-1')), findsNothing);
    await tester.pumpWidget(const SizedBox());
    await tester.pump(const Duration(seconds: 1));
  });
}
