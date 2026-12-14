// cm-invite-count (6 Dec owner order):
//  * member / follower counts read "1 member" / "2 members" in English and
//    Bangla digits + "jon sodossho" (no plural) in Bangla, app-wide;
//  * a community / channel link opened WITHOUT the app sends people to Google
//    Play with an install referrer (cm=<code> / ch=<handle>&k=<code>); the
//    app reads it once and opens the community join screen after sign-in.
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/invite/invite_link.dart';
import 'package:assisto/invite/space_link.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/widgets/count_text.dart';

// made-up sample codes (never a real community)
const _cm = 'k7mq2w9xpd';
const _bnZero = 0x09E6;
String _bnDigits(String s) => String.fromCharCodes(s.codeUnits
    .map((c) => c >= 0x30 && c <= 0x39 ? _bnZero + c - 0x30 : c));
const _bnMember = 'জন সদস্য';
const _bnFollower =
    'জন ফলোয়ার';

Future<String> _render(WidgetTester tester, String lang,
    String Function(BuildContext) f) async {
  late String out;
  await tester.pumpWidget(MaterialApp(
    locale: Locale(lang),
    localizationsDelegates: AppLocalizations.localizationsDelegates,
    supportedLocales: AppLocalizations.supportedLocales,
    home: Builder(builder: (c) {
      out = f(c);
      return Text(out);
    }),
  ));
  await tester.pumpAndSettle();
  return out;
}

void main() {
  group('count digits', () {
    test('grouping + Bangla digits', () {
      expect(countDigits(0, bn: false), '0');
      expect(countDigits(1, bn: false), '1');
      expect(countDigits(999, bn: false), '999');
      expect(countDigits(12500, bn: false), '12,500');
      expect(countDigits(1234567, bn: false), '1,234,567');
      expect(countDigits(12500, bn: true), _bnDigits('12,500'));
      expect(countDigits(1234567, bn: true).contains(RegExp('[0-9]')), isFalse);
    });

    test('countOf tolerates JSON shapes', () {
      expect(countOf(3), 3);
      expect(countOf(3.0), 3);
      expect(countOf('7'), 7);
      expect(countOf(null), 0);
      expect(countOf('x'), 0);
      expect(countOf(-2), 0);
    });
  });

  group('member / follower count text', () {
    testWidgets('English is plural-correct', (tester) async {
      Future<String> m(int n) =>
          _render(tester, 'en', (c) => memberCountText(c, n));
      expect(await m(1), '1 member');
      expect(await m(2), '2 members');
      expect(await m(0), '0 members');
      expect(await m(12500), '12,500 members');
      expect(await _render(tester, 'en', (c) => followerCountText(c, 1)),
          '1 follower');
      expect(await _render(tester, 'en', (c) => followerCountText(c, 5)),
          '5 followers');
    });

    testWidgets('Bangla: Bangla digits, no plural form', (tester) async {
      Future<String> m(Object? n) =>
          _render(tester, 'bn', (c) => memberCountText(c, n));
      expect(await m(1), '${_bnDigits('1')} $_bnMember');
      expect(await m(2), '${_bnDigits('2')} $_bnMember');
      expect(await m(0), '${_bnDigits('0')} $_bnMember');
      expect(await m(12500), '${_bnDigits('12,500')} $_bnMember');
      expect(await m('3'), '${_bnDigits('3')} $_bnMember');
      expect(await _render(tester, 'bn', (c) => followerCountText(c, 1)),
          '${_bnDigits('1')} $_bnFollower');
    });
  });

  group('community link -> fresh install referrer', () {
    setUp(() {
      SharedPreferences.setMockInitialValues({});
      SpaceLink.resetPendingForTest();
      PendingInvite.resetForTest();
    });

    test('referrer parsing', () {
      final a = SpaceLink.fromReferrer('cm=$_cm&utm_source=google-play');
      expect(a!.isChannel, isFalse);
      expect(a.code, _cm);
      expect(a.path, '/cm/$_cm');
      final b = SpaceLink.fromReferrer('ch=rain_news&k=ab3d5f7h9k');
      expect(b!.isChannel, isTrue);
      expect(b.handle, 'rain_news');
      expect(b.code, 'ab3d5f7h9k');
      expect(b.path, '/ch/rain_news?k=ab3d5f7h9k');
      expect(SpaceLink.fromReferrer('ch=rain_news')!.path, '/ch/rain_news');
      expect(SpaceLink.fromReferrer('utm_source=google-play'), isNull);
      expect(SpaceLink.fromReferrer('cm=ab'), isNull); // too short
      expect(SpaceLink.fromReferrer(null), isNull);
      expect(SpaceLink.fromReferrer(''), isNull);
      // a circle referrer is not a community
      expect(SpaceLink.fromReferrer('ci=ABCDEFGHJK'), isNull);
    });

    test('the shared https link parses (installed app, App Link)', () {
      final l = SpaceLink.parse('https://lifeassisto.com/cm/$_cm');
      expect(l!.path, '/cm/$_cm');
      expect(SpaceLink.parse('https://evil.example/cm/$_cm'), isNull);
      expect(SpaceLink.isSpacePath('/cm/$_cm'), isTrue);
      final r = SpaceLink.route(const RouteSettings(name: '/cm/$_cm'),
          (l) => Text(l.code));
      expect(r, isA<MaterialPageRoute<void>>());
    });

    test('install referrer cm=<code> -> pending community, persisted',
        () async {
      const ch = MethodChannel('test/cm_referrer');
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(ch, (call) async => 'cm=$_cm');
      expect(await PendingInvite.readReferrerOnce(channel: ch), isNull);
      expect(SpaceLink.pending?.path, '/cm/$_cm');
      expect(PendingInvite.code.value, isNull); // not a circle invite
      await Future<void>.delayed(const Duration(milliseconds: 20));
      // app killed before sign-in: the next launch brings it back
      SpaceLink.resetPendingForTest();
      await SpaceLink.restore();
      expect(SpaceLink.pending?.path, '/cm/$_cm');
      // opened after sign-in -> forgotten (also on disk)
      SpaceLink.pending = null;
      await Future<void>.delayed(const Duration(milliseconds: 20));
      await SpaceLink.restore();
      expect(SpaceLink.pending, isNull);
    });

    test('a saved link older than 7 days is dropped', () async {
      SharedPreferences.setMockInitialValues({
        'sl_pending_path': '/cm/$_cm',
        'sl_pending_at': DateTime.now()
            .subtract(const Duration(days: 8))
            .millisecondsSinceEpoch,
      });
      await SpaceLink.restore();
      expect(SpaceLink.pending, isNull);
    });
  });
}
