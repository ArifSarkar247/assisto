// cctv-a (owner order 004 A, 24 Dec):
//  1. one job = one tile: CCTV is ONE home shortcut — Shop Box is never offered
//     on its own, and a saved Shop Box shortcut becomes the CCTV tile.
//  2. "Past clips" plays the camera's own recordings for EZVIZ and Dahua too,
//     in words that name THAT brand and its app (never Imou); Imou cameras
//     keep exactly today's words. Synthetic data only.
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as img;

import 'package:assisto/cashguard/clip_crypto.dart';
import 'package:assisto/cashguard/clip_save.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/watchman/cash_guard_clip.dart';
import 'package:assisto/l10n/app_localizations_en.dart';
import 'package:assisto/screens/home_v2/home_v2_shortcuts.dart';
import 'package:assisto/screens/watchman/cctv_clips_screen.dart';
import 'package:assisto/screens/watchman/cctv_playback_screen.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/home_quick_buttons.dart';

import 'cashguard_fakes.dart' show FakeCashGuard;
import 'gap_cctv_shots.dart' show GapFakeClips, GapFakePlayback, gapNow;

final en = AppLocalizationsEn();

/// The clips page's answer with one camera of each recordings brand.
class _BrandClips extends GapFakeClips {
  final bool oldServer;
  _BrandClips({this.oldServer = false});

  @override
  Future<Map<String, dynamic>> clips(int siteId, {int? cameraId}) async {
    final d = await super.clips(siteId, cameraId: cameraId);
    d['cameras'] = oldServer
        ? [
            {'id': 11, 'name': 'Front door', 'keep_days': 1, 'cloud_playback': true},
            {'id': 21, 'name': 'Gate', 'keep_days': 1, 'cloud_playback': false},
          ]
        : [
            {
              'id': 11,
              'name': 'Front door',
              'keep_days': 1,
              'cloud_playback': true,
              'recordings_brand': 'imou',
            },
            {
              'id': 21,
              'name': 'Gate',
              'keep_days': 1,
              'cloud_playback': false,
              'recordings_brand': 'ezviz',
            },
            {
              'id': 31,
              'name': 'Warehouse NVR',
              'keep_days': 1,
              'cloud_playback': false,
              'recordings_brand': 'dahua',
            },
            {
              'id': 41,
              'name': 'Phone',
              'keep_days': 1,
              'cloud_playback': false,
              'recordings_brand': '',
            },
          ];
    return d;
  }
}

Widget _app(Widget home, {String lang = 'en', double scale = 1.0, bool dark = false}) =>
    MaterialApp(
      locale: Locale(lang),
      theme: dark ? AssistoTheme.dark : AssistoTheme.light,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      builder: (ctx, child) => MediaQuery(
        data: MediaQuery.of(ctx).copyWith(textScaler: TextScaler.linear(scale)),
        child: child!,
      ),
      home: home,
    );

void _phone(WidgetTester tester, {double height = 2400}) {
  tester.view.physicalSize = Size(1080, height);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

Future<void> _settle(WidgetTester tester, [int n = 10]) async {
  for (var i = 0; i < n; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void main() {
  group('one CCTV tile', () {
    test('Shop Box is never a shortcut of its own; saved ones become CCTV', () {
      expect(HomeQuickButtons.catalog.map((s) => s.route), isNot(contains('shop_box')));
      expect(HomeQuickButtons.canon('shop_box'), 'watchman');
      final v2 = HomeV2Shortcuts.catalogWithNav.map((s) => s.route).toList();
      expect(v2, isNot(contains('shop_box')));
      expect(v2.where((r) => r == 'watchman').length, lessThanOrEqualTo(1));
      expect(v2.toSet().length, v2.length); // no route twice
    });

    test('no two pickable shortcuts open the camera page', () {
      final cams = [
        for (final s in [...HomeV2Shortcuts.catalogWithNav, ...HomeQuickButtons.catalog])
          if (const {'shop_box', 'watchman', 'shop_live'}.contains(s.route)) s.route,
      ].toSet();
      expect(cams.difference({'watchman'}), isEmpty);
    });

    test('a saved Shop Box + CCTV pair keeps ONE CCTV tile in place', () {
      final out = HomeV2Shortcuts.sanitize(['money', 'shop_box', 'watchman', 'family']);
      expect(out.where((r) => r == 'watchman').length, lessThanOrEqualTo(1));
      expect(out, isNot(contains('shop_box')));
      final v1 = HomeQuickButtons.sanitize(['shop_box', 'money']);
      expect(v1, isNot(contains('shop_box')));
      expect(v1.where((r) => r == 'watchman').length, lessThanOrEqualTo(1));
    });
  });

  group('past clips for every brand cloud', () {
    testWidgets('EZVIZ and Dahua cameras get the entry, named for their brand', (tester) async {
      _phone(tester);
      await tester.pumpWidget(_app(CctvClipsScreen(source: _BrandClips(), siteId: 1, owner: true)));
      await _settle(tester);
      for (final id in [11, 21, 31]) {
        await tester.scrollUntilVisible(
          find.byKey(ValueKey('gcv-clips-rec-$id')),
          200,
          scrollable: find.byType(Scrollable).first,
        );
        expect(find.byKey(ValueKey('gcv-clips-rec-$id')), findsOneWidget, reason: '$id');
      }
      expect(find.byKey(const ValueKey('gcv-clips-rec-41')), findsNothing);
      expect(find.text(en.gcvPbEntrySub), findsOneWidget); // Imou: today's words
      expect(find.text(en.gcvPbEntrySubBrand('EZVIZ')), findsOneWidget);
      expect(find.text(en.gcvPbEntrySubBrand('Dahua')), findsOneWidget);
      expect(find.textContaining('Imou'), findsOneWidget); // only the Imou camera's line
    });

    testWidgets('an older server (cloud_playback only) keeps the Imou entry', (tester) async {
      _phone(tester);
      await tester.pumpWidget(
        _app(CctvClipsScreen(source: _BrandClips(oldServer: true), siteId: 1, owner: true)),
      );
      await _settle(tester);
      await tester.scrollUntilVisible(
        find.byKey(const ValueKey('gcv-clips-rec-11')),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      expect(find.byKey(const ValueKey('gcv-clips-rec-11')), findsOneWidget);
      expect(find.byKey(const ValueKey('gcv-clips-rec-21')), findsNothing);
    });

    testWidgets('EZVIZ playback screen never says Imou', (tester) async {
      _phone(tester);
      await tester.pumpWidget(
        _app(
          CctvPlaybackScreen(
            cameraId: 21,
            cameraName: 'Gate',
            brand: 'ezviz',
            source: GapFakePlayback(sdkOnly: true),
            clock: gapNow,
          ),
        ),
      );
      await _settle(tester);
      expect(find.text(en.gcvPbIntroBrand('EZVIZ')), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('gcv-pb-hour-10')));
      await _settle(tester);
      expect(find.byKey(const ValueKey('gcv-pb-problem-sdkOnly')), findsOneWidget);
      expect(find.text(en.gcvPbSdkOnlyBrand('EZVIZ')), findsOneWidget);
      expect(find.textContaining('Imou'), findsNothing);
    });

    testWidgets('Dahua: no recording points to DMSS', (tester) async {
      _phone(tester);
      await tester.pumpWidget(
        _app(
          CctvPlaybackScreen(
            cameraId: 31,
            brand: 'dahua',
            source: GapFakePlayback(fail: StateError('x')),
            clock: gapNow,
          ),
        ),
      );
      await _settle(tester);
      expect(find.text(en.gcvPbIntroBrand('Dahua')), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('gcv-pb-hour-9')));
      await _settle(tester);
      expect(find.text(en.gcvPbNetworkBrand('Dahua')), findsOneWidget);
      expect(find.textContaining('Imou'), findsNothing);
    });

    testWidgets('Imou keeps exactly today\'s words', (tester) async {
      _phone(tester);
      await tester.pumpWidget(
        _app(
          CctvPlaybackScreen(cameraId: 11, brand: 'imou', source: GapFakePlayback(), clock: gapNow),
        ),
      );
      await _settle(tester);
      expect(find.text(en.gcvPbIntro), findsOneWidget);
      expect(pbBrandName('imou'), '');
      expect(pbBrandApp('dahua'), 'DMSS');
    });

    testWidgets('Bangla, dark, 200 % text: no overflow on either screen', (tester) async {
      _phone(tester);
      await tester.pumpWidget(
        _app(
          CctvPlaybackScreen(
            cameraId: 21,
            brand: 'ezviz',
            source: GapFakePlayback(sdkOnly: true),
            clock: gapNow,
          ),
          lang: 'bn',
          scale: 2.0,
          dark: true,
        ),
      );
      await _settle(tester);
      await tester.tap(find.byKey(const ValueKey('gcv-pb-hour-10')));
      await _settle(tester);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(
        _app(
          CctvClipsScreen(source: _BrandClips(), siteId: 1, owner: true),
          lang: 'bn',
          scale: 2.0,
          dark: true,
        ),
      );
      await _settle(tester);
      expect(tester.takeException(), isNull);
    });
  });

  // owner decision 016 (24 Dec): a watch never deletes the evidence; the
  // clip stays until its keep time or the owner's own delete; save to phone
  group('alert clip: kept until expiry, owner delete, save to phone', () {
    Uint8List jpeg() => Uint8List.fromList(img.encodeJpg(img.Image(width: 8, height: 6)));
    CashClip clip() => cashClipPreview([jpeg(), jpeg(), jpeg()]);
    final until = DateTime(2026, 11, 18, 14, 30);

    testWidgets('owner: keep-until line, save to phone, delete asks first', (tester) async {
      _phone(tester);
      final cash = FakeCashGuard();
      final saved = <int>[];
      await tester.pumpWidget(_app(Scaffold(
          body: CashClipSheet(
              source: cash, eventId: 5, owner: true, preview: clip(),
              previewKeptUntil: until,
              saver: (c, id) async {
                saved.add(id);
                return 'ok';
              }))));
      await _settle(tester);
      expect(find.text(en.cgClipKeptUntilOwner('18/11 14:30')), findsOneWidget);
      expect(find.text(en.cgClipDeleteOnView), findsNothing);
      // save to phone: only on the tap, the saver gets the decrypted clip
      await tester.tap(find.byKey(const ValueKey('cg-clip-save')));
      await _settle(tester);
      expect(saved, [5]);
      expect(find.text(en.cgClipSavedPhone), findsOneWidget);
      // delete: asked inline first; "Keep it" keeps it
      await tester.tap(find.byKey(const ValueKey('cg-clip-delete')));
      await _settle(tester);
      expect(find.text(en.cgClipDeleteAsk), findsOneWidget);
      await tester.tap(find.text(en.cgClipDeleteKeep));
      await _settle(tester);
      expect(cash.calls.where((c) => c.startsWith('delete:')), isEmpty);
      await tester.tap(find.byKey(const ValueKey('cg-clip-delete')));
      await _settle(tester);
      await tester.tap(find.byKey(const ValueKey('cg-clip-delete-yes')));
      await _settle(tester);
      expect(cash.calls, contains('delete:5'));
      expect(find.text(en.cgClipDeletedNow), findsOneWidget);
      expect(find.byKey(const ValueKey('cg-clip-delete')), findsNothing);
      expect(find.byKey(const ValueKey('cg-clip-save')), findsOneWidget); // still on screen
    });

    testWidgets('a failed save says so; an old phone is told to use Share', (tester) async {
      _phone(tester);
      for (final (r, text) in [('error', en.cgClipSaveFailed), ('unsupported', en.md1SaveOld)]) {
        await tester.pumpWidget(_app(Scaffold(
            body: CashClipSheet(
                key: UniqueKey(), source: FakeCashGuard(), eventId: 6, owner: true,
                preview: clip(), saver: (c, id) async => r))));
        await _settle(tester);
        await tester.tap(find.byKey(const ValueKey('cg-clip-save')));
        await _settle(tester);
        expect(find.text(text), findsOneWidget, reason: r);
        await tester.pump(const Duration(seconds: 5));
        await _settle(tester);
      }
    });

    testWidgets('a family viewer can save but never delete', (tester) async {
      _phone(tester);
      await tester.pumpWidget(_app(Scaffold(
          body: CashClipSheet(
              source: FakeCashGuard(), eventId: 7, owner: false, preview: clip(),
              previewKeptUntil: until, saver: (c, id) async => 'ok'))));
      await _settle(tester);
      expect(find.byKey(const ValueKey('cg-clip-save')), findsOneWidget);
      expect(find.byKey(const ValueKey('cg-clip-delete')), findsNothing);
      expect(find.text(en.cgClipKeptUntilViewer('18/11 14:30')), findsOneWidget);
    });

    testWidgets('Bangla, dark, 200 % text with the delete question open', (tester) async {
      _phone(tester);
      await tester.pumpWidget(_app(
          Scaffold(
              body: CashClipSheet(
                  source: FakeCashGuard(), eventId: 8, owner: true, preview: clip(),
                  previewKeptUntil: until, saver: (c, id) async => 'ok')),
          lang: 'bn', scale: 2.0, dark: true));
      await _settle(tester);
      await tester.ensureVisible(find.byKey(const ValueKey('cg-clip-delete')));
      await tester.tap(find.byKey(const ValueKey('cg-clip-delete')));
      await _settle(tester);
      expect(tester.takeException(), isNull);
    });

    test('the saved file is a real animated GIF of the frames', () {
      final gif = clipToGif([jpeg(), jpeg()], 5);
      expect(String.fromCharCodes(gif.sublist(0, 6)), 'GIF89a');
      expect(() => clipToGif([Uint8List.fromList([1, 2, 3])], 5), throwsStateError);
    });
  });
}
