// mock-01-21 (owner mockups 01 + 21, board row 41) — widget tests:
//   01 train points   balance, this month, rate, redeem posts once, every
//                     history kind (incl. "not counted" with 0), empty state
//   01 travel shared  people + summary, the change banner (Undo / OK post the
//                     right change), "Added by", cost split, add a line
//   21 as-of line     gps / cell / checkin / text / predicted / timetable,
//                     Dhaka time, Bangla digits
//   21 station time   the bold "At Bogura: 15:41" line under the plain times
// Bangla first, dark, 200 % text without overflow. Made-up data only.
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/api.dart';
import 'package:assisto/feature_flags.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/life/travel_shared_screen.dart';
import 'package:assisto/screens/train/train_points_screen.dart';
import 'package:assisto/screens/train/train_tracker_screen.dart';
import 'package:assisto/screens/train/train_v2_widgets.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/train/train_fgs.dart';
import 'package:assisto/train/train_offline.dart';
import 'package:assisto/train/train_share_service.dart';
import 'package:assisto/train/train_v2_native.dart';

import 'fake_train.dart';
import 'fake_travel_shared.dart';

class _Fake extends ApiClient {
  _Fake({this.empty = false, this.bn = true});
  final bool empty, bn;
  final posts = <(String, Map<String, dynamic>)>[];
  @override
  Future<Map<String, dynamic>> getJson(String path) async =>
      fakeTravelSharedGet(path, bn: bn, empty: empty) ??
      fakeTrainGet(path, bn: bn, empty: empty) ??
      <String, dynamic>{};

  @override
  Future<Map<String, dynamic>> postJson(String path, [Map<String, dynamic> body = const {}]) async {
    posts.add((path, Map.of(body)));
    return fakeTravelSharedPost(path, body, bn: bn) ?? fakeTrainPost(path, body) ?? {'ok': true};
  }
}

Widget _app(Widget child, ApiClient api, {String lang = 'bn', bool dark = false, double scale = 1}) {
  final s = AppState();
  s.api = api;
  s.locale = Locale(lang);
  s.loading = false;
  return ChangeNotifierProvider<AppState>.value(
    value: s,
    child: MaterialApp(
      theme: AssistoTheme.light,
      darkTheme: AssistoTheme.dark,
      themeMode: dark ? ThemeMode.dark : ThemeMode.light,
      locale: Locale(lang),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      builder: (ctx, w) =>
          MediaQuery(data: MediaQuery.of(ctx).copyWith(textScaler: TextScaler.linear(scale)), child: w!),
      home: child,
    ),
  );
}

void _tall(WidgetTester t, {double w = 360}) {
  t.view.physicalSize = Size(w * 3, 9000);
  t.view.devicePixelRatio = 3;
  addTearDown(t.view.reset);
}

final _bn = lookupAppLocalizations(const Locale('bn'));
final _en = lookupAppLocalizations(const Locale('en'));

void _noAsciiDigits(WidgetTester t) {
  for (final w in t.widgetList<Text>(find.byType(Text))) {
    final s = w.data ?? w.textSpan?.toPlainText() ?? '';
    expect(RegExp(r'[0-9]').hasMatch(s), isFalse, reason: s);
  }
}

String _hm(String iso) => trainHm(iso);

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    TrainFgs.disabled = true;
    TrainNative.disabledForTests = true;
    TrainShareController.I = TrainShareController(useService: false, persist: false);
    TrainOutbox.I = TrainOutbox();
    TrainOfflineStore.I = TrainOfflineStore(dir: Directory.systemTemp.createTempSync('m0121'));
    FeatureFlags.instance.debugOverride = {'dest_alarm': true, 'train_tracker': true};
  });
  tearDown(() {
    FeatureFlags.instance.debugOverride = null;
    trainLiveAsOfCase = null;
  });

  // ------------------------------------------------------------ 21 as-of
  group('21: as-of line', () {
    const at = '2026-11-03T08:10:00Z'; // 14:10 Dhaka
    Map<String, dynamic> v(String kind, [int n = 3]) => {
          'asof': {'kind': kind, 'at': kind == 'predicted' || kind == 'timetable' ? null : at, 'n': n}
        };
    test('every source says when and from where (Dhaka time)', () {
      expect(trainAsOfLine(_en, v('gps'), _hm), 'As of 14:10 · GPS from 3 riders');
      expect(trainAsOfLine(_en, v('gps', 1), _hm), 'As of 14:10 · GPS from 1 rider');
      expect(trainAsOfLine(_en, v('cell'), _hm), "As of 14:10 · riders' mobile towers");
      expect(trainAsOfLine(_en, v('checkin'), _hm), 'As of 14:10 · a station report');
      expect(trainAsOfLine(_en, v('text'), _hm), 'As of 14:10 · a shared 16318 reply or post');
      expect(trainAsOfLine(_en, v('predicted'), _hm), 'Estimate · the usual delay on this day, not live');
      expect(trainAsOfLine(_en, v('timetable'), _hm), 'Estimate · the official timetable, not live');
      expect(trainAsOfLine(_bn, v('gps'), _hm), 'সর্বশেষ 14:10 · 3 জন যাত্রীর GPS'); // digits localised by the screen
      expect(trainAsOfLine(_en, {'asof': {'kind': 'gps', 'at': null, 'n': 3}}, _hm), isNull);
      expect(trainAsOfLine(_en, const {}, _hm), isNull); // an older server: no line
    });

    for (final c in [('live', 'tr2FreshLive'), ('text', 'text'), ('predicted', 'predicted')]) {
      testWidgets('live screen shows the line under the chips (${c.$1}, bn digits)', (t) async {
        _tall(t);
        trainLiveAsOfCase = c.$1 == 'live' ? null : c.$1;
        await t.pumpWidget(_app(const TrainLiveScreen(no: '701', date: '2026-11-03', showAds: false), _Fake()));
        await t.pumpAndSettle();
        final line = t.widget<Text>(find.byKey(const ValueKey('mao_line'))).data!;
        if (c.$1 == 'live') expect(line, startsWith('সর্বশেষ '));
        if (c.$1 == 'live') expect(line, endsWith('৩ জন যাত্রীর GPS'));
        if (c.$1 == 'text') expect(line, endsWith('শেয়ার করা ১৬৩১৮ উত্তর বা পোস্ট'));
        if (c.$1 == 'predicted') expect(line, _bn.maoPredicted);
        expect(RegExp(r'[0-9]').hasMatch(line), isFalse, reason: line);
        // the line sits below the freshness chip
        expect(t.getTopLeft(find.byKey(const ValueKey('mao_line'))).dy,
            greaterThan(t.getTopLeft(find.byKey(const ValueKey('tr2_fresh'))).dy));
      });
    }
  });

  // ------------------------------------------------------------ 21 station time
  group('21: time at the searched station', () {
    test('bold line text; none for the first station or a plain search', () {
      final rows = trainSearchBogura();
      expect(trainAtStationLine(_en, rows[1], false), 'At Bogura: 15:41');
      expect(trainAtStationLine(_bn, rows[1], true), 'বগুড়া স্টেশনে: 15:41');
      expect(trainAtStationLine(_en, rows[0], false), 'At Bogura: 10:19');
      expect(trainAtStationLine(_en, trainSummary701(), false), isNull);
      final origin = {...rows[1], 'at': {'bn': 'ঢাকা', 'en': 'Dhaka', 'dep': '09:10', 'time': '09:10'}};
      expect(trainAtStationLine(_en, origin, false), isNull);
    });

    for (final lang in ['bn', 'en']) {
      testWidgets('list: grey own times + bold station time + off-day ($lang)', (t) async {
        _tall(t);
        await t.pumpWidget(_app(
            TrainTrackerScreen(initialQuery: lang == 'bn' ? 'বগুড়া' : 'Bogura'), _Fake(bn: lang == 'bn'),
            lang: lang));
        await t.pumpAndSettle();
        final grey = t.widget<Text>(find.byKey(const ValueKey('tr2_times_771'))).data!;
        final bold = t.widget<Text>(find.byKey(const ValueKey('tr2_at_771')));
        if (lang == 'en') {
          expect(grey, 'Leaves 09:10 · arrives 19:00');
          expect(bold.data, 'At Bogura: 15:41');
        } else {
          expect(grey, 'ছাড়ে ০৯:১০ · পৌঁছায় ১৯:০০');
          expect(bold.data, 'বগুড়া স্টেশনে: ১৫:৪১');
          _noAsciiDigits(t);
        }
        expect(bold.style!.fontWeight, FontWeight.w700);
        expect(find.byKey(const ValueKey('tr2_at_713')), findsOneWidget);
        expect(find.byKey(const ValueKey('tr2_offday_771')), findsOneWidget);
        expect(find.byKey(const ValueKey('tr2_offday_713')), findsNothing);
        // bold line under the grey line
        expect(t.getTopLeft(find.byKey(const ValueKey('tr2_at_771'))).dy,
            greaterThan(t.getTopLeft(find.byKey(const ValueKey('tr2_times_771'))).dy));
      });
    }

    testWidgets('the rider-points entry opens the points page', (t) async {
      _tall(t);
      await t.pumpWidget(_app(const TrainTrackerScreen(), _Fake()));
      await t.pumpAndSettle();
      await t.ensureVisible(find.byKey(const ValueKey('mtp_open')));
      await t.tap(find.byKey(const ValueKey('mtp_open')));
      await t.pumpAndSettle();
      expect(find.byType(TrainPointsScreen), findsOneWidget);
    });
  });

  // ------------------------------------------------------------ 01 points
  group('01: rider points', () {
    testWidgets('balance, month, rate, every history kind (bn digits)', (t) async {
      _tall(t);
      await t.pumpWidget(_app(const TrainPointsScreen(), _Fake()));
      await t.pumpAndSettle();
      expect(find.text('১৮৫ পয়েন্ট'), findsOneWidget);
      expect(find.text('এই মাসে ৬০ পয়েন্ট বেড়েছে'), findsOneWidget);
      expect(find.text('১০০ পয়েন্ট = ১০ AI ক্রেডিট'), findsOneWidget);
      expect(find.text('রংপুর এক্সপ্রেস ৭৭১ — লাইভ শেয়ার'), findsOneWidget);
      expect(find.textContaining('৩ ঘণ্টা ১০ মিনিট'), findsOneWidget);
      expect(find.text(_bn.mtpCheckin), findsOneWidget);
      expect(find.textContaining('বগুড়া · '), findsOneWidget);
      expect(find.text(_bn.mtpText), findsOneWidget);
      expect(find.textContaining('একতা এক্সপ্রেস · '), findsOneWidget);
      expect(find.text(_bn.mtpNotCounted), findsOneWidget);
      expect(find.text(_bn.mtpNotCountedFar), findsOneWidget);
      for (final p in ['+৪০', '+১০', '+৫', '০']) {
        expect(find.text(p), findsOneWidget, reason: p);
      }
      expect(find.text(_bn.mtpTrust), findsOneWidget);
      _noAsciiDigits(t);
    });

    testWidgets('redeem posts once and says how many credits', (t) async {
      _tall(t);
      final api = _Fake();
      await t.pumpWidget(_app(const TrainPointsScreen(), api, lang: 'en'));
      await t.pumpAndSettle();
      await t.tap(find.byKey(const ValueKey('mtp_redeem')));
      await t.pumpAndSettle();
      expect(api.posts.where((p) => p.$1 == '/train/points/redeem').length, 1);
      expect(find.text('10 AI credits added'), findsOneWidget);
    });

    testWidgets('empty: honest how-to, redeem off with the reason', (t) async {
      _tall(t);
      await t.pumpWidget(_app(const TrainPointsScreen(), _Fake(empty: true), lang: 'en'));
      await t.pumpAndSettle();
      expect(find.byKey(const ValueKey('mtp_empty')), findsOneWidget);
      final b = t.widget<ButtonStyleButton>(find.byKey(const ValueKey('mtp_redeem')));
      expect(b.onPressed, isNull);
      expect(find.text('You can redeem once you have 100 points.'), findsOneWidget);
    });
  });

  // ------------------------------------------------------------ 01 shared trip
  group('01: shared trip plan', () {
    testWidgets('people, summary, banner, lines with who added them, split (bn)', (t) async {
      _tall(t);
      await t.pumpWidget(_app(const SharedTripScreen(tripId: 5), _Fake()));
      await t.pumpAndSettle();
      expect(find.text('৩ জন একসাথে এডিট করছেন'), findsOneWidget);
      expect(find.text('২৬–২৮ ডিসেম্বর · ৩ দিন · বাস + হোটেল'), findsOneWidget);
      expect(find.text('সাকিব বদলেছেন: হোটেল চেক-আউট সকাল ১১:০০ → দুপুর ১২:০০'), findsOneWidget);
      expect(find.text('দিন ১ · ২৬ ডিসেম্বর'), findsOneWidget);
      expect(find.text('সকাল ৭:৩০ — ঢাকা থেকে বাস'), findsOneWidget);
      expect(find.text('বিকেল ৪:০০ — হোটেলে চেক-ইন'), findsOneWidget);
      expect(find.text('সন্ধ্যা ৬:০০ — লাবণী সৈকত'), findsOneWidget);
      expect(find.text(_bn.mtsAddedByMe), findsOneWidget);
      expect(find.text('রিনা যোগ করেছেন'), findsOneWidget);
      expect(find.text('৳১৮,৬০০'), findsOneWidget);
      expect(find.text('৳৬,২০০'), findsOneWidget);
      expect(find.text('৳১,৪০০'), findsOneWidget);
      expect(find.text('রিনা পাবেন'), findsOneWidget);
      expect(find.text(_bn.mtsPrivacy), findsOneWidget);
      expect(find.byKey(const ValueKey('mts_add_person')), findsOneWidget); // creator
      _noAsciiDigits(t);
    });

    testWidgets('Undo posts the undo of THAT change; OK posts seen; banner goes', (t) async {
      _tall(t);
      final api = _Fake(bn: false);
      await t.pumpWidget(_app(const SharedTripScreen(tripId: 5), api, lang: 'en'));
      await t.pumpAndSettle();
      expect(find.text('Sakib changed: hotel check-out 11:00 → 12:00'), findsOneWidget);
      await t.tap(find.byKey(const ValueKey('mts_undo')));
      await t.pumpAndSettle();
      expect(api.posts.last.$1, '/travel/shared/5/changes/31/undo');
      expect(find.byKey(const ValueKey('mts_pending')), findsNothing);

      final api2 = _Fake(bn: false);
      await t.pumpWidget(_app(const SharedTripScreen(tripId: 5, key: ValueKey('again')), api2, lang: 'en'));
      await t.pumpAndSettle();
      await t.tap(find.byKey(const ValueKey('mts_ok')));
      await t.pumpAndSettle();
      expect(api2.posts.last.$1, '/travel/shared/5/changes/31/seen');
      expect(find.byKey(const ValueKey('mts_pending')), findsNothing);
    });

    testWidgets('add a line: the sheet posts what, 24 h time, day and type', (t) async {
      _tall(t);
      final api = _Fake(bn: false);
      await t.pumpWidget(_app(const SharedTripScreen(tripId: 5), api, lang: 'en'));
      await t.pumpAndSettle();
      await t.ensureVisible(find.byKey(const ValueKey('mts_add_line')));
      await t.tap(find.byKey(const ValueKey('mts_add_line')));
      await t.pumpAndSettle();
      await t.enterText(find.byKey(const ValueKey('mts_f_what')), 'Himchari');
      await t.enterText(find.byKey(const ValueKey('mts_f_time')), '9:15');
      await t.tap(find.byKey(const ValueKey('mts_kind_beach')));
      await t.pump();
      await t.ensureVisible(find.byKey(const ValueKey('mts_f_save')));
      await t.tap(find.byKey(const ValueKey('mts_f_save')));
      await t.pumpAndSettle();
      final p = api.posts.singleWhere((p) => p.$1 == '/travel/shared/5/items');
      expect(p.$2, {'title': 'Himchari', 'time': '9:15', 'kind': 'beach', 'day': '2026-12-26'});
    });

    testWidgets('tap a line -> change it (sends the version it saw)', (t) async {
      _tall(t);
      final api = _Fake(bn: false);
      await t.pumpWidget(_app(const SharedTripScreen(tripId: 5), api, lang: 'en'));
      await t.pumpAndSettle();
      await t.tap(find.byKey(const ValueKey('mts_item_12')));
      await t.pumpAndSettle();
      await t.enterText(find.byKey(const ValueKey('mts_f_time')), '15:30');
      await t.ensureVisible(find.byKey(const ValueKey('mts_f_save')));
      await t.tap(find.byKey(const ValueKey('mts_f_save')));
      await t.pumpAndSettle();
      final p = api.posts.singleWhere((p) => p.$1 == '/travel/shared/5/items/12');
      expect((p.$2['time'], p.$2['version'], p.$2['kind']), ('15:30', 1, 'hotel'));
    });

    for (final dark in [false, true]) {
      testWidgets('200 % text, 360 dp, ${dark ? 'dark' : 'light'}: no overflow (points + plan)', (t) async {
        _tall(t);
        await t.pumpWidget(_app(const SharedTripScreen(tripId: 5), _Fake(), dark: dark, scale: 2));
        await t.pumpAndSettle();
        expect(t.takeException(), isNull);
        await t.pumpWidget(_app(const TrainPointsScreen(), _Fake(), dark: dark, scale: 2));
        await t.pumpAndSettle();
        expect(t.takeException(), isNull);
      });
    }
  });
}
