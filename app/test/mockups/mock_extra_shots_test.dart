// mock-01-21 (owner mockups 21_train_asof_line / 21_train_station_time):
// the train screens the owner's mockup 21 shows, pumped with their OWN fake
// server answers (a station search for Bogura; a live page whose answer
// carries the "as of / from where" fields) so that the SAME test renders on
// main ("before": no as-of line, the old grey station line) and on the
// branch ("after"). .github/workflows/mock-compare.yml copies this file into
// the main checkout too — it only uses APIs that exist on both.
//
// Writes <shot>_<bn|en>_<light|dark>.png into $ASSISTO_SHOT_DIR (the gallery's
// naming). Without $ASSISTO_SHOT_DIR + ASSISTO_DESIGN_SIDE every test is skipped.
// Made-up data only.
import 'dart:io';
import 'dart:ui' as ui;

import 'package:assisto/api.dart';
import 'package:assisto/feature_flags.dart' show FeatureFlags;
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/train/train_tracker_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/train/train_fgs.dart';
import 'package:assisto/train/train_offline.dart';
import 'package:assisto/train/train_share_service.dart';
import 'package:assisto/train/train_v2_native.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../fake_train.dart' show trainLive701;
import '../screenshots_test.dart' show gallerySetUpAll;

final _out = Platform.environment['ASSISTO_SHOT_DIR'];
final _side = Platform.environment['ASSISTO_DESIGN_SIDE']; // before | after

Map<String, dynamic> _st(String id, String bn, String en) => {'id': id, 'bn': bn, 'en': en};

/// Bogura searched: two trains with the official time AT Bogura; 771's
/// weekly off day falls on today (Dhaka) so the red line shows.
List<Map<String, dynamic>> _bogura() {
  final w = DateTime.now().toUtc().add(const Duration(hours: 6));
  final off = DateTime.utc(w.year, w.month, w.day).weekday - 1;
  return [
    {'no': '713', 'name_bn': 'করতোয়া এক্সপ্রেস', 'name_en': 'Karatoa Express',
     'from': _st('santahar', 'সান্তাহার', 'Santahar'), 'to': _st('burimari', 'বুড়িমারী', 'Burimari'),
     'dep': '09:25', 'arr': '16:00', 'off_days': <int>[], 'approved': true,
     'at': {..._st('bogura', 'বগুড়া', 'Bogura'), 'arr': '10:17', 'dep': '10:19', 'time': '10:19'}},
    {'no': '771', 'name_bn': 'রংপুর এক্সপ্রেস', 'name_en': 'Rangpur Express',
     'from': _st('dhaka', 'ঢাকা', 'Dhaka'), 'to': _st('rangpur', 'রংপুর', 'Rangpur'),
     'dep': '09:10', 'arr': '19:00', 'off_days': [off], 'approved': true,
     'at': {..._st('bogura', 'বগুড়া', 'Bogura'), 'arr': '15:36', 'dep': '15:41', 'time': '15:41'}},
  ];
}

/// The live page answer for one as-of case: live (3 riders' GPS), a
/// 12-minute-old shared 16318 reply, a learned usual delay ("predicted").
Map<String, dynamic> _live(String which) {
  final v = trainLive701(live: which != 'predicted');
  final now = DateTime.now().toUtc();
  switch (which) {
    case 'live':
      v['asof'] = {'kind': 'gps', 'at': now.subtract(const Duration(seconds: 25)).toIso8601String(), 'n': 3};
      break;
    case 'text':
      final at = now.subtract(const Duration(minutes: 12)).toIso8601String();
      v['freshness'] = {'state': 'stale', 'age_s': 720, 'updated_at': at};
      v['asof'] = {'kind': 'text', 'at': at, 'n': 1};
      v['live'] = {...(v['live'] as Map), 'age_s': 720};
      break;
    default:
      v['freshness'] = {'state': 'predicted', 'age_s': null, 'updated_at': null};
      v['asof'] = {'kind': 'predicted', 'at': null, 'n': 0};
  }
  return v;
}

class _Api extends ApiClient {
  _Api(this.which);
  final String which;
  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    if (path.startsWith('/train/search')) {
      final q = (Uri.tryParse(path)?.queryParameters['q'] ?? '').toLowerCase();
      return {'trains': q.contains('bog') || q.contains('বগু') ? _bogura() : <Map<String, dynamic>>[]};
    }
    if (path.contains('/live')) return _live(which);
    if (path.startsWith('/train/config')) {
      return {'enabled': true, 'dest_alarm': true, 'map': {'tile_url': ''}};
    }
    if (path.startsWith('/train/offline/meta')) return {'version': 'x', 'size_bytes': 431000};
    if (path.contains('/seat')) return {'answers': 0, 'verify_n': 3};
    return <String, dynamic>{};
  }

  @override
  Future<Map<String, dynamic>> postJson(String path, [Map<String, dynamic> body = const {}]) async =>
      {'ok': true};
}

typedef _Shot = ({Widget Function() build, String api, Future<void> Function(WidgetTester, String)? act});

final _shots = <String, _Shot>{
  'mst_station_time': (
    build: () => const TrainTrackerScreen(),
    api: 'live',
    act: (tester, lang) async {
      await tester.enterText(find.byType(TextField).first, lang == 'bn' ? 'বগুড়া' : 'Bogura');
      await tester.pump(const Duration(milliseconds: 400)); // the search debounce
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 300)));
      for (var i = 0; i < 6; i++) {
        await tester.pump(const Duration(milliseconds: 80));
      }
    },
  ),
  'mao_live': (build: () => const TrainLiveScreen(no: '771', date: '2026-11-03', showAds: false), api: 'live', act: null),
  'mao_text': (build: () => const TrainLiveScreen(no: '771', date: '2026-11-03', showAds: false), api: 'text', act: null),
  'mao_predicted': (
    build: () => const TrainLiveScreen(no: '771', date: '2026-11-03', showAds: false),
    api: 'predicted',
    act: null
  ),
};

void main() {
  final skip = _out == null || _side == null;

  setUpAll(() async {
    if (skip) return;
    await gallerySetUpAll();
    Directory(_out!).createSync(recursive: true);
  });

  setUp(() {
    SharedPreferences.setMockInitialValues({});
    TrainFgs.disabled = true;
    TrainNative.disabledForTests = true;
    TrainShareController.I = TrainShareController(useService: false, persist: false);
    TrainOfflineStore.I = TrainOfflineStore(dir: Directory.systemTemp.createTempSync('mockshots'));
    FeatureFlags.instance.debugOverride = {'dest_alarm': true, 'train_tracker': true};
  });
  tearDown(() => FeatureFlags.instance.debugOverride = null);

  const variants = [('bn', Brightness.light), ('en', Brightness.light), ('bn', Brightness.dark)];
  _shots.forEach((name, s) {
    for (final (lang, br) in variants) {
      final dark = br == Brightness.dark;
      testWidgets('mock shot $name $lang ${dark ? 'dark' : 'light'}', skip: skip, (tester) async {
        debugDisableShadows = false;
        addTearDown(() => debugDisableShadows = true);
        await tester.binding.setSurfaceSize(const Size(360, 800));
        addTearDown(() => tester.binding.setSurfaceSize(null));
        final app = AppState()
          ..api = _Api(s.api)
          ..locale = Locale(lang)
          ..loading = false;
        final key = GlobalKey();
        await tester.pumpWidget(ChangeNotifierProvider<AppState>.value(
          value: app,
          child: RepaintBoundary(
            key: key,
            child: MediaQuery(
              data: const MediaQueryData(size: Size(360, 800)),
              child: MaterialApp(
                debugShowCheckedModeBanner: false,
                locale: Locale(lang),
                supportedLocales: AppLocalizations.supportedLocales,
                localizationsDelegates: const [
                  AppLocalizations.delegate,
                  GlobalMaterialLocalizations.delegate,
                  GlobalWidgetsLocalizations.delegate,
                  GlobalCupertinoLocalizations.delegate,
                ],
                theme: AssistoTheme.light,
                darkTheme: AssistoTheme.dark,
                themeMode: dark ? ThemeMode.dark : ThemeMode.light,
                home: s.build(),
              ),
            ),
          ),
        ));
        await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 300)));
        for (var i = 0; i < 6; i++) {
          await tester.pump(const Duration(milliseconds: 80));
        }
        if (s.act != null) await s.act!(tester, lang);
        final boundary = key.currentContext!.findRenderObject() as RenderRepaintBoundary;
        final image = await tester.runAsync(() => boundary.toImage(pixelRatio: 2.0)) as ui.Image;
        final bytes = await tester.runAsync(() => image.toByteData(format: ui.ImageByteFormat.png));
        File('$_out/${name}_${lang}_${dark ? 'dark' : 'light'}.png').writeAsBytesSync(bytes!.buffer.asUint8List());
        image.dispose();
        // unmount (the live page's 30 s poll timer goes with it)
        await tester.pumpWidget(const SizedBox.shrink());
      });
    }
  });
}
