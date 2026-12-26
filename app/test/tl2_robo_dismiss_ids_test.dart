// tl2: every first-run "Later" / "Not now" the Test Lab Robo script has to
// dismiss carries a stable Semantics identifier (Android resource-id = RoboId)
// on the TAPPABLE node, plus its Flutter Key. Robo reads only the resource-id;
// without it the script falls back to matching the label text (run 51854908684:
// ring checklist, install-day bubbles, full-screen-calls ask). No visible change.
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/calls/fullscreen_call_prompt.dart';
import 'package:assisto/calls/ring_checklist.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/messaging/bubble_ask.dart';
import 'package:assisto/messaging/bubble_card.dart';
import 'package:assisto/messaging/mc_version_gate.dart';
import 'package:assisto/screens/ring_checklist_screen.dart';
import 'package:assisto/services/oem_guide.dart';

class _FakeNative implements RingCheckNative {
  @override
  Future<bool?> notificationsEnabled() async => false;
  @override
  Future<bool?> callChannelOk() async => true;
  @override
  Future<bool?> canFullScreen() async => false;
  @override
  Future<OemInfo?> oemInfo() async => const OemInfo(
      manufacturer: 'Xiaomi', brand: 'Redmi', model: 'Note 12', sdkInt: 34,
      release: '14', batteryOptIgnored: false, bgRestricted: false);
  @override
  Future<bool> fixNotifications() async => true;
  @override
  Future<bool> fixCallChannel() async => true;
  @override
  Future<bool> fixFullScreen() async => true;
  @override
  Future<OemOpen> openOemStep(String nativeStep) async => OemOpen.oem;
}

Widget _app(Widget home, {String lang = 'en'}) => MaterialApp(
      locale: Locale(lang),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: home,
    );

Future<void> _settle(WidgetTester tester) async {
  for (var i = 0; i < 10; i++) {
    await tester.pump(const Duration(milliseconds: 50));
  }
}

SemanticsNode? _byIdentifier(WidgetTester tester, String id) {
  SemanticsNode? hit;
  bool visit(SemanticsNode n) {
    if (n.getSemanticsData().identifier == id) {
      hit = n;
      return false;
    }
    n.visitChildren(visit);
    return hit == null;
  }

  for (final v in tester.binding.renderViews) {
    final root = v.owner?.semanticsOwner?.rootSemanticsNode;
    if (root != null && hit == null) visit(root);
  }
  return hit;
}

/// The id sits on a node Robo can CLICK, and that node carries the label the
/// script's text fallback matches.
void _expectTappable(WidgetTester tester, String id, String label) {
  final n = _byIdentifier(tester, id);
  expect(n, isNotNull, reason: id);
  final d = n!.getSemanticsData();
  expect(d.hasAction(SemanticsAction.tap), isTrue, reason: '$id tappable');
  expect(d.label, contains(label), reason: '$id label');
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    FullScreenCallPrompt.debugCanOverride = null;
  });

  for (final lang in ['en', 'bn']) {
    testWidgets('ring checklist (first run): Later + Done ids [$lang]', (tester) async {
      final h = tester.ensureSemantics();
      await tester.binding.setSurfaceSize(const Size(400, 2600));
      final n = _FakeNative();
      RingChecklist.native = n;
      await tester.pumpWidget(_app(RingChecklistScreen(native: n, firstRun: true), lang: lang));
      await _settle(tester);
      final t = await AppLocalizations.delegate.load(Locale(lang));
      // the buttons sit at the end of a (lazy) list: scroll them into view
      await tester.scrollUntilVisible(find.byKey(const Key('ring-check-later')), 300,
          scrollable: find.byType(Scrollable).first);
      await _settle(tester);
      expect(find.byKey(const Key('ring-check-later')), findsOneWidget);
      _expectTappable(tester, 'tl_ring_later', t.ringCheckLater);
      _expectTappable(tester, 'tl_ring_done', t.done);
      await tester.binding.setSurfaceSize(null);
      h.dispose();
    });

    testWidgets('bubbles card (install day + My Circle sheet): Later id [$lang]',
        (tester) async {
      final h = tester.ensureSemantics();
      final st = BubbleStatus.fromMap({
        'sdk': 33, 'pref': 'none', 'notifs': true, 'lowRam': false, 'page': true,
      });
      await tester.pumpWidget(_app(BubbleOnboardingScreen(initial: st), lang: lang));
      await tester.pumpAndSettle();
      final t = await AppLocalizations.delegate.load(Locale(lang));
      expect(find.byKey(const Key('bbl2-later')), findsOneWidget);
      _expectTappable(tester, 'tl_bbl_later', t.bbl2Later);
      // the same card in the My Circle sheet keeps the same id
      await tester.pumpWidget(_app(Scaffold(
          body: SingleChildScrollView(
              child: BubbleTurnOnCard(initial: st, onDone: (_) {}))), lang: lang));
      await tester.pumpAndSettle();
      _expectTappable(tester, 'tl_bbl_later', t.bbl2Later);
      h.dispose();
    });

    testWidgets('My Circle full-screen-calls ask: Not now id [$lang]', (tester) async {
      final h = tester.ensureSemantics();
      FullScreenCallPrompt.debugCanOverride = false;
      await tester.pumpWidget(_app(Builder(
          builder: (ctx) => Scaffold(
                body: Center(
                    child: TextButton(
                        key: const Key('go'),
                        onPressed: () => FullScreenCallPrompt.maybeShow(ctx),
                        child: const Text('go'))),
              )), lang: lang));
      await tester.tap(find.byKey(const Key('go')));
      await tester.pumpAndSettle();
      final t = await AppLocalizations.delegate.load(Locale(lang));
      expect(find.byKey(const Key('fsi-later')), findsOneWidget);
      _expectTappable(tester, 'tl_fsi_later', t.fsiLater);
      // tapping it closes the ask (Robo's click = the same tap action)
      await tester.tap(find.byKey(const Key('fsi-later')));
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('fsi-prompt')), findsNothing);
      h.dispose();
    });

    testWidgets('My Circle update screen: Not now id [$lang]', (tester) async {
      final h = tester.ensureSemantics();
      await tester.binding.setSurfaceSize(const Size(400, 1400));
      await tester.pumpWidget(_app(const McUpdateScreen(), lang: lang));
      await _settle(tester);
      final t = await AppLocalizations.delegate.load(Locale(lang));
      expect(find.byKey(const Key('t1-update-later')), findsOneWidget);
      _expectTappable(tester, 'tl_mc_update_later', t.t1UpdateLater);
      await tester.binding.setSurfaceSize(null);
      h.dispose();
    });
  }
}
