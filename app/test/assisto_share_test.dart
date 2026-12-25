// Assisto Share — the server-driven card renderer (docs/share_contract.md):
// every kind incl. unknown, disclaimer always, the admin review buttons
// (double tap, decided, 409, non-admin 403, offline + Try again), the edit
// sheet (buy / sell rule, Bangla digits, server field errors), state refresh,
// VIP card states (price not set / can buy / active) and 200% text.
import 'dart:async';
import 'dart:convert';

import 'package:assisto/api.dart';
import 'package:assisto/assisto_share/share_api.dart';
import 'package:assisto/assisto_share/share_card.dart';
import 'package:assisto/assisto_share/share_card_view.dart';
import 'package:assisto/assisto_share/share_join_banner.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/p3/assisto_card.dart' show cardFallback;
import 'package:assisto/push/push_payload.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeShareApi extends ShareApi {
  FakeShareApi() : super(ApiClient());

  final Map<String, ShareResult> states = {};
  final List<ShareResult> postReplies = [];
  final List<(String, Map<String, dynamic>)> posts = [];
  final List<String> gets = [];
  Completer<void>? gate; // holds a POST in flight

  @override
  Future<ShareResult> state(String url) async {
    gets.add(url);
    return states[shareApiPath(url)] ?? const ShareResult(0, {}); // offline
  }

  @override
  Future<ShareResult> post(String url, Map<String, dynamic> body) async {
    posts.add((shareApiPath(url), body));
    final g = gate;
    if (g != null) await g.future;
    return postReplies.isEmpty ? const ShareResult(0, {}) : postReplies.removeAt(0);
  }
}

// Bangla text built from code points (no Bangla letters in Dart source).
String bnDigits(String ascii) =>
    String.fromCharCodes(ascii.runes.map((r) => r >= 0x30 && r <= 0x39 ? 0x09E6 + r - 0x30 : r));
final String bnNotAdmin = String.fromCharCodes([0x09B6, 0x09C1, 0x09A7, 0x09C1, 0x0020, 0x0985, 0x09CD, 0x09AF, 0x09BE, 0x09A1, 0x09AE, 0x09BF, 0x09A8]);

Widget app(Widget child,
    {Locale locale = const Locale('en'), double scale = 1, Brightness b = Brightness.light}) {
  return MaterialApp(
    locale: locale,
    theme: ThemeData(brightness: b, useMaterial3: true),
    localizationsDelegates: const [
      AppLocalizations.delegate,
      GlobalMaterialLocalizations.delegate,
      GlobalWidgetsLocalizations.delegate,
      GlobalCupertinoLocalizations.delegate,
    ],
    supportedLocales: AppLocalizations.supportedLocales,
    home: Builder(
      builder: (ctx) => MediaQuery(
        data: MediaQuery.of(ctx).copyWith(textScaler: TextScaler.linear(scale)),
        child: Scaffold(body: SingleChildScrollView(child: child)),
      ),
    ),
  );
}

Map<String, dynamic> reviewCard({Map<String, dynamic>? decided, bool actions = true, String rule = 'buy_levels'}) => {
      'id': 7,
      'kind': 'admin_review',
      'title': 'GP - Buy setup',
      'badge': {'text': 'ADMIN', 'tone': 'admin'},
      'levels': {'side': 'buy', 'entry': 312.5, 'stop_loss': 300, 'target': 340, 'currency': 'Tk '},
      'disclaimer': 'Not investment advice.',
      'state_url': '/api/v1/share/cards/7',
      'decided': decided,
      'actions': actions
          ? [
              {'id': 'approve', 'type': 'post', 'style': 'primary', 'label_en': 'Approve', 'label_bn': 'A'},
              {'id': 'edit', 'type': 'edit_sheet', 'label_en': 'Edit'},
              {'id': 'reject', 'type': 'post', 'style': 'danger', 'label_en': 'Reject'},
            ]
          : [],
      'form': {
        'title_en': 'Edit levels',
        'rule': rule,
        'fields': [
          {'key': 'entry', 'label_en': 'Entry', 'type': 'number', 'value': 312.5, 'required': true},
          {'key': 'stop_loss', 'label_en': 'Stop loss', 'type': 'number', 'value': 300.0, 'required': true},
          {'key': 'target', 'label_en': 'Target', 'type': 'number', 'value': 340.0, 'required': true},
          {'key': 'note', 'label_en': 'Note', 'type': 'text', 'value': '', 'max_length': 500},
        ],
        'submit': [
          {'id': 'save_approve', 'label_en': 'Save and approve', 'style': 'primary'},
          {'id': 'save', 'label_en': 'Save only', 'style': 'secondary'},
        ],
      },
      'fallback_text': 'GP Buy setup',
    };

const decidedApprove = {
  'decision': 'approve',
  'by_name': 'Assisto Share Team',
  'at': '2026-12-16T10:02:11+00:00',
  'text': 'Approved by Assisto Share Team',
};

ShareCard card(Map<String, dynamic> j) => ShareCard.fromJson(j);

void main() {
  setUp(ShareCardView.refreshAll);

  group('parser', () {
    test('envelope in plaintext and content_type card', () {
      final env = jsonEncode({'type': 'card', 'v': 1, 'card_id': 123, 'card': {'kind': 'signal', 'title': 'X'}});
      final c = decodeShareCard(env)!;
      expect(c.kind, 'signal');
      expect(c.id, 123);
      expect(c.actPath, '/share/cards/123/act');
      expect(decodeShareCard('hello'), isNull);
      expect(decodeShareCard('{"type":"note"}'), isNull);
      expect(decodeShareCard(jsonEncode({'card': {'kind': 'x'}}), contentType: 'card')!.kind, 'x');
      expect(isShareCardMessage({'content_type': 'card'}, null), isTrue);
    });

    test('previews and copy use fallback_text', () {
      final env = jsonEncode({'type': 'card', 'card': {'kind': 'signal', 'fallback_text': 'GP buy'}});
      expect(cardFallback(env), 'GP buy');
      expect(cardFallback('plain text'), 'plain text');
    });

    test('numbers with Bangla digits and the level rules', () {
      expect(parseLocalNumber(bnDigits('312.5')), 312.5);
      expect(parseLocalNumber('1,234.5'), 1234.5);
      expect(parseLocalNumber('abc'), isNull);
      expect(parseLocalNumber('1.2.3'), isNull);
      expect(checkLevels('buy_levels', 312, 300, 340), LevelProblem.none);
      expect(checkLevels('buy_levels', 312, 320, 340), LevelProblem.buyOrder);
      expect(checkLevels('sell_levels', 312, 330, 290), LevelProblem.none);
      expect(checkLevels('sell_levels', 312, 300, 340), LevelProblem.sellOrder);
      expect(checkLevels('buy_levels', 0, 300, 340), LevelProblem.positive);
      expect(checkLevels('buy_levels', null, 300, 340), LevelProblem.missing);
    });

    test('VIP reminder / ended pushes open My Circle', () {
      expect(PushRouting.targetFor(PushPayload({'kind': 'share_vip_reminder', 'route': 'share_vip'}))
          ?.chatNavRoute, 'messages');
    });

    test('state url -> api path', () {
      expect(shareApiPath('https://api.lifeassisto.com/api/v1/share/cards/1'), '/share/cards/1');
      expect(shareApiPath('/api/v1/share/vip/buy'), '/share/vip/buy');
      expect(card({'kind': 'x', 'state_url': '/api/v1/share/cards/9'}).actPath, '/share/cards/9/act');
    });
  });

  group('renders every kind', () {
    final kinds = <Map<String, dynamic>>[
      {
        'kind': 'signal',
        'title': 'GP - Buy setup',
        'subtitle': '16 Dec 2026 - VIP',
        'badge': {'text': 'VIP', 'tone': 'vip'},
        'lines': [
          {'text': 'Confidence 78%', 'style': 'normal'},
          {'text': 'Net +10.0%', 'style': 'good'},
        ],
        'levels': {'side': 'buy', 'entry': 312.5, 'stop_loss': 300, 'target': 340},
        'chart': {
          'points': [
            {'t': 'a', 'v': 301.2},
            {'t': 'b', 'v': 305},
            {'t': 'c', 'v': 312},
          ],
          'marks': {'entry': 312.5, 'stop_loss': 300, 'target': 340},
        },
        'disclaimer': 'Not investment advice.',
      },
      {'kind': 'outcome', 'title': 'GP hit target', 'lines': [{'text': '+8.8%', 'style': 'good'}, {'text': 'muted', 'style': 'muted'}]},
      {'kind': 'brief', 'title': 'Daily brief', 'text': 'Line one\nLine two', 'image': {'url': '/api/v1/share/cards/5/image', 'w': 1080, 'h': 1350}},
      {'kind': 'notice', 'title': 'Market closed today'},
      {'kind': 'brand_new_kind', 'title': 'Future card', 'lines': ['one'], 'actions': [{'id': 'zap', 'type': 'teleport'}]},
    ];
    for (final j in kinds) {
      testWidgets('${j['kind']}', (tester) async {
        await tester.pumpWidget(app(ShareCardView(card: card(j), api: FakeShareApi())));
        await tester.pump();
        expect(find.text('${j['title']}'), findsOneWidget);
        expect(find.byKey(const ValueKey('share-card-disclaimer')), findsOneWidget);
        expect(tester.takeException(), isNull);
      });
    }

    testWidgets('signal draws levels, chart and server disclaimer', (tester) async {
      await tester.pumpWidget(app(ShareCardView(card: card(kinds.first), api: FakeShareApi())));
      expect(find.byKey(const ValueKey('share-level-entry')), findsOneWidget);
      expect(find.text('312.5'), findsOneWidget);
      expect(find.byKey(const ValueKey('share-card-chart')), findsOneWidget);
      expect(find.text('Not investment advice.'), findsOneWidget);
      expect(find.text('VIP'), findsOneWidget);
    });

    testWidgets('Bangla UI shows Bangla digits for prices', (tester) async {
      await tester.pumpWidget(app(ShareCardView(card: card(kinds.first), api: FakeShareApi()),
          locale: const Locale('bn')));
      expect(find.text(bnDigits('312.5')), findsOneWidget);
    });

    testWidgets('unknown action type is not drawn; update hint shown', (tester) async {
      await tester.pumpWidget(app(ShareCardView(card: card(kinds.last), api: FakeShareApi())));
      expect(find.byKey(const ValueKey('share-act-zap')), findsNothing);
      expect(find.text('Update Assisto to see everything in this card.'), findsOneWidget);
    });

    testWidgets('nothing generic -> plain text card with fallback_text', (tester) async {
      await tester.pumpWidget(app(ShareCardView(
          card: card({'kind': 'hologram', 'v': 3, 'fallback_text': 'Read me'}), api: FakeShareApi())));
      expect(find.byKey(const ValueKey('share-card-plain')), findsOneWidget);
      expect(find.text('Read me'), findsOneWidget);
      expect(find.byKey(const ValueKey('share-card-disclaimer')), findsOneWidget);
    });

    testWidgets('missing disclaimer -> the app default is shown', (tester) async {
      await tester.pumpWidget(app(ShareCardView(card: card({'kind': 'notice', 'title': 'T'}), api: FakeShareApi())));
      expect(find.textContaining('Not investment advice'), findsOneWidget);
    });

    testWidgets('hidden snapshot shows once the fresh state says hidden: false', (tester) async {
      final api = FakeShareApi();
      api.states['/share/cards/3'] = const ShareResult(200, {
        'ok': true,
        'card': {'kind': 'vip_offer', 'title': 'Now on', 'hidden': false}
      });
      await tester.pumpWidget(app(ShareCardView(
          card: card({'kind': 'vip_offer', 'title': 'Now on', 'hidden': true, 'state_url': '/api/v1/share/cards/3'}),
          api: api)));
      expect(find.text('Now on'), findsNothing);
      await tester.pumpAndSettle();
      expect(find.text('Now on'), findsOneWidget);
    });

    testWidgets('hidden card draws nothing', (tester) async {
      await tester.pumpWidget(app(ShareCardView(card: card({'kind': 'vip_offer', 'title': 'T', 'hidden': true}), api: FakeShareApi())));
      expect(find.text('T'), findsNothing);
    });
  });

  group('admin review', () {
    testWidgets('double tap posts once, buttons disabled in flight, then decided', (tester) async {
      final api = FakeShareApi()..gate = Completer<void>();
      api.postReplies.add(ShareResult(200, {'ok': true, 'card': reviewCard(decided: decidedApprove, actions: false)}));
      await tester.pumpWidget(app(ShareCardView(card: card(reviewCard()), api: api)));
      await tester.pump();
      await tester.tap(find.byKey(const ValueKey('share-act-approve')));
      await tester.pump();
      await tester.tap(find.byKey(const ValueKey('share-act-approve')), warnIfMissed: false);
      await tester.pump();
      expect(api.posts.length, 1);
      expect(api.posts.single.$1, '/share/cards/7/act');
      expect(api.posts.single.$2['action'], 'approve');
      final btn = tester.widget<FilledButton>(find.byKey(const ValueKey('share-act-approve')));
      expect(btn.onPressed, isNull);
      api.gate!.complete();
      await tester.pumpAndSettle();
      expect(find.text('Approved by Assisto Share Team'), findsOneWidget);
      expect(find.byKey(const ValueKey('share-act-approve')), findsNothing);
      expect(find.byKey(const ValueKey('share-act-reject')), findsNothing);
    });

    testWidgets('decided card from the server never shows buttons (composed text)', (tester) async {
      final d = {...decidedApprove}..remove('text');
      await tester.pumpWidget(app(ShareCardView(card: card(reviewCard(decided: {...d, 'decision': 'reject'})), api: FakeShareApi())));
      expect(find.byKey(const ValueKey('share-card-decided')), findsOneWidget);
      expect(find.textContaining('Rejected by Assisto Share Team'), findsOneWidget);
      expect(find.byKey(const ValueKey('share-act-approve')), findsNothing);
    });

    testWidgets('409 renders the returned decided card + snackbar', (tester) async {
      final api = FakeShareApi();
      api.postReplies.add(ShareResult(409, {
        'ok': false,
        'reason': 'already_decided',
        'detail_en': 'This was already decided.',
        'card': reviewCard(decided: decidedApprove, actions: false),
      }));
      await tester.pumpWidget(app(ShareCardView(card: card(reviewCard()), api: api)));
      await tester.tap(find.byKey(const ValueKey('share-act-reject')));
      await tester.pumpAndSettle();
      expect(find.text('This was already decided.'), findsOneWidget);
      expect(find.text('Approved by Assisto Share Team'), findsOneWidget);
      expect(find.byKey(const ValueKey('share-act-reject')), findsNothing);
    });

    testWidgets('non-admin 403 shows the server Bangla message', (tester) async {
      final api = FakeShareApi();
      api.postReplies.add(ShareResult(403, {'ok': false, 'reason': 'not_admin', 'detail_bn': bnNotAdmin, 'detail_en': 'Only group admins can do this.'}));
      await tester.pumpWidget(app(ShareCardView(card: card(reviewCard()), api: api), locale: const Locale('bn')));
      await tester.tap(find.byKey(const ValueKey('share-act-approve')));
      await tester.pumpAndSettle();
      expect(find.text(bnNotAdmin), findsOneWidget);
      // still undecided: buttons stay for a real admin
      expect(find.byKey(const ValueKey('share-act-approve')), findsOneWidget);
    });

    testWidgets('offline: honest note, Try again re-sends', (tester) async {
      final api = FakeShareApi();
      api.postReplies.addAll([
        const ShareResult(0, {}),
        ShareResult(200, {'ok': true, 'card': reviewCard(decided: decidedApprove, actions: false)}),
      ]);
      await tester.pumpWidget(app(ShareCardView(card: card(reviewCard()), api: api)));
      await tester.tap(find.byKey(const ValueKey('share-act-approve')));
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('share-card-note')), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('share-card-retry')));
      await tester.pumpAndSettle();
      expect(api.posts.length, 2);
      expect(find.text('Approved by Assisto Share Team'), findsOneWidget);
      expect(find.byKey(const ValueKey('share-card-note')), findsNothing);
    });

    testWidgets('an old message shows the current decision (GET state)', (tester) async {
      final api = FakeShareApi();
      api.states['/share/cards/7'] = ShareResult(200, {'ok': true, 'card': reviewCard(decided: decidedApprove, actions: false)});
      await tester.pumpWidget(app(ShareCardView(card: card(reviewCard()), api: api)));
      await tester.pumpAndSettle();
      expect(api.gets, ['/api/v1/share/cards/7']);
      expect(find.text('Approved by Assisto Share Team'), findsOneWidget);
      expect(find.byKey(const ValueKey('share-act-approve')), findsNothing);
    });

    testWidgets('404 on refresh keeps the snapshot without actions', (tester) async {
      final api = FakeShareApi();
      api.states['/share/cards/7'] = const ShareResult(404, {'ok': false, 'reason': 'not_found'});
      await tester.pumpWidget(app(ShareCardView(card: card(reviewCard()), api: api)));
      await tester.pumpAndSettle();
      expect(find.text('GP - Buy setup'), findsOneWidget);
      expect(find.byKey(const ValueKey('share-act-approve')), findsNothing);
    });
  });

  group('edit sheet', () {
    Future<FakeShareApi> openSheet(WidgetTester tester, {String rule = 'buy_levels', Locale locale = const Locale('en')}) async {
      final api = FakeShareApi();
      await tester.pumpWidget(app(ShareCardView(card: card(reviewCard(rule: rule)), api: api), locale: locale));
      await tester.tap(find.byKey(const ValueKey('share-act-edit')));
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('share-edit-entry')), findsOneWidget);
      return api;
    }

    testWidgets('buy: wrong order -> hint, nothing sent', (tester) async {
      final api = await openSheet(tester);
      await tester.enterText(find.byKey(const ValueKey('share-edit-stop_loss')), '320');
      await tester.tap(find.byKey(const ValueKey('share-edit-save_approve')));
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('share-edit-hint')), findsOneWidget);
      expect(find.text('For a buy: stop loss < entry < target'), findsWidgets);
      expect(api.posts, isEmpty);
    });

    testWidgets('buy: Bangla digits accepted, sent as numbers; save and approve decides', (tester) async {
      final api = await openSheet(tester, locale: const Locale('bn'));
      api.postReplies.add(ShareResult(200, {'ok': true, 'card': reviewCard(decided: {...decidedApprove, 'decision': 'edit_approve'}, actions: false)}));
      await tester.enterText(find.byKey(const ValueKey('share-edit-entry')), bnDigits('315'));
      await tester.enterText(find.byKey(const ValueKey('share-edit-stop_loss')), bnDigits('301.5'));
      await tester.enterText(find.byKey(const ValueKey('share-edit-note')), 'tighter stop');
      await tester.tap(find.byKey(const ValueKey('share-edit-save_approve')));
      await tester.pumpAndSettle();
      expect(api.posts.length, 1);
      final body = api.posts.single.$2;
      expect(body['action'], 'save_approve');
      expect(body['values'], {'entry': 315.0, 'stop_loss': 301.5, 'target': 340.0, 'note': 'tighter stop'});
      expect(find.byKey(const ValueKey('share-edit-entry')), findsNothing); // sheet closed
      expect(find.byKey(const ValueKey('share-card-decided')), findsOneWidget);
    });

    testWidgets('sell rule and not-a-number', (tester) async {
      final api = await openSheet(tester, rule: 'sell_levels');
      // the buy-shaped starting values break the sell rule
      await tester.tap(find.byKey(const ValueKey('share-edit-save')));
      await tester.pumpAndSettle();
      expect(find.text('For a sell: target < entry < stop loss'), findsWidgets);
      await tester.enterText(find.byKey(const ValueKey('share-edit-target')), 'abc');
      await tester.pump();
      expect(find.text('Enter a number'), findsOneWidget);
      await tester.enterText(find.byKey(const ValueKey('share-edit-stop_loss')), '330');
      await tester.enterText(find.byKey(const ValueKey('share-edit-target')), '290');
      api.postReplies.add(ShareResult(200, {'ok': true, 'card': reviewCard(rule: 'sell_levels')}));
      await tester.tap(find.byKey(const ValueKey('share-edit-save')));
      await tester.pumpAndSettle();
      expect(api.posts.single.$2['action'], 'save');
      // "Save only" keeps the card open with its buttons
      expect(find.byKey(const ValueKey('share-act-approve')), findsOneWidget);
    });

    testWidgets('server 400 errors show under the field; sheet stays open', (tester) async {
      final api = await openSheet(tester);
      api.postReplies.add(const ShareResult(400, {
        'ok': false,
        'reason': 'invalid',
        'detail_en': 'Some fields are not right - see below.',
        'errors': {'target': {'bn': 'x', 'en': 'Target too far'}},
      }));
      await tester.tap(find.byKey(const ValueKey('share-edit-save_approve')));
      await tester.pumpAndSettle();
      expect(find.text('Target too far'), findsOneWidget);
      expect(find.text('Some fields are not right - see below.'), findsOneWidget);
      expect(find.byKey(const ValueKey('share-edit-entry')), findsOneWidget);
    });
  });

  group('VIP card', () {
    Map<String, dynamic> vipCard({String label = 'Buy VIP - 500 credits', bool disabled = false}) => {
          'id': 3,
          'kind': 'vip_offer',
          'title': 'Assisto Share VIP',
          'state_url': '/api/v1/share/cards/3',
          'actions': [
            {
              'id': 'buy_vip',
              'type': 'buy',
              'style': 'primary',
              'label_en': label,
              'disabled': disabled,
              'buy': {
                'endpoint': '/api/v1/share/vip/buy',
                'product': 'share_vip',
                'price_credits': 500,
                'confirm_en': 'Buy 30 days of VIP for 500 credits?',
              },
            }
          ],
        };

    testWidgets('price not set yet', (tester) async {
      final api = FakeShareApi();
      api.states['/share/vip'] = const ShareResult(200, {
        'enabled': true,
        'active': false,
        'expires_at': null,
        'price': {'credits': null, 'days': 30},
        'can_buy': false,
        'buy': null,
      });
      await tester.pumpWidget(app(ShareCardView(card: card(vipCard(disabled: true)), api: api)));
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('share-vip-price-not-set')), findsOneWidget);
      final b = tester.widget<FilledButton>(find.byKey(const ValueKey('share-act-buy_vip')));
      expect(b.onPressed, isNull);
      expect(find.text('You are not a VIP member yet.'), findsOneWidget);
    });

    testWidgets('can buy: confirm, one idem, success, open VIP group', (tester) async {
      final api = FakeShareApi();
      api.states['/share/vip'] = const ShareResult(200, {
        'enabled': true,
        'active': false,
        'price': {'credits': 500, 'days': 30, 'text_en': '500 credits / 30 days'},
        'can_buy': true,
      });
      api.postReplies.add(const ShareResult(200, {
        'ok': true,
        'vip': {'active': true, 'status_text': 'VIP on until 15 Jan 2027', 'vip_group_id': 78},
        'charged': 500,
      }));
      int? opened;
      ShareCardView.debugOpenGroup = (_, id) async => opened = id;
      addTearDown(() => ShareCardView.debugOpenGroup = null);
      await tester.pumpWidget(app(ShareCardView(card: card(vipCard()), api: api)));
      await tester.pumpAndSettle();
      expect(find.text('500 credits / 30 days'), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('share-act-buy_vip')));
      await tester.pumpAndSettle();
      expect(find.text('Buy 30 days of VIP for 500 credits?'), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('share-confirm-yes')));
      await tester.pumpAndSettle();
      expect(api.posts.single.$1, '/share/vip/buy');
      expect(api.posts.single.$2['product'], 'share_vip');
      expect('${api.posts.single.$2['idem']}'.length, 32);
      expect(find.text('You are VIP now'), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('share-vip-open-group')));
      await tester.pumpAndSettle();
      expect(opened, 78);
    });

    testWidgets('not enough credits opens the Buy credits screen', (tester) async {
      final api = FakeShareApi();
      api.states['/share/vip'] = const ShareResult(200, {'active': false, 'can_buy': true, 'price': {'credits': 500}});
      api.postReplies.add(const ShareResult(402, {'ok': false, 'reason': 'insufficient', 'detail_en': 'Not enough credits - buy credits first.'}));
      var credits = 0;
      ShareCardView.debugOpenCredits = (_) async => credits++;
      addTearDown(() => ShareCardView.debugOpenCredits = null);
      await tester.pumpWidget(app(ShareCardView(card: card(vipCard()), api: api)));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('share-act-buy_vip')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('share-confirm-yes')));
      await tester.pumpAndSettle();
      expect(credits, 1);
      expect(find.text('Not enough credits - buy credits first.'), findsOneWidget);
    });

    testWidgets('active VIP shows status with expiry (Bangla digits)', (tester) async {
      final api = FakeShareApi();
      api.states['/share/vip'] = const ShareResult(200, {
        'active': true,
        'expires_at': '2027-01-15T09:30:00+00:00',
        'can_buy': true,
        'price': {'credits': 500},
      });
      await tester.pumpWidget(app(ShareCardView(card: card(vipCard(label: 'Extend')), api: api),
          locale: const Locale('bn')));
      await tester.pumpAndSettle();
      final status = tester.widget<Text>(find.byKey(const ValueKey('share-vip-status'))).data!;
      expect(status, contains(bnDigits('2027')));
      expect(find.text('Extend'), findsOneWidget);
    });
  });

  group('v1.1: buy zone, every target, score, live refresh', () {
    Map<String, dynamic> sig({int hit = 0}) => {
          'kind': 'signal',
          'title': 'GP - Grameenphone',
          'badge': {'text': hit > 0 ? 'Target 1 hit' : 'Open', 'tone': hit > 0 ? 'good' : 'info'},
          'levels': {
            'side': 'buy',
            'entry': 314,
            'stop_loss': 300,
            'target': 330,
            'buy_zone_low': 316,
            'buy_zone_high': 312, // swapped on purpose: the app orders them
            'targets': [330, {'value': 345}],
            'targets_hit': hit,
          },
          'score': 78,
          'lines': [
            {'text': 'Buy zone 312-316', 'role': 'zone'},
            {'text': 'Target 2: 345', 'role': 'targets'},
            {'text': 'Score 78/100', 'role': 'score'},
            {'text': 'Volume twice the average'},
          ],
          'state_url': '/api/v1/share/cards/9',
        };

    test('parser: zone, targets, hit count, score bounds', () {
      final c = card(sig(hit: 1));
      expect(c.levels!.zoneLow, 312);
      expect(c.levels!.zoneHigh, 316);
      expect(c.levels!.targets.map((t) => t.value), [330, 345]);
      expect(c.levels!.targets.map((t) => t.hit), [true, false]);
      expect(c.score, 78);
      expect(card({'kind': 'signal', 'score': 140}).score, isNull);
      expect(card({'kind': 'signal', 'score': 'x'}).score, isNull);
      // half a zone is no zone
      expect(card({'kind': 'signal', 'levels': {'entry': 5, 'buy_zone_low': 4}}).levels!.hasZone, isFalse);
    });

    testWidgets('new fields replace entry / single target; role lines hidden', (tester) async {
      await tester.pumpWidget(app(ShareCardView(card: card(sig()), api: FakeShareApi())));
      await tester.pump();
      expect(find.byKey(const ValueKey('share-level-zone')), findsOneWidget);
      expect(find.byKey(const ValueKey('share-level-entry')), findsNothing);
      expect(find.text('312–316'), findsOneWidget);
      expect(find.byKey(const ValueKey('share-level-target-1')), findsOneWidget);
      expect(find.byKey(const ValueKey('share-level-target-2')), findsOneWidget);
      expect(find.byKey(const ValueKey('share-level-target')), findsNothing);
      expect(find.byKey(const ValueKey('share-card-score')), findsOneWidget);
      expect(find.text('78/100'), findsOneWidget);
      expect(find.text('Buy zone 312-316'), findsNothing);
      expect(find.text('Score 78/100'), findsNothing);
      expect(find.text('Volume twice the average'), findsOneWidget);
      expect(find.byIcon(Icons.check_circle_rounded), findsNothing);
    });

    testWidgets('without v1.1 fields the role lines stay (old server)', (tester) async {
      final j = sig()..remove('score');
      (j['levels'] as Map).removeWhere((k, _) => '$k'.startsWith('buy_zone') || '$k'.startsWith('targets'));
      await tester.pumpWidget(app(ShareCardView(card: card(j), api: FakeShareApi())));
      expect(find.byKey(const ValueKey('share-level-entry')), findsOneWidget);
      expect(find.text('Buy zone 312-316'), findsOneWidget);
      expect(find.text('Score 78/100'), findsOneWidget);
    });

    testWidgets('a reached target is ticked; Bangla digits in labels', (tester) async {
      await tester.pumpWidget(app(ShareCardView(card: card(sig(hit: 1)), api: FakeShareApi()),
          locale: const Locale('bn')));
      expect(find.byIcon(Icons.check_circle_rounded), findsOneWidget);
      expect(find.text(bnDigits('78/100')), findsOneWidget);
    });

    testWidgets('refetchVisible: a TP reply in the open chat updates the status', (tester) async {
      ShareCardView.refreshAll();
      final api = FakeShareApi();
      api.states['/share/cards/9'] = ShareResult(200, {'ok': true, 'card': sig()});
      await tester.pumpWidget(app(ShareCardView(card: card(sig()), api: api)));
      await tester.pump();
      expect(api.gets.length, 1);
      expect(find.text('Open'), findsOneWidget);
      api.states['/share/cards/9'] = ShareResult(200, {'ok': true, 'card': sig(hit: 1)});
      ShareCardView.refetchVisible();
      await tester.pump();
      await tester.pump();
      expect(api.gets.length, 2);
      expect(find.text('Target 1 hit'), findsOneWidget);
      expect(find.byIcon(Icons.check_circle_rounded), findsOneWidget);
    });

    testWidgets('a deleted card (hidden in the fresh state) disappears live', (tester) async {
      ShareCardView.refreshAll();
      final api = FakeShareApi();
      api.states['/share/cards/9'] = ShareResult(200, {'ok': true, 'card': sig()});
      await tester.pumpWidget(app(ShareCardView(card: card(sig()), api: api)));
      await tester.pump();
      api.states['/share/cards/9'] = ShareResult(200, {'ok': true, 'card': {...sig(), 'hidden': true}});
      ShareCardView.refetchVisible();
      await tester.pump();
      await tester.pump();
      expect(find.text('GP - Grameenphone'), findsNothing);
    });

    testWidgets('360 px phone at 2.0x text: zone + 2 targets + score fit', (tester) async {
      tester.view.physicalSize = const Size(360 * 3, 740 * 3);
      tester.view.devicePixelRatio = 3;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(app(ShareCardView(card: card(sig(hit: 1)), api: FakeShareApi()),
          scale: 2, locale: const Locale('bn'), b: Brightness.dark));
      await tester.pump();
      expect(tester.takeException(), isNull);
    });
  });

  group('200% text, dark theme', () {
    for (final b in Brightness.values) {
      testWidgets('review + signal at 2.0x on a 360 px phone ($b)', (tester) async {
        tester.view.physicalSize = const Size(360 * 3, 740 * 3);
        tester.view.devicePixelRatio = 3;
        addTearDown(tester.view.reset);
        await tester.pumpWidget(app(
            Column(children: [
              ShareCardView(card: card(reviewCard()), api: FakeShareApi()),
              ShareCardView(
                  card: card({
                    'kind': 'signal',
                    'title': 'A very long title that must wrap on a small phone at large text',
                    'badge': {'text': 'VIP SIGNAL OF THE DAY', 'tone': 'vip'},
                    'levels': {'side': 'sell', 'entry': 1234567.25, 'stop_loss': 1300000, 'target': 1100000},
                    'lines': ['Confidence 78% - R:R 2.2 - 5 days'],
                  }),
                  api: FakeShareApi()),
            ]),
            scale: 2,
            b: b,
            locale: const Locale('bn')));
        await tester.pump();
        expect(tester.takeException(), isNull);
        await tester.tap(find.byKey(const ValueKey('share-act-edit')));
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
      });
    }
  });

  testWidgets('join banner: only joinable groups, hidden when switched off', (tester) async {
    final api = FakeShareApi();
    api.states['/share/home'] = const ShareResult(200, {
      'enabled': true,
      'groups': [
        {'key': 'public', 'name': 'Assisto Share Market Analysis', 'circle_group_id': 77, 'joined': false, 'can_join': true},
        {'key': 'vip', 'name': 'Assisto Share VIP', 'circle_group_id': 78, 'joined': false, 'can_join': false},
      ],
    });
    api.postReplies.add(const ShareResult(200, {'ok': true, 'circle_group_id': 77}));
    int? joined;
    await tester.pumpWidget(app(ShareJoinBanner(api: api, onJoined: (id) async => joined = id)));
    await tester.pumpAndSettle();
    expect(find.text('Assisto Share Market Analysis'), findsOneWidget);
    expect(find.text('Assisto Share VIP'), findsNothing);
    await tester.tap(find.byKey(const ValueKey('share-join-btn-public')));
    await tester.pumpAndSettle();
    expect(api.posts.single.$2, {'group': 'public'});
    expect(joined, 77);

    final off = FakeShareApi();
    off.states['/share/home'] = const ShareResult(200, {'enabled': false, 'groups': []});
    await tester.pumpWidget(app(ShareJoinBanner(key: const ValueKey('off'), api: off, onJoined: (_) async {})));
    await tester.pumpAndSettle();
    expect(find.byType(FilledButton), findsNothing);
  });
}
