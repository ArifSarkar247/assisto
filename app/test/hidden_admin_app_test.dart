// hidden-admin (b385, owner 7 Dec): a hidden admin's PERSONAL account gets
// 403 {"detail": "use_official_profile"} for writes in an official
// community's group chats. The app must not crash, must not keep sending
// "seen" (no error loop), and shows a short how-to-post note instead of the
// composer.
import 'package:assisto/api.dart';
import 'package:assisto/crypto/e2e.dart';
import 'package:assisto/halaladz/hidden_admin.dart';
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
final _me = _e2e.generateIdentity();
final _peer = _e2e.generateIdentity();

ApiException _refusal() => ApiException('use_official_profile', 403, null, null,
    const {'detail': 'use_official_profile'});

class _Api extends ApiClient {
  _Api() {
    token = 'test';
  }
  final calls = <(String, String)>[];
  int msgId = 101;

  int posts(String path) =>
      calls.where((c) => c.$1 == 'POST' && c.$2 == path).length;

  Map<String, dynamic> _peerMsg(int id) => {
        'id': id,
        'sender_id': 2,
        'mine': false,
        'content_type': 'text',
        'created_at': DateTime.now().toUtc().toIso8601String(),
        'per_recipient': null,
        ..._e2e
            .encrypt(
                self: _peer, recipientPublicKey: _me.publicKey, plaintext: 'Hi $id')
            .toEnvelopeFields(),
      };

  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    calls.add(('GET', path));
    final p = path.split('?').first;
    if (p == '/circle/groups/7/members') {
      return {
        'results': [
          {'id': 1, 'user_id': 1, 'name': 'Me', 'is_self': true,
            'public_key': _me.publicKeyB64},
          {'id': 2, 'user_id': 2, 'name': 'Team', 'public_key': _peer.publicKeyB64},
        ]
      };
    }
    if (p == '/circle/groups/7/messages') {
      // a NEW message on every read: a normal chat would mark it seen
      return {
        'results': [for (var i = 101; i <= msgId; i++) _peerMsg(i)]
      };
    }
    return const {};
  }

  @override
  Future<Map<String, dynamic>> postJson(String path,
      [Map<String, dynamic> body = const {}]) async {
    calls.add(('POST', path));
    if (path.startsWith('/circle/groups/7/')) throw _refusal();
    return const {};
  }
}

const _group7 = {
  'id': 7,
  'name': 'Help and questions',
  'my_member_id': 1,
  'my_role': 'admin',
};

Future<_Api> _open(WidgetTester tester, String lang) async {
  final api = _Api();
  await tester.binding.setSurfaceSize(const Size(400, 900));
  final app = AppState()..api = api;
  await tester.pumpWidget(ChangeNotifierProvider<AppState>.value(
    value: app,
    child: MaterialApp(
      locale: Locale(lang),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: CircleGroupChatScreen(group: Map.of(_group7), identity: _me),
    ),
  ));
  for (var i = 0; i < 8; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
  return api;
}

Future<void> _dispose(WidgetTester tester) async {
  await tester.pumpWidget(const SizedBox());
  await tester.pump(const Duration(seconds: 1));
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    Outbox.instance.stop();
  });

  test('isUseOfficialProfile: only the 403 use_official_profile refusal', () {
    expect(isUseOfficialProfile(_refusal()), isTrue);
    expect(isUseOfficialProfile(ApiException('use_official_profile', 400)), isFalse);
    expect(isUseOfficialProfile(ApiException('forbidden', 403)), isFalse);
    expect(isUseOfficialProfile(StateError('x')), isFalse);
  });

  for (final lang in ['en', 'bn']) {
    testWidgets('hidden admin ($lang): note instead of composer, "seen" sent once',
        (tester) async {
      final t = await AppLocalizations.delegate.load(Locale(lang));
      final api = await _open(tester, lang);
      expect(tester.takeException(), isNull);
      expect(api.posts('/circle/groups/7/seen'), 1);
      expect(find.byKey(const Key('hiddenAdminNote')), findsOneWidget);
      expect(find.text(t.hiddenAdminUseOfficial), findsOneWidget);
      expect(find.text(t.circleGroupOnlyAdminsPost), findsNothing);
      // new messages keep arriving through the poll: still no more "seen"
      for (var i = 0; i < 3; i++) {
        api.msgId++;
        await tester.pump(const Duration(seconds: 9));
        await tester.pump(const Duration(milliseconds: 200));
      }
      expect(api.calls.where((c) => c.$2.startsWith('/circle/groups/7/messages')).length,
          greaterThan(1));
      expect(api.posts('/circle/groups/7/seen'), 1);
      expect(find.byKey(const Key('hiddenAdminNote')), findsOneWidget);
      expect(tester.takeException(), isNull);
      await _dispose(tester);
    });
  }
}
