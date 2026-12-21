// reality cc5 (runs 50843822598 / 50883381516): after reply + edit, the
// long-press menu of my edited message must still offer Delete for everyone.
// Runs under the LIVE binding the reality flows use (integration_test). The
// menu route is pushed while the finger is down, so the Navigator cancels that
// pointer with a framework-made PointerCancelEvent; the live binding drops
// such "device" events unless shouldPropagateDevicePointerEvents is on, which
// leaves the bubble's long-press recognizer stuck (a second press on the same
// bubble then does nothing — only in tests; a phone delivers the cancel).
import 'package:assisto/api.dart';
import 'package:assisto/crypto/e2e.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/messaging/outbox.dart';
import 'package:assisto/screens/circle_chat_screen.dart';
import 'package:assisto/state.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

final _e2e = SoftwareE2E();
final _me = _e2e.generateIdentity();
final _peer = _e2e.generateIdentity();

class _Api extends ApiClient {
  _Api() {
    token = 'test';
  }
  final Map<String, Object> replies = {};
  final calls = <(String, String, Map<String, dynamic>)>[];
  Map<String, dynamic> _answer(String path) {
    final r = replies[path] ?? replies[path.split('?').first] ?? const {};
    if (r is Map<String, dynamic> Function()) return r();
    return Map<String, dynamic>.from(r as Map);
  }

  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    calls.add(('GET', path, const {}));
    return _answer(path);
  }

  @override
  Future<Map<String, dynamic>> postJson(String path, [Map<String, dynamic> body = const {}]) async {
    calls.add(('POST', path, body));
    final r = replies['POST $path'];
    if (r is Map<String, dynamic> Function(Map<String, dynamic>)) return r(body);
    return _answer(path);
  }
}

void main() {
  LiveTestWidgetsFlutterBinding.ensureInitialized().shouldPropagateDevicePointerEvents = true;
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    Outbox.instance.stop();
  });
  testWidgets('reply, edit, then the long-press menu still offers Delete for everyone (reality cc5)', (tester) async {
    final en = await AppLocalizations.delegate.load(const Locale('en'));
    final api = _Api();
    final rows = <Map<String, dynamic>>[
      {
        'id': 1,
        'sender_id': 2,
        'mine': false,
        'content_type': 'text',
        'created_at': DateTime.now().subtract(const Duration(minutes: 1)).toUtc().toIso8601String(),
        ..._e2e.encrypt(self: _peer, recipientPublicKey: _me.publicKey, plaintext: 'Question').toEnvelopeFields(),
      }
    ];
    api.replies['/circle/keys/peer/5'] = {'public_key': _peer.publicKeyB64};
    api.replies['/circle/5/messages'] = () => <String, dynamic>{'results': rows, 'delete_window_min': 2880};
    api.replies['POST /circle/5/messages'] = (Map<String, dynamic> b) {
      rows.add({
        'id': 2,
        'sender_id': 1,
        'mine': true,
        'status': 'delivered',
        'content_type': 'text',
        'client_msg_id': b['client_msg_id'],
        'reply_to': b['reply_to'],
        'created_at': DateTime.now().toUtc().toIso8601String(),
        for (final k in ['ciphertext', 'nonce', 'sender_key_id', 'scheme']) if (b[k] != null) k: b[k],
      });
      return <String, dynamic>{'id': 2, 'ok': true};
    };
    api.replies['POST /circle/messages/2/edit'] = (Map<String, dynamic> b) {
      final r = rows.firstWhere((x) => x['id'] == 2);
      for (final k in ['ciphertext', 'nonce', 'sender_key_id', 'scheme']) {
        if (b[k] != null) r[k] = b[k];
      }
      r['edited_at'] = DateTime.now().toUtc().toIso8601String();
      return <String, dynamic>{'ok': true};
    };
    await tester.binding.setSurfaceSize(const Size(400, 800));
    final app = AppState()..api = api;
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
        home: CircleChatScreen(member: <String, dynamic>{
          'id': 5, 'name': 'Abul', 'relation': 'friend', 'state': 'accepted',
          'public_key': _peer.publicKeyB64,
        }, identity: _me),
      ),
    ));
    await tester.pump(const Duration(milliseconds: 500));
    Future<void> lp(String s) async {
      await tester.longPress(find.text(s, findRichText: true).last, warnIfMissed: false);
      await tester.pump(const Duration(milliseconds: 600));
    }
    Future<void> menu(String l) async {
      await tester.tap(find.text(l).last);
      await tester.pump(const Duration(milliseconds: 600));
    }
    await lp('Question');
    await menu(en.circleActionReply);
    await tester.tap(find.byType(TextField).last, warnIfMissed: false);
    await tester.pump();
    await tester.enterText(find.byType(TextField).last, 'Answer');
    await tester.pump();
    await tester.tap(find.byIcon(Icons.send_rounded));
    await tester.pump(const Duration(seconds: 3));
    await tester.pump(const Duration(seconds: 8));
    await lp('Answer');
    await menu(en.circleActionEdit);
    await tester.tap(find.byType(TextField).last, warnIfMissed: false);
    await tester.pump();
    await tester.enterText(find.byType(TextField).last, 'Answer edited');
    await tester.pump();
    await tester.tap(find.byTooltip(en.save).hitTestable());
    await tester.pump(const Duration(seconds: 3));
    await tester.pump(const Duration(seconds: 8));
    expect(api.calls.where((c) => c.$1 == 'POST').map((c) => c.$2), contains('/circle/messages/2/edit'));
    await lp('Answer edited');
    expect(find.text(en.circleActionDeleteEveryone), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    await tester.pump(const Duration(seconds: 1));
  });
}
