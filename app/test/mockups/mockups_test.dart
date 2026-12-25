// mockups (owner rule: a new screen needs a mockup image + the owner's "yes"
// BEFORE it is built). These are DESIGN MOCKUPS of not-yet-built screens,
// drawn with the app's real theme (AssistoTheme, DsTokens, DS V2 widgets,
// bundled Inter + Noto Sans Bengali). Nothing here is wired to app code and
// nothing is added under lib/.
//
// In CI this file only renders every mockup (a layout overflow fails the
// test, so a mockup can never show clipped text). PNGs are written only when
// ASSISTO_MOCKUP_DIR is set:
//   ASSISTO_MOCKUP_DIR=../owner_actions/mockups flutter test test/mockups/mockups_test.dart
// Files: <nn>_<feature>_<state>_<bn|en>[_dark].png at 360x800 (2x pixels).
import 'dart:io';
import 'dart:ui' as ui;

import 'package:assisto/assisto_share/share_card.dart';
import 'package:assisto/assisto_share/share_card_view.dart';
import 'package:assisto/ds/ds.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import '../app_fonts.dart';

final _outDir = Platform.environment['ASSISTO_MOCKUP_DIR'];

/// One mockup: [id] like `01_train_points`, built for bn / en.
class Mock {
  const Mock(this.id, this.build, {this.variants, this.size = const Size(360, 800)});
  final String id;
  final Widget Function(BuildContext c, bool bn) build;

  /// null = the usual bn, en, bn dark.
  final List<(String, Brightness)>? variants;
  final Size size;
}

// ---------------------------------------------------------------- helpers

String s(bool bn, String b, String e) => bn ? b : e;

Widget _page(BuildContext c, bool bn,
    {required String title,
    required List<Widget> children,
    Widget? bottom,
    List<Widget>? actions}) {
  final t = DsTokens.of(c);
  return Scaffold(
    backgroundColor: t.bg,
    appBar: AppBar(
      backgroundColor: t.bg,
      leading: BackButton(onPressed: () {}),
      title: Text(title),
      actions: actions,
    ),
    body: ListView(
      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.xs, Gap.lg, Gap.xl),
      children: children,
    ),
    bottomNavigationBar: bottom == null
        ? null
        : Container(
            color: t.bg,
            padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.md),
            child: bottom,
          ),
  );
}

Widget _gap([double h = Gap.md]) => SizedBox(height: h);

/// A soft notice box (info / success / warning / danger).
Widget _note(BuildContext c, IconData icon, String text,
    {String tone = 'info'}) {
  final t = DsTokens.of(c);
  final tk = Theme.of(c).extension<AssistoTokens>();
  final (Color bg, Color ink) = switch (tone) {
    'ok' => (t.successBg, t.successInk),
    'warn' => (
        tk?.warningContainer ?? t.cardAlt,
        tk?.onWarningContainer ?? t.text
      ),
    'danger' => (t.dangerBg, t.dangerInk),
    _ => (t.primarySoft, t.text),
  };
  return Container(
    padding: const EdgeInsets.all(Gap.md),
    decoration: BoxDecoration(
        color: bg, borderRadius: BorderRadius.circular(DsRadius.card)),
    child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Icon(icon, size: 20, color: ink),
      const SizedBox(width: Gap.sm),
      Expanded(
          child: Text(text,
              style: Theme.of(c).textTheme.bodyMedium?.copyWith(color: ink))),
    ]),
  );
}

Widget _title(BuildContext c, String text) => Text(text,
    style: Theme.of(c)
        .textTheme
        .titleMedium
        ?.copyWith(color: DsTokens.of(c).text, fontWeight: FontWeight.w700));

Widget _body(BuildContext c, String text, {bool muted = false, bool small = false}) {
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  return Text(text,
      style: (small ? tx.bodySmall : tx.bodyMedium)
          ?.copyWith(color: muted ? t.muted : t.text));
}

Widget _pill(BuildContext c, String text, {String tone = 'info', IconData? icon}) {
  final t = DsTokens.of(c);
  final (Color bg, Color ink) = switch (tone) {
    'ok' => (t.successBg, t.successInk),
    'danger' => (t.dangerBg, t.dangerInk),
    'muted' => (t.cardAlt, t.muted),
    'warn' => (
        Theme.of(c).extension<AssistoTokens>()?.warningContainer ?? t.cardAlt,
        Brand.warnInk(c)
      ),
    _ => (t.primarySoft, t.primaryInk),
  };
  return Container(
    padding: const EdgeInsets.symmetric(horizontal: Gap.sm + 2, vertical: 3),
    decoration: BoxDecoration(
        color: bg, borderRadius: BorderRadius.circular(DsRadius.chip)),
    child: Row(mainAxisSize: MainAxisSize.min, children: [
      if (icon != null) ...[Icon(icon, size: 14, color: ink), const SizedBox(width: 4)],
      Text(text,
          style: Theme.of(c)
              .textTheme
              .labelMedium
              ?.copyWith(color: ink, fontWeight: FontWeight.w600)),
    ]),
  );
}

/// Icon bubble used as a row leading.
Widget _bubble(BuildContext c, IconData icon, {Color? color, double size = 40}) {
  final t = DsTokens.of(c);
  final col = color ?? t.primary;
  return Container(
    width: size,
    height: size,
    decoration: BoxDecoration(
        color: col.withValues(alpha: t.isDark ? 0.22 : 0.12),
        borderRadius: BorderRadius.circular(DsRadius.small + 2)),
    child: Icon(icon, size: size * 0.55, color: t.isDark ? Color.lerp(col, Colors.white, 0.35) : col),
  );
}

/// A card holding rows separated by thin dividers.
Widget _group(BuildContext c, List<Widget> rows) {
  final t = DsTokens.of(c);
  return DsCard(
    padding: const EdgeInsets.symmetric(vertical: Gap.xs),
    child: Column(children: [
      for (var i = 0; i < rows.length; i++) ...[
        if (i > 0) Divider(height: 1, indent: Gap.lg, endIndent: Gap.lg, color: t.border),
        rows[i],
      ]
    ]),
  );
}

Widget _row(BuildContext c, String title,
        {String? sub, Widget? leading, Widget? trailing}) =>
    DsListRow(title: title, subtitle: sub, leading: leading, trailing: trailing);

Widget _toggleRow(BuildContext c, String title, String sub, bool on) => DsListRow(
    title: title,
    subtitle: sub,
    trailing: Switch(value: on, onChanged: (_) {}));

Widget _field(BuildContext c, String label, String value, {bool obscure = false, IconData? icon}) =>
    Padding(
      padding: const EdgeInsets.only(bottom: Gap.md),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(label,
            style: Theme.of(c).textTheme.labelLarge?.copyWith(
                color: DsTokens.of(c).text, fontWeight: FontWeight.w600)),
        const SizedBox(height: Gap.xs),
        TextField(
          controller: TextEditingController(text: value),
          obscureText: obscure,
          readOnly: true,
          minLines: 1,
          maxLines: obscure ? 1 : 3,
          decoration: InputDecoration(prefixIcon: icon == null ? null : Icon(icon)),
        ),
      ]),
    );

/// A stat block: big number + label.
Widget _stat(BuildContext c, String n, String label, {Color? color}) {
  final t = DsTokens.of(c);
  return Expanded(
    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(n,
          style: Theme.of(c).textTheme.titleLarge?.copyWith(
              color: color ?? t.text, fontWeight: FontWeight.w700)),
      Text(label, style: Theme.of(c).textTheme.bodySmall?.copyWith(color: t.muted)),
    ]),
  );
}

// ---------------------------------------------------------------- 01 train

Widget trainPoints(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  return _page(c, bn,
      title: s(bn, 'আমার যাত্রী-পয়েন্ট', 'My rider points'),
      children: [
        DsHeroCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              _bubble(c, Icons.stars_rounded, color: Brand.warning, size: 44),
              const SizedBox(width: Gap.md),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(s(bn, '১৮৫ পয়েন্ট', '185 points'),
                      style: tx.headlineSmall?.copyWith(color: t.text, fontWeight: FontWeight.w700)),
                  Text(s(bn, 'এই মাসে ৬০ পয়েন্ট বেড়েছে', '+60 this month'),
                      style: tx.bodyMedium?.copyWith(color: t.muted)),
                ]),
              ),
            ]),
            _gap(),
            _body(c, s(bn, 'আপনার দেওয়া সত্যি খবরে অন্য যাত্রীরা ট্রেন কোথায় দেখতে পান। ধন্যবাদ!',
                'Your true updates help other riders see where the train is. Thank you!')),
            _gap(),
            _body(c, s(bn, '১০০ পয়েন্ট = ১০ AI ক্রেডিট', '100 points = 10 AI credits'), muted: true),
            _gap(Gap.sm),
            DsButton(
                label: s(bn, 'ক্রেডিটে বদলান', 'Redeem for credits'),
                icon: Icons.redeem_rounded,
                expand: true,
                onPressed: () {}),
          ]),
        ),
        DsSectionHeader(s(bn, 'কীভাবে পেলেন', 'How you earned them')),
        _group(c, [
          _row(c, s(bn, 'রংপুর এক্সপ্রেস ৭৭১ — লাইভ শেয়ার', 'Rangpur Express 771 — live share'),
              sub: s(bn, '১৯ ডিসেম্বর · ৩ ঘণ্টা ১০ মিনিট', '19 Dec · 3 h 10 min'),
              leading: _bubble(c, Icons.train_rounded),
              trailing: _pill(c, s(bn, '+৪০', '+40'), tone: 'ok')),
          _row(c, s(bn, 'স্টেশনে চেক-ইন (আরেকজন মিলেছেন)', 'Station check-in (confirmed)'),
              sub: s(bn, 'বগুড়া · ১৯ ডিসেম্বর', 'Bogura · 19 Dec'),
              leading: _bubble(c, Icons.where_to_vote_rounded, color: Brand.success),
              trailing: _pill(c, s(bn, '+১০', '+10'), tone: 'ok')),
          _row(c, s(bn, '১৬৩১৮-এর খবর শেয়ার', '16318 reply shared'),
              sub: s(bn, 'একতা এক্সপ্রেস · ১৭ ডিসেম্বর', 'Ekota Express · 17 Dec'),
              leading: _bubble(c, Icons.sms_rounded, color: Brand.info),
              trailing: _pill(c, s(bn, '+৫', '+5'), tone: 'ok')),
          _row(c, s(bn, 'চেক-ইন গোনা হয়নি', 'Check-in not counted'),
              sub: s(bn, 'স্টেশন থেকে দূরে ছিলেন, কেউ মেলেননি', 'Too far from the station, nobody confirmed'),
              leading: _bubble(c, Icons.do_not_disturb_on_rounded, color: t.muted),
              trailing: _pill(c, s(bn, '০', '0'), tone: 'muted')),
        ]),
        _gap(),
        _note(c, Icons.verified_user_rounded,
            s(bn, 'পয়েন্ট শুধু মিলে যাওয়া সত্যি তথ্যে। ভুয়া লোকেশনে পয়েন্ট নেই। আপনার নাম অন্য যাত্রীরা কখনো দেখেন না।',
                'Points only for confirmed, true updates. No points for fake locations. Other riders never see your name.'),
            tone: 'ok'),
      ]);
}

Widget travelShared(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  return _page(c, bn,
      title: s(bn, 'কক্সবাজার ভ্রমণ', "Cox's Bazar trip"),
      actions: [IconButton(onPressed: () {}, icon: const Icon(Icons.person_add_alt_1_rounded))],
      children: [
        DsCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              for (final n in bn ? ['আমি', 'রিনা', 'সাকিব'] : ['Me', 'Rina', 'Sakib'])
                Padding(
                    padding: const EdgeInsets.only(right: Gap.xs),
                    child: DsAvatar(name: n, size: 34)),
              const SizedBox(width: Gap.sm),
              Expanded(child: _body(c, s(bn, '৩ জন একসাথে এডিট করছেন', '3 people editing together'))),
            ]),
            _gap(Gap.sm),
            _body(c, s(bn, '২৬–২৮ ডিসেম্বর · ৩ দিন · বাস + হোটেল', '26–28 Dec · 3 days · bus + hotel'), muted: true),
          ]),
        ),
        _gap(),
        Container(
          padding: const EdgeInsets.all(Gap.md),
          decoration: BoxDecoration(
              color: t.primarySoft, borderRadius: BorderRadius.circular(DsRadius.card)),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              DsAvatar(name: s(bn, 'সাকিব', 'Sakib'), size: 28),
              const SizedBox(width: Gap.sm),
              Expanded(
                  child: _body(c, s(bn, 'সাকিব বদলেছেন: হোটেল চেক-আউট ১১টা → দুপুর ১২টা',
                      'Sakib changed: hotel check-out 11:00 → 12:00'))),
            ]),
            _gap(Gap.sm),
            Row(children: [
              Expanded(child: DsButton.secondary(label: s(bn, 'ফিরিয়ে দিন', 'Undo'), onPressed: () {}, expand: true)),
              const SizedBox(width: Gap.sm),
              Expanded(child: DsButton(label: s(bn, 'ঠিক আছে', 'OK'), onPressed: () {}, expand: true)),
            ]),
          ]),
        ),
        DsSectionHeader(s(bn, 'দিন ১ · ২৬ ডিসেম্বর', 'Day 1 · 26 Dec')),
        _group(c, [
          _row(c, s(bn, 'সকাল ৭:৩০ — ঢাকা থেকে বাস', '7:30 — bus from Dhaka'),
              sub: s(bn, 'আমি যোগ করেছি', 'Added by me'), leading: _bubble(c, Icons.directions_bus_rounded)),
          _row(c, s(bn, 'বিকেল ৪:০০ — হোটেলে চেক-ইন', '16:00 — hotel check-in'),
              sub: s(bn, 'রিনা যোগ করেছেন', 'Added by Rina'), leading: _bubble(c, Icons.hotel_rounded, color: Brand.purple)),
          _row(c, s(bn, 'সন্ধ্যা ৬:০০ — লাবণী সৈকত', '18:00 — Laboni beach'),
              sub: s(bn, 'সাকিব যোগ করেছেন', 'Added by Sakib'), leading: _bubble(c, Icons.beach_access_rounded, color: Brand.success)),
        ]),
        DsSectionHeader(s(bn, 'খরচ ভাগ', 'Cost split')),
        DsCard(
          child: Row(children: [
            _stat(c, s(bn, '৳১৮,৬০০', '৳18,600'), s(bn, 'মোট খরচ', 'Total')),
            _stat(c, s(bn, '৳৬,২০০', '৳6,200'), s(bn, 'প্রতি জন', 'Each')),
            _stat(c, s(bn, '৳১,৪০০', '৳1,400'), s(bn, 'রিনা পাবেন', 'Rina gets'), color: t.successInk),
          ]),
        ),
        _gap(),
        _note(c, Icons.lock_outline_rounded,
            s(bn, 'শুধু যাঁদের আপনি যোগ করেছেন তাঁরাই দেখেন ও বদলাতে পারেন। প্রতিটি বদল কে করেছেন লেখা থাকে।',
                'Only the people you add can see and change this. Every change shows who made it.')),
      ]);
}

// ---------------------------------------------------------------- 02 wake

Widget wakeTest(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  final res = [1, 1, 0, 1, 1, 1, 3, 2, 2, 2]; // 1 heard, 0 missed, 3 now, 2 to go
  return _page(c, bn,
      title: s(bn, 'ওয়েক ওয়ার্ড পরীক্ষা', 'Test the wake word'),
      children: [
        _gap(Gap.sm),
        Center(
          child: Container(
            width: 148,
            height: 148,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              gradient: Brand.gradient,
              boxShadow: t.primaryGlow,
            ),
            child: const Icon(Icons.mic_rounded, size: 64, color: Colors.white),
          ),
        ),
        _gap(Gap.lg),
        Center(
          child: Text(s(bn, 'এখন বলুন: “হেই অ্যাসিস্টো”', 'Now say: “Hey Assisto”'),
              textAlign: TextAlign.center,
              style: tx.titleLarge?.copyWith(color: t.text, fontWeight: FontWeight.w700)),
        ),
        _gap(Gap.xs),
        Center(child: _body(c, s(bn, '১০ বারের ৭ নম্বর', 'Try 7 of 10'), muted: true)),
        _gap(Gap.lg),
        Wrap(alignment: WrapAlignment.center, spacing: 6, runSpacing: 6, children: [
          for (final r in res)
            Container(
              width: 24,
              height: 24,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: r == 1 ? t.successBg : r == 0 ? t.dangerBg : t.cardAlt,
                border: Border.all(
                    color: r == 3 ? t.primary : r == 2 ? t.border : Colors.transparent,
                    width: r == 3 ? 2.5 : 1),
              ),
              child: r >= 2
                  ? null
                  : Icon(r == 1 ? Icons.check_rounded : Icons.close_rounded,
                      size: 16, color: r == 1 ? t.successInk : t.dangerInk),
            ),
        ]),
        _gap(Gap.lg),
        DsCard(
          child: Row(children: [
            _stat(c, s(bn, '৫', '5'), s(bn, 'শুনেছে', 'Heard'), color: t.successInk),
            _stat(c, s(bn, '১', '1'), s(bn, 'মিস করেছে', 'Missed'), color: t.dangerInk),
            _stat(c, s(bn, '১ মিটার', '1 m'), s(bn, 'দূরত্ব', 'Distance')),
          ]),
        ),
        _gap(),
        _note(c, Icons.tips_and_updates_rounded,
            s(bn, 'এরপর ফোন টেবিলে রেখে ২ মিটার দূর থেকে, ফ্যান বা টিভি চালু রেখে বলুন। মিস বেশি হলে সেটিংসে "সংবেদনশীলতা" বাড়ান।',
                'Next, put the phone on a table and say it from 2 m away with the fan or TV on. Many misses? Raise "sensitivity" in settings.')),
        _gap(),
        _note(c, Icons.lock_rounded,
            s(bn, 'পরীক্ষার শব্দ ফোনের ভেতরেই থাকে, কোথাও পাঠানো হয় না।',
                'Test audio stays on this phone and is never sent anywhere.'),
            tone: 'ok'),
      ],
      bottom: DsButton.secondary(
          label: s(bn, 'পরীক্ষা থামান', 'Stop test'), expand: true, onPressed: () {}));
}

Widget wakeHistory(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  Widget item(String time, String what, {bool unsure = false}) => Padding(
        padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.sm + 2),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            _bubble(c, unsure ? Icons.help_outline_rounded : Icons.record_voice_over_rounded,
                color: unsure ? Brand.warning : t.primary, size: 36),
            const SizedBox(width: Gap.md),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(time, style: Theme.of(c).textTheme.bodyLarge?.copyWith(color: t.text, fontWeight: FontWeight.w600)),
                _body(c, what, muted: true),
              ]),
            ),
          ]),
          if (unsure) ...[
            _gap(Gap.sm),
            Row(children: [
              const SizedBox(width: 48),
              Expanded(child: DsButton.secondary(label: s(bn, 'আমি বলিনি', "I didn't say it"), onPressed: () {}, expand: true)),
              const SizedBox(width: Gap.sm),
              Expanded(child: DsButton.secondary(label: s(bn, 'হ্যাঁ, আমি', 'Yes, me'), onPressed: () {}, expand: true)),
            ]),
          ],
        ]),
      );
  return _page(c, bn,
      title: s(bn, 'কখন জেগেছিল', 'Wake history'),
      children: [
        DsCard(
          child: Row(children: [
            _stat(c, s(bn, '৪ বার', '4×'), s(bn, 'আজ জেগেছে', 'Woke today')),
            _stat(c, s(bn, '১ বার', '1×'), s(bn, 'সম্ভবত ভুল', 'Maybe wrong'), color: Brand.warnInk(c)),
            _stat(c, s(bn, '≈২%', '≈2%'), s(bn, 'ব্যাটারি (আনুমানিক)', 'Battery (est.)')),
          ]),
        ),
        DsSectionHeader(s(bn, 'আজ', 'Today')),
        _group(c, [
          item(s(bn, 'রাত ৯:১২', '9:12 PM'), s(bn, 'আপনি বললেন → "কাল সকাল ৮টায় ওষুধের রিমাইন্ডার"', 'You said → "medicine reminder 8 am tomorrow"')),
          item(s(bn, 'বিকেল ৪:০৫', '4:05 PM'), s(bn, 'জেগে কিছু শোনেনি — টিভির শব্দ হতে পারে', 'Woke but heard nothing — maybe the TV'), unsure: true),
          item(s(bn, 'দুপুর ১:৪০', '1:40 PM'), s(bn, 'আপনি বললেন → "আম্মুকে কল করো" (কল করেছেন)', 'You said → "call Ammu" (you called)')),
          item(s(bn, 'সকাল ৮:০২', '8:02 AM'), s(bn, 'আপনি বললেন → "আজকের আবহাওয়া"', 'You said → "today\'s weather"')),
        ]),
        _gap(),
        _note(c, Icons.lock_rounded,
            s(bn, 'এখানে শুধু সময় আর আপনার বলা কাজটা থাকে — কোনো রেকর্ডিং নয়। ৭ দিন পর নিজে মুছে যায়। "আমি বলিনি" চাপলে ফোন ওই ধরনের শব্দে কম জাগবে।',
                'Only the time and your request are kept — never a recording. Deleted after 7 days. "I didn\'t say it" teaches the phone to wake less for that sound.'),
            tone: 'ok'),
      ],
      bottom: DsButton.danger(
          label: s(bn, 'ইতিহাস মুছুন', 'Clear history'), icon: Icons.delete_outline_rounded, expand: true, onPressed: () {}));
}

// ---------------------------------------------------------------- 03 cctv

Widget hikScan(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  return _page(c, bn,
      title: s(bn, 'DVR / NVR যোগ করুন', 'Add a DVR / NVR'),
      children: [
        Row(children: [
          const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2.4, value: 0.7)),
          const SizedBox(width: Gap.md),
          Expanded(child: _body(c, s(bn, 'বাড়ির ওয়াই-ফাইয়ে খুঁজছি… (ওয়াই-ফাই: Rahman_Home)', 'Searching your Wi-Fi… (Wi-Fi: Rahman_Home)'))),
        ]),
        DsSectionHeader(s(bn, 'পাওয়া গেছে ৩টি', 'Found 3')),
        _group(c, [
          _row(c, 'Hikvision DVR',
              sub: s(bn, 'DS-7208HQHI-K1 · ১৯২.১৬৮.০.৬৪ · ৮টি চ্যানেল', 'DS-7208HQHI-K1 · 192.168.0.64 · 8 channels'),
              leading: _bubble(c, Icons.dns_rounded),
              trailing: const Icon(Icons.chevron_right_rounded)),
          _row(c, 'Dahua NVR',
              sub: s(bn, 'NVR4108HS · ১৯২.১৬৮.০.১০৮ · ৮টি চ্যানেল', 'NVR4108HS · 192.168.0.108 · 8 channels'),
              leading: _bubble(c, Icons.dns_rounded),
              trailing: const Icon(Icons.chevron_right_rounded)),
          _row(c, s(bn, 'অচেনা ক্যামেরা (ONVIF)', 'Unknown camera (ONVIF)'),
              sub: s(bn, '১৯২.১৬৮.০.২৩ · ব্র্যান্ড বোঝা যায়নি', '192.168.0.23 · brand not detected'),
              leading: _bubble(c, Icons.videocam_rounded, color: t.muted),
              trailing: const Icon(Icons.chevron_right_rounded)),
        ]),
        _gap(),
        _note(c, Icons.cloud_off_rounded,
            s(bn, 'Hik-Connect বা DMSS অ্যাকাউন্ট লাগবে না। এই ফোন সরাসরি আপনার DVR-এর সাথে কথা বলে।',
                'No Hik-Connect or DMSS account needed. This phone talks to your DVR directly.')),
        _gap(),
        _note(c, Icons.info_outline_rounded,
            s(bn, 'ফোনকে DVR-এর একই ওয়াই-ফাইয়ে থাকতে হবে। বাইরে থেকে দেখতে বাড়িতে একটি পুরনো ফোন চার্জারে রেখে "গেটওয়ে" বানাতে হয়।',
                'The phone must be on the same Wi-Fi as the DVR. To watch from outside, keep an old phone on a charger at home as the "gateway".'),
            tone: 'warn'),
      ],
      bottom: DsButton.secondary(
          label: s(bn, 'খুঁজে পাচ্ছি না? IP নিজে লিখুন', "Can't find it? Type the IP"),
          icon: Icons.edit_rounded, expand: true, onPressed: () {}));
}

Widget _camThumb(BuildContext c, String label, {bool on = true, bool picked = true}) {
  final t = DsTokens.of(c);
  return Container(
    decoration: BoxDecoration(
      borderRadius: BorderRadius.circular(DsRadius.card),
      border: Border.all(color: picked ? t.primary : t.border, width: picked ? 2 : 1),
    ),
    child: ClipRRect(
      borderRadius: BorderRadius.circular(DsRadius.card - 1),
      child: Stack(children: [
        Positioned.fill(
          child: DecoratedBox(
            decoration: BoxDecoration(
              gradient: on
                  ? const LinearGradient(
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                      colors: [Color(0xFF34404F), Color(0xFF1B232E)])
                  : const LinearGradient(colors: [Color(0xFF2A2A2E), Color(0xFF2A2A2E)]),
            ),
            child: Icon(on ? Icons.videocam_rounded : Icons.videocam_off_rounded,
                color: Colors.white54, size: 28),
          ),
        ),
        Positioned(
          left: 0,
          right: 0,
          bottom: 0,
          child: Container(
            color: CallInk.scrimBottom,
            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 3),
            child: Text(label,
                style: Theme.of(c).textTheme.labelMedium?.copyWith(color: Colors.white)),
          ),
        ),
        Positioned(
          right: 4,
          top: 4,
          child: Icon(picked ? Icons.check_circle_rounded : Icons.radio_button_unchecked_rounded,
              color: picked ? Brand.cyan : Colors.white70, size: 22),
        ),
      ]),
    ),
  );
}

Widget hikChannels(BuildContext c, bool bn) {
  return _page(c, bn,
      title: 'Hikvision DVR',
      children: [
        _field(c, s(bn, 'ইউজারনেম', 'Username'), 'admin', icon: Icons.person_outline_rounded),
        _field(c, s(bn, 'DVR-এর পাসওয়ার্ড', 'DVR password'), 'password1', obscure: true, icon: Icons.key_rounded),
        _note(c, Icons.lock_rounded,
            s(bn, 'পাসওয়ার্ড শুধু এই ফোনে তালাবদ্ধ থাকে। Assisto-র সার্ভারে যায় না।',
                'The password stays locked on this phone. It never goes to Assisto servers.'),
            tone: 'ok'),
        DsSectionHeader(s(bn, 'কোন ক্যামেরাগুলো দেখবেন? (৪টি বাছা)', 'Which cameras? (4 picked)')),
        GridView.count(
          crossAxisCount: 2,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          mainAxisSpacing: Gap.sm,
          crossAxisSpacing: Gap.sm,
          childAspectRatio: 16 / 10,
          children: [
            _camThumb(c, s(bn, 'চ্যানেল ১ · গেট', 'Ch 1 · Gate')),
            _camThumb(c, s(bn, 'চ্যানেল ২ · দোকান', 'Ch 2 · Shop')),
            _camThumb(c, s(bn, 'চ্যানেল ৩ · ক্যাশ', 'Ch 3 · Cash')),
            _camThumb(c, s(bn, 'চ্যানেল ৪ · সিঁড়ি', 'Ch 4 · Stairs')),
            _camThumb(c, s(bn, 'চ্যানেল ৫ · ছাদ', 'Ch 5 · Roof'), picked: false),
            _camThumb(c, s(bn, 'চ্যানেল ৬ · সিগন্যাল নেই', 'Ch 6 · No signal'), on: false, picked: false),
          ],
        ),
        _gap(),
        _body(c, s(bn, 'আপনার প্ল্যানে ৪টি ক্যামেরা আছে। বাড়তি প্রতিটিতে প্রতি ৩০ দিনে ৩০ ক্রেডিট।',
            'Your plan includes 4 cameras. Each extra one costs 30 credits per 30 days.'), muted: true, small: true),
      ],
      bottom: DsButton(
          label: s(bn, '৪টি ক্যামেরা যোগ করুন', 'Add 4 cameras'), icon: Icons.add_rounded, expand: true, onPressed: () {}));
}

Widget hikResult(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  Widget ok(String a, String b) => _row(c, a,
      sub: b, leading: Icon(Icons.check_circle_rounded, color: t.successInk));
  return _page(c, bn,
      title: s(bn, 'পরীক্ষার ফল', 'Check result'),
      children: [
        DsHeroCard(
          child: Row(children: [
            _bubble(c, Icons.verified_rounded, color: Brand.success, size: 48),
            const SizedBox(width: Gap.md),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                _title(c, s(bn, '৪টি ক্যামেরা চালু', '4 cameras are live')),
                _body(c, s(bn, 'Hikvision DVR · ১৯২.১৬৮.০.৬৪', 'Hikvision DVR · 192.168.0.64'), muted: true),
              ]),
            ),
          ]),
        ),
        _gap(),
        _group(c, [
          ok(s(bn, 'ভিডিও খোলে', 'Video opens'), s(bn, 'মূল স্ট্রিম ১০৮০p, H.264', 'Main stream 1080p, H.264')),
          ok(s(bn, 'গ্রিডের হালকা স্ট্রিম', 'Light stream for the grid'), s(bn, '৩৬০p — কম ডেটায় ৪টি একসাথে', '360p — 4 at once on little data')),
          ok(s(bn, 'DVR-এর নড়াচড়া-সতর্কতা', 'DVR motion alerts'), s(bn, 'চালু — Assisto-র AI মানুষ/গাড়ি বাছাই করবে', 'On — Assisto AI checks person/vehicle')),
          ok(s(bn, 'রেকর্ডিং দেখা', 'Playback'), s(bn, 'DVR-এর হার্ডডিস্ক থেকে, ১৪ দিন', "From the DVR's hard disk, 14 days")),
          _row(c, s(bn, 'বাইরে থেকে দেখা', 'Watching from outside'),
              sub: s(bn, 'বাড়িতে একটি গেটওয়ে ফোন লাগবে — এখনো সেট হয়নি', 'Needs a gateway phone at home — not set up yet'),
              leading: Icon(Icons.error_outline_rounded, color: Brand.warnInk(c)),
              trailing: const Icon(Icons.chevron_right_rounded)),
        ]),
      ],
      bottom: DsButton(label: s(bn, 'ক্যামেরা দেখুন', 'Open cameras'), expand: true, onPressed: () {}));
}

// ---------------------------------------------------------------- 04 remote

Widget remoteAsk(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  Widget can(bool yes, String text) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 4),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(yes ? Icons.check_circle_rounded : Icons.cancel_rounded,
              size: 22, color: yes ? t.successInk : t.dangerInk),
          const SizedBox(width: Gap.sm),
          Expanded(child: _body(c, text)),
        ]),
      );
  return _page(c, bn,
      title: s(bn, 'ফোনে সাহায্য নিন', 'Get help on your phone'),
      children: [
        DsHeroCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              DsAvatar(name: s(bn, 'সাকিব', 'Sakib'), size: 48),
              const SizedBox(width: Gap.md),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  _title(c, s(bn, 'সাকিব (ছেলে) সাহায্য করতে চান', 'Sakib (son) wants to help')),
                  _body(c, s(bn, 'আমার সার্কেল থেকে', 'From your Circle'), muted: true),
                ]),
              ),
            ]),
            _gap(),
            Text(s(bn, 'সাকিবকে আপনার ফোনের স্ক্রিন দেখাবেন?', 'Show Sakib your phone screen?'),
                style: Theme.of(c).textTheme.titleLarge?.copyWith(color: t.text, fontWeight: FontWeight.w700)),
            _gap(Gap.sm),
            can(true, s(bn, 'আপনার স্ক্রিন দেখতে পারবেন', 'Can see your screen')),
            can(true, s(bn, 'স্ক্রিনে তীর এঁকে দেখাতে পারবেন কোথায় চাপবেন', 'Can draw arrows to show where to tap')),
            can(true, s(bn, 'কথা বলতে পারবেন', 'Can talk to you')),
            can(false, s(bn, 'আপনার হয়ে কিছু চাপতে পারবেন না', 'Cannot tap anything for you')),
          ]),
        ),
        _gap(),
        _note(c, Icons.shield_rounded,
            s(bn, 'bKash, Nagad, ব্যাংক বা পাসওয়ার্ডের পাতা খুললে স্ক্রিন নিজে ঢেকে যায়। উপরের লাল পট্টি চাপলেই সাথে সাথে বন্ধ।',
                'bKash, Nagad, bank or password screens are covered automatically. Tap the red bar on top to stop at once.'),
            tone: 'ok'),
        _gap(),
        _body(c, s(bn, 'অথবা ফোনে এই কোডটি সাকিবকে বলুন:', 'Or read this code to Sakib on the phone:'), muted: true),
        _gap(Gap.xs),
        Text(s(bn, '৪৮২ ৯১৭', '482 917'),
            style: Theme.of(c).textTheme.headlineMedium?.copyWith(
                color: t.text, fontWeight: FontWeight.w700, letterSpacing: 2)),
      ],
      bottom: Row(children: [
        Expanded(child: DsButton.secondary(label: s(bn, 'না', 'No'), onPressed: () {}, expand: true)),
        const SizedBox(width: Gap.sm),
        Expanded(flex: 2, child: DsButton(label: s(bn, 'হ্যাঁ, দেখাই', 'Yes, show'), icon: Icons.screen_share_rounded, onPressed: () {}, expand: true)),
      ]));
}

Widget remoteHelper(BuildContext c, bool bn) {
  final tx = Theme.of(c).textTheme;
  Widget fakeRow(IconData i, String a) => Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
        child: Row(children: [
          Icon(i, size: 18, color: const Color(0xFF3B4A5E)),
          const SizedBox(width: 10),
          Expanded(child: Text(a, style: tx.bodySmall?.copyWith(color: const Color(0xFF1B1B1F)))),
        ]),
      );
  Widget ctl(IconData i, String label, {bool red = false}) => Column(children: [
        Container(
          width: 52,
          height: 52,
          decoration: BoxDecoration(
              shape: BoxShape.circle, color: red ? Brand.dangerFill : CallInk.glassHigh),
          child: Icon(i, color: Colors.white),
        ),
        const SizedBox(height: 4),
        Text(label, style: tx.labelMedium?.copyWith(color: CallInk.textSoft)),
      ]);
  return Scaffold(
    backgroundColor: Brand.ink,
    body: SafeArea(
      child: Column(children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.sm),
          child: Row(children: [
            const Icon(Icons.fiber_manual_record, color: CallInk.poor, size: 14),
            const SizedBox(width: 6),
            Expanded(
              child: Text(s(bn, 'মায়ের স্ক্রিন দেখছেন · ০৪:১২', "Viewing Mum's screen · 04:12"),
                  style: tx.titleSmall?.copyWith(color: CallInk.text, fontWeight: FontWeight.w600)),
            ),
            const Icon(Icons.signal_cellular_alt_rounded, color: CallInk.good, size: 18),
          ]),
        ),
        Expanded(
          child: Center(
            child: AspectRatio(
              aspectRatio: 9 / 17,
              child: Container(
                margin: const EdgeInsets.symmetric(horizontal: Gap.xl),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(18),
                  border: Border.all(color: const Color(0xFF5A6270), width: 3),
                ),
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(15),
                  child: Stack(children: [
                    Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Container(
                        color: const Color(0xFFC62839),
                        width: double.infinity,
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                        child: Text(s(bn, 'সাকিব দেখছেন · বন্ধ করতে চাপুন', 'Sakib is viewing · tap to stop'),
                            style: tx.labelSmall?.copyWith(color: Colors.white, fontWeight: FontWeight.w600)),
                      ),
                      Container(
                        color: const Color(0xFFE8EEF9),
                        padding: const EdgeInsets.fromLTRB(12, 14, 12, 10),
                        width: double.infinity,
                        child: Text(s(bn, 'সেটিংস', 'Settings'),
                            style: tx.titleSmall?.copyWith(color: const Color(0xFF1B1B1F), fontWeight: FontWeight.w700)),
                      ),
                      fakeRow(Icons.wifi_rounded, s(bn, 'ওয়াই-ফাই', 'Wi-Fi')),
                      fakeRow(Icons.bluetooth_rounded, 'Bluetooth'),
                      fakeRow(Icons.volume_up_rounded, s(bn, 'শব্দ ও রিংটোন', 'Sound & ringtone')),
                      fakeRow(Icons.text_fields_rounded, s(bn, 'লেখার আকার', 'Font size')),
                      fakeRow(Icons.battery_std_rounded, s(bn, 'ব্যাটারি', 'Battery')),
                      fakeRow(Icons.apps_rounded, s(bn, 'অ্যাপ', 'Apps')),
                      fakeRow(Icons.brightness_6_rounded, s(bn, 'স্ক্রিনের আলো', 'Display')),
                      fakeRow(Icons.location_on_rounded, s(bn, 'লোকেশন', 'Location')),
                      fakeRow(Icons.lock_rounded, s(bn, 'নিরাপত্তা', 'Security')),
                      fakeRow(Icons.notifications_rounded, s(bn, 'নোটিফিকেশন', 'Notifications')),
                      fakeRow(Icons.info_outline_rounded, s(bn, 'ফোন সম্পর্কে', 'About phone')),
                    ]),
                    // the helper's drawn arrow + ring (pointing at "Sound")
                    Positioned(
                      left: 6,
                      top: 142,
                      child: Container(
                        width: 150,
                        height: 34,
                        decoration: BoxDecoration(
                          borderRadius: BorderRadius.circular(17),
                          border: Border.all(color: const Color(0xFFE0485A), width: 3),
                        ),
                      ),
                    ),
                    Positioned(
                      right: 10,
                      top: 174,
                      child: Transform.rotate(
                        angle: -2.4,
                        child: const Icon(Icons.arrow_right_alt_rounded, size: 64, color: Color(0xFFE0485A)),
                      ),
                    ),
                  ]),
                ),
              ),
            ),
          ),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: Gap.lg),
          child: Container(
            padding: const EdgeInsets.all(Gap.sm + 2),
            decoration: BoxDecoration(color: CallInk.glass, borderRadius: BorderRadius.circular(DsRadius.card)),
            child: Row(children: [
              const Icon(Icons.info_outline_rounded, color: CallInk.textSoft, size: 18),
              const SizedBox(width: Gap.sm),
              Expanded(
                child: Text(
                    s(bn, 'শুধু দেখা ও আঁকা যায়। মা যেকোনো সময় বন্ধ করতে পারেন।',
                        'View and draw only. Mum can stop it any time.'),
                    style: tx.bodySmall?.copyWith(color: CallInk.textSoft)),
              ),
            ]),
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.lg),
          child: Row(mainAxisAlignment: MainAxisAlignment.spaceEvenly, children: [
            ctl(Icons.draw_rounded, s(bn, 'আঁকুন', 'Draw')),
            ctl(Icons.mic_rounded, s(bn, 'কথা', 'Talk')),
            ctl(Icons.cleaning_services_rounded, s(bn, 'মুছুন', 'Clear')),
            ctl(Icons.call_end_rounded, s(bn, 'শেষ', 'End'), red: true),
          ]),
        ),
      ]),
    ),
  );
}

// ---------------------------------------------------------------- 05 meeting

Widget meetLobby(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  return _page(c, bn,
      title: s(bn, 'অফিস মিটিং', 'Team meetings'),
      children: [
        Row(children: [
          Expanded(child: DsButton(label: s(bn, 'নতুন মিটিং', 'New meeting'), icon: Icons.video_call_rounded, onPressed: () {}, expand: true)),
          const SizedBox(width: Gap.sm),
          Expanded(child: DsButton.secondary(label: s(bn, 'কোডে যোগ দিন', 'Join with code'), icon: Icons.keyboard_rounded, onPressed: () {}, expand: true)),
        ]),
        DsSectionHeader(s(bn, 'আজ', 'Today')),
        DsCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              _pill(c, s(bn, '১০ মিনিট পরে', 'In 10 min'), tone: 'warn', icon: Icons.schedule_rounded),
              const Spacer(),
              _pill(c, s(bn, '৮ জন', '8 people'), tone: 'muted', icon: Icons.group_rounded),
            ]),
            _gap(Gap.sm),
            _title(c, s(bn, 'সাপ্তাহিক সেলস মিটিং', 'Weekly sales meeting')),
            _body(c, s(bn, 'বিকেল ৪:০০ – ৪:৪৫ · হোস্ট: আপনি', '4:00 – 4:45 PM · Host: you'), muted: true),
            _gap(Gap.sm),
            Row(children: [
              Icon(Icons.link_rounded, size: 18, color: t.muted),
              const SizedBox(width: 6),
              Expanded(child: _body(c, 'lifeassisto.com/m/KDR-4821', muted: true)),
            ]),
            _gap(),
            Row(children: [
              Expanded(child: DsButton.secondary(label: s(bn, 'লিংক শেয়ার', 'Share link'), icon: Icons.share_rounded, onPressed: () {}, expand: true)),
              const SizedBox(width: Gap.sm),
              Expanded(child: DsButton(label: s(bn, 'ঢুকুন', 'Join'), onPressed: () {}, expand: true)),
            ]),
          ]),
        ),
        _gap(),
        _group(c, [
          _row(c, s(bn, 'বৃহস্পতিবার · ক্লায়েন্ট রিভিউ', 'Thu · Client review'),
              sub: s(bn, 'সকাল ১১:০০ · ৪ জন', '11:00 AM · 4 people'), leading: _bubble(c, Icons.event_rounded)),
        ]),
        DsSectionHeader(s(bn, 'মিটিংয়ের নিয়ম', 'Meeting settings')),
        _group(c, [
          _toggleRow(c, s(bn, 'অপেক্ষার ঘর', 'Waiting room'), s(bn, 'হোস্ট অনুমতি দিলে তবেই ঢোকা যায়', 'People join only when the host lets them in'), true),
          _toggleRow(c, s(bn, 'AI নোট (বাংলা সারাংশ)', 'AI notes (Bangla summary)'), s(bn, 'চালু হলে সবাই স্ক্রিনে দেখবেন', 'Everyone sees a notice when it is on'), true),
        ]),
        _gap(),
        _body(c, s(bn, 'Business প্ল্যান: ২৫ জন পর্যন্ত, একটানা ৯০ মিনিট।', 'Business plan: up to 25 people, 90 minutes per meeting.'), muted: true, small: true),
      ]);
}

Widget meetCall(BuildContext c, bool bn) {
  final tx = Theme.of(c).textTheme;
  final names = bn
      ? ['রাহেলা', 'তানভীর', 'আপনি', 'মিতু', 'জামিল', 'সুমি']
      : ['Rahela', 'Tanvir', 'You', 'Mitu', 'Jamil', 'Sumi'];
  final colors = [
    const Color(0xFF2B3A67), const Color(0xFF1F4E5F), const Color(0xFF3A2D5C),
    const Color(0xFF4A3B2A), const Color(0xFF2F4A35), const Color(0xFF51303A)
  ];
  Widget tile(int i) => Container(
        decoration: BoxDecoration(
          color: colors[i],
          borderRadius: BorderRadius.circular(DsRadius.card),
          border: i == 0 ? Border.all(color: CallInk.good, width: 2.5) : null,
        ),
        child: Stack(children: [
          Center(
            child: CircleAvatar(
              radius: 26,
              backgroundColor: CallInk.glassHigh,
              child: Text(names[i].characters.first,
                  style: tx.headlineSmall?.copyWith(color: Colors.white, fontWeight: FontWeight.w700)),
            ),
          ),
          Positioned(
            left: 8,
            bottom: 8,
            right: 8,
            child: Row(children: [
              Icon(i == 1 ? Icons.mic_off_rounded : Icons.mic_rounded,
                  size: 16, color: i == 1 ? CallInk.poor : Colors.white),
              const SizedBox(width: 4),
              Expanded(child: Text(names[i], style: tx.labelLarge?.copyWith(color: Colors.white))),
            ]),
          ),
        ]),
      );
  Widget ctl(IconData i, String label, {bool red = false, bool on = false}) => Column(children: [
        Container(
          width: 48,
          height: 48,
          decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: red ? Brand.dangerFill : on ? Colors.white : CallInk.glassHigh),
          child: Icon(i, color: on ? Brand.ink : Colors.white, size: 22),
        ),
        const SizedBox(height: 4),
        Text(label, style: tx.labelSmall?.copyWith(color: CallInk.textSoft)),
      ]);
  return Scaffold(
    backgroundColor: Brand.ink,
    body: SafeArea(
      child: Column(children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.sm),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(s(bn, 'সাপ্তাহিক সেলস মিটিং', 'Weekly sales meeting'),
                style: tx.titleMedium?.copyWith(color: CallInk.text, fontWeight: FontWeight.w700)),
            const SizedBox(height: 4),
            Row(children: [
              Text(s(bn, '১২:৪০ · ৮ জন', '12:40 · 8 people'), style: tx.bodySmall?.copyWith(color: CallInk.textSoft)),
              const SizedBox(width: Gap.sm),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                decoration: BoxDecoration(color: CallInk.chip, borderRadius: BorderRadius.circular(99)),
                child: Row(mainAxisSize: MainAxisSize.min, children: [
                  const Icon(Icons.fiber_manual_record, size: 10, color: CallInk.poor),
                  const SizedBox(width: 4),
                  Text(s(bn, 'AI নোট চলছে', 'AI notes on'), style: tx.labelSmall?.copyWith(color: CallInk.text)),
                ]),
              ),
            ]),
          ]),
        ),
        Expanded(
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: Gap.sm),
            child: LayoutBuilder(
              builder: (_, box) => GridView.count(
                crossAxisCount: 2,
                mainAxisSpacing: Gap.sm,
                crossAxisSpacing: Gap.sm,
                childAspectRatio:
                    ((box.maxWidth - Gap.sm) / 2) / ((box.maxHeight - 2 * Gap.sm) / 3),
                physics: const NeverScrollableScrollPhysics(),
                children: [for (var i = 0; i < 6; i++) tile(i)],
              ),
            ),
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.xs),
          child: Text(s(bn, '+২ জন আরও', '+2 more'), style: tx.bodySmall?.copyWith(color: CallInk.textSoft)),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.sm, Gap.sm, Gap.sm, Gap.lg),
          child: Row(mainAxisAlignment: MainAxisAlignment.spaceEvenly, children: [
            ctl(Icons.mic_rounded, s(bn, 'মাইক', 'Mic'), on: true),
            ctl(Icons.videocam_rounded, s(bn, 'ক্যামেরা', 'Camera'), on: true),
            ctl(Icons.present_to_all_rounded, s(bn, 'স্ক্রিন', 'Screen')),
            ctl(Icons.back_hand_rounded, s(bn, 'হাত', 'Hand')),
            ctl(Icons.call_end_rounded, s(bn, 'বের হন', 'Leave'), red: true),
          ]),
        ),
      ]),
    ),
  );
}

Widget meetMinutes(BuildContext c, bool bn) {
  Widget task(String who, String what, String when) => _row(c, what,
      sub: '$who · $when',
      leading: DsAvatar(name: who, size: 36),
      trailing: IconButton(onPressed: () {}, icon: const Icon(Icons.alarm_add_rounded)));
  return _page(c, bn,
      title: s(bn, 'মিটিংয়ের সারাংশ', 'Meeting summary'),
      children: [
        _body(c, s(bn, 'সাপ্তাহিক সেলস মিটিং · ২১ ডিসেম্বর · ৪২ মিনিট · ৮ জন', 'Weekly sales meeting · 21 Dec · 42 min · 8 people'), muted: true),
        _gap(),
        DsCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            _title(c, s(bn, 'সংক্ষেপে', 'In short')),
            _gap(Gap.xs),
            _body(c, s(bn, 'ডিসেম্বরে বিক্রি লক্ষ্যের ৮৬%। চট্টগ্রামের ডেলিভারি দেরিই মূল সমস্যা। শীতের অফার ২৪ ডিসেম্বর থেকে।',
                'December sales are at 86% of target. Late Chattogram deliveries are the main problem. Winter offer starts 24 Dec.')),
          ]),
        ),
        DsSectionHeader(s(bn, 'সিদ্ধান্ত', 'Decisions')),
        DsCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            _body(c, s(bn, '১. চট্টগ্রামে দ্বিতীয় কুরিয়ার চালু হবে।', '1. Add a second courier for Chattogram.')),
            _gap(Gap.xs),
            _body(c, s(bn, '২. শীতের অফার: ১০% ছাড়, শুধু নতুন গ্রাহক।', '2. Winter offer: 10% off, new customers only.')),
          ]),
        ),
        DsSectionHeader(s(bn, 'কাজ — কে, কবে', 'Tasks — who, by when')),
        _group(c, [
          task(s(bn, 'তানভীর', 'Tanvir'), s(bn, 'কুরিয়ারের দাম তুলনা', 'Compare courier prices'), s(bn, 'মঙ্গলবার', 'Tue')),
          task(s(bn, 'মিতু', 'Mitu'), s(bn, 'অফারের পোস্টার', 'Offer poster'), s(bn, '২৩ ডিসেম্বর', '23 Dec')),
        ]),
        _gap(),
        _note(c, Icons.auto_awesome_rounded,
            s(bn, 'এটি AI-র লেখা। পাঠানোর আগে দেখে নিন — ভুল থাকলে এখানেই বদলান।',
                'Written by AI. Check before sending — fix any mistake right here.'),
            tone: 'warn'),
      ],
      bottom: DsButton(label: s(bn, 'সবাইকে পাঠান', 'Send to everyone'), icon: Icons.send_rounded, expand: true, onPressed: () {}));
}

// ---------------------------------------------------------------- 06 legacy

Widget legacyNomineeView(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  Widget open(IconData i, String a, String b) => _row(c, a,
      sub: b, leading: _bubble(c, i), trailing: const Icon(Icons.chevron_right_rounded));
  Widget closed(IconData i, String a) => _row(c, a,
      sub: s(bn, 'শেয়ার করা হয়নি', 'Not shared'),
      leading: _bubble(c, i, color: t.muted),
      trailing: Icon(Icons.lock_rounded, color: t.muted));
  return _page(c, bn,
      title: s(bn, 'বাবার রেখে যাওয়া তথ্য', "Father's shared info"),
      children: [
        DsHeroCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              DsAvatar(name: s(bn, 'আবদুল করিম', 'Abdul Karim'), size: 48),
              const SizedBox(width: Gap.md),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  _title(c, s(bn, 'আবদুল করিম', 'Abdul Karim')),
                  _body(c, s(bn, 'আপনাকে নমিনি করেছিলেন', 'Named you as nominee'), muted: true),
                ]),
              ),
            ]),
            _gap(),
            _body(c, s(bn, '১৮ ডিসেম্বর খোলা হয়েছে — ৭ দিনের অপেক্ষা ও ২ জনের নিশ্চিত করার পর।',
                'Opened on 18 Dec — after the 7-day wait and confirmation by 2 people.')),
          ]),
        ),
        DsSectionHeader(s(bn, 'যা আপনার জন্য খোলা', 'Opened for you')),
        _group(c, [
          open(Icons.emergency_rounded, s(bn, 'জরুরি তথ্য কার্ড', 'Emergency info card'), s(bn, 'রক্তের গ্রুপ, ওষুধ, ডাক্তার', 'Blood group, medicines, doctor')),
          open(Icons.account_balance_rounded, s(bn, 'ব্যাংক ও বিমার তালিকা', 'Bank & insurance list'), s(bn, '৩টি হিসাব — শুধু নাম ও শাখা', '3 accounts — names and branches only')),
          open(Icons.mail_rounded, s(bn, 'শেষ বার্তা', 'Last message'), s(bn, 'আপনার জন্য লেখা একটি চিঠি', 'A letter written for you')),
        ]),
        DsSectionHeader(s(bn, 'যা খোলা হয়নি', 'Not opened')),
        _group(c, [
          closed(Icons.key_rounded, s(bn, 'পাসওয়ার্ড', 'Passwords')),
          closed(Icons.chat_rounded, s(bn, 'চ্যাট ও ছবি', 'Chats & photos')),
        ]),
        _gap(),
        _note(c, Icons.visibility_rounded,
            s(bn, 'শুধু দেখা যায়, বদলানো যায় না। আপনি কখন কী খুলেছেন তা হিসাবে লেখা থাকে।',
                'View only — nothing can be changed. Every opening is recorded.')),
      ],
      bottom: DsButton.secondary(label: s(bn, 'সব PDF হিসেবে সেভ করুন', 'Save all as PDF'), icon: Icons.picture_as_pdf_rounded, expand: true, onPressed: () {}));
}

Widget legacyInactivity(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  Widget step(String day, String text, {bool last = false}) => IntrinsicHeight(
        child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          SizedBox(
            width: 24,
            child: Column(children: [
              Container(
                width: 14,
                height: 14,
                margin: const EdgeInsets.only(top: 4),
                decoration: BoxDecoration(shape: BoxShape.circle, color: last ? Brand.warning : t.primary),
              ),
              if (!last) Expanded(child: Container(width: 2, color: t.border)),
            ]),
          ),
          const SizedBox(width: Gap.sm),
          Expanded(
            child: Padding(
              padding: const EdgeInsets.only(bottom: Gap.md),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(day, style: Theme.of(c).textTheme.labelLarge?.copyWith(color: t.primaryInk, fontWeight: FontWeight.w700)),
                _body(c, text),
              ]),
            ),
          ),
        ]),
      );
  return _page(c, bn,
      title: s(bn, 'সাড়া না দিলে', 'If I stop responding'),
      children: [
        _body(c, s(bn, 'কতদিন Assisto-তে কোনো সাড়া না দিলে নমিনি অনুরোধ করতে পারবেন?',
            'After how long without any activity in Assisto can your nominee ask for access?')),
        _gap(Gap.sm),
        Wrap(spacing: Gap.sm, children: [
          DsChip(label: s(bn, '৩০ দিন', '30 days'), selected: false, onSelected: (_) {}),
          DsChip(label: s(bn, '৬০ দিন', '60 days'), selected: true, onSelected: (_) {}),
          DsChip(label: s(bn, '৯০ দিন', '90 days'), selected: false, onSelected: (_) {}),
        ]),
        DsSectionHeader(s(bn, 'তার আগে আমরা যা করব', 'What happens first')),
        DsCard(
          child: Column(children: [
            step(s(bn, 'দিন ৬০', 'Day 60'), s(bn, 'আপনার ফোনে নোটিফিকেশন: "আপনি ভালো আছেন?"', 'A notification on your phone: "Are you OK?"')),
            step(s(bn, 'দিন ৬৩', 'Day 63'), s(bn, 'SMS ও একটি কল', 'An SMS and a call')),
            step(s(bn, 'দিন ৬৭', 'Day 67'), s(bn, 'আপনার ২ জন বিশ্বস্ত মানুষকে জিজ্ঞেস', 'We ask your 2 trusted people')),
            step(s(bn, 'দিন ৭০', 'Day 70'), s(bn, 'নমিনি অনুরোধ করতে পারবেন → তারপরও ৭ দিনের অপেক্ষা, এর মধ্যে আপনি একবার খুললেই বাতিল',
                'Nominee may ask → then a 7-day wait; opening the app once cancels it'), last: true),
          ]),
        ),
        _gap(),
        _group(c, [
          _toggleRow(c, s(bn, '২ জনের সম্মতি লাগবে', 'Needs 2 people to agree'), s(bn, 'রিনা ও মামা — দুজনেই "হ্যাঁ" বললে', 'Rina and Uncle — both must say yes'), true),
        ]),
        _gap(),
        _note(c, Icons.shield_rounded,
            s(bn, 'কখনো নিজে নিজে বা চুপিচুপি খোলে না। প্রতিটি ধাপে আপনাকে জানানো হয়।',
                'Never opens on its own or silently. You are told at every step.'),
            tone: 'ok'),
      ],
      bottom: DsButton(label: s(bn, 'সংরক্ষণ করুন', 'Save'), expand: true, onPressed: () {}));
}

// ---------------------------------------------------------------- 07 career

Widget jobAlerts(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  return _page(c, bn,
      title: s(bn, 'চাকরির সতর্কতা', 'Job alerts'),
      children: [
        // the notification preview
        Container(
          padding: const EdgeInsets.all(Gap.md),
          decoration: BoxDecoration(
            color: t.cardHigh,
            borderRadius: BorderRadius.circular(DsRadius.card + 4),
            border: Border.all(color: t.border),
          ),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Container(
              width: 32,
              height: 32,
              decoration: BoxDecoration(gradient: Brand.gradient, borderRadius: BorderRadius.circular(8)),
              child: const Icon(Icons.work_rounded, color: Colors.white, size: 18),
            ),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(s(bn, 'Assisto · সকাল ৯:০০', 'Assisto · 9:00 AM'), style: tx.labelMedium?.copyWith(color: t.muted)),
                Text(s(bn, '৩টি নতুন অ্যাকাউন্ট্যান্ট চাকরি, ঢাকা', '3 new accountant jobs in Dhaka'),
                    style: tx.bodyMedium?.copyWith(color: t.text, fontWeight: FontWeight.w600)),
                Text(s(bn, 'একটির শেষ তারিখ ২৪ ডিসেম্বর', 'One closes on 24 Dec'), style: tx.bodySmall?.copyWith(color: t.muted)),
              ]),
            ),
          ]),
        ),
        _gap(Gap.xs),
        _body(c, s(bn, 'নোটিফিকেশন দেখতে এমন হবে', 'This is how the notification looks'), muted: true, small: true),
        DsSectionHeader(s(bn, 'আমার খোঁজ', 'My searches'), action: s(bn, '+ নতুন', '+ New'), onAction: () {}),
        _group(c, [
          _row(c, s(bn, 'অ্যাকাউন্ট্যান্ট · ঢাকা', 'Accountant · Dhaka'),
              sub: s(bn, 'প্রতিদিন সকাল ৯টায় · আজ নতুন ৩টি', 'Daily at 9 AM · 3 new today'),
              leading: _bubble(c, Icons.search_rounded),
              trailing: Switch(value: true, onChanged: (_) {})),
          _row(c, s(bn, 'ব্যাংক অফিসার · যেকোনো জায়গা', 'Bank officer · anywhere'),
              sub: s(bn, 'সপ্তাহে একবার, শুক্রবার', 'Weekly, Friday'),
              leading: _bubble(c, Icons.search_rounded),
              trailing: Switch(value: true, onChanged: (_) {})),
          _row(c, s(bn, 'ডেটা এন্ট্রি · চট্টগ্রাম', 'Data entry · Chattogram'),
              sub: s(bn, 'বন্ধ', 'Off'),
              leading: _bubble(c, Icons.search_rounded, color: t.muted),
              trailing: Switch(value: false, onChanged: (_) {})),
        ]),
        _gap(),
        _group(c, [
          _toggleRow(c, s(bn, 'শেষ তারিখের আগে মনে করান', 'Remind before deadline'), s(bn, '৩ দিন আগে ও শেষ দিনে', '3 days before and on the day'), true),
          _toggleRow(c, s(bn, 'চুপ থাকার সময়', 'Quiet hours'), s(bn, 'রাত ১০টা – সকাল ৮টা কোনো নোটিফিকেশন নয়', 'No notifications 10 PM – 8 AM'), true),
        ]),
        _gap(),
        _note(c, Icons.verified_rounded,
            s(bn, 'শুধু অনুমোদিত উৎস থেকে: কোম্পানির নিজের জব-বোর্ড ও RSS। প্রতিটি চাকরিতে উৎসের নাম থাকে।',
                'Approved sources only: company job boards and RSS feeds. Every job shows its source.')),
      ]);
}

Widget jobApplyCv(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  return _page(c, bn,
      title: s(bn, 'ইমেইলে আবেদন', 'Apply by email'),
      children: [
        _body(c, s(bn, 'জুনিয়র অ্যাকাউন্ট্যান্ট · Acme Foods Ltd · শেষ তারিখ ২৪ ডিসেম্বর', 'Junior Accountant · Acme Foods Ltd · closes 24 Dec'), muted: true),
        _gap(),
        _field(c, s(bn, 'প্রাপক', 'To'), 'hr@acmefoods.com.bd', icon: Icons.alternate_email_rounded),
        _field(c, s(bn, 'বিষয়', 'Subject'), s(bn, 'জুনিয়র অ্যাকাউন্ট্যান্ট পদের জন্য আবেদন', 'Application for Junior Accountant'), icon: Icons.subject_rounded),
        DsCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              _title(c, s(bn, 'চিঠি', 'Cover letter')),
              const Spacer(),
              _pill(c, s(bn, 'AI ঘষামাজা করা', 'AI polished'), icon: Icons.auto_awesome_rounded),
            ]),
            _gap(Gap.sm),
            _body(c, s(bn, 'জনাব,\nআমি রহিম উদ্দিন, বিকম (হিসাববিজ্ঞান)। ট্যালি ও এক্সেলে ২ বছরের অভিজ্ঞতা নিয়ে আপনার প্রতিষ্ঠানের জুনিয়র অ্যাকাউন্ট্যান্ট পদে আবেদন করছি…',
                'Dear Sir/Madam,\nI am Rahim Uddin, BCom (Accounting), with 2 years of Tally and Excel experience, applying for the Junior Accountant role…')),
          ]),
        ),
        _gap(),
        DsCard(
          padding: const EdgeInsets.all(Gap.md),
          child: Row(children: [
            _bubble(c, Icons.picture_as_pdf_rounded, color: Brand.danger),
            const SizedBox(width: Gap.md),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(s(bn, 'Rahim_Uddin_CV.pdf', 'Rahim_Uddin_CV.pdf'),
                    style: Theme.of(c).textTheme.bodyLarge?.copyWith(color: t.text, fontWeight: FontWeight.w600)),
                _body(c, s(bn, 'আপনার সিভি · ১৮৪ KB · সংযুক্ত হবে', 'Your CV · 184 KB · will be attached'), muted: true),
              ]),
            ),
            Icon(Icons.check_circle_rounded, color: t.successInk),
          ]),
        ),
        _gap(),
        _note(c, Icons.info_outline_rounded,
            s(bn, 'Assisto নিজে কিছু পাঠায় না। আপনার Gmail খুলবে সব ভরা অবস্থায় — "পাঠান" চাপবেন আপনি।',
                'Assisto never sends anything itself. Your Gmail opens with everything filled in — you press "Send".')),
      ],
      bottom: DsButton(label: s(bn, 'Gmail-এ খুলুন', 'Open in Gmail'), icon: Icons.mail_rounded, expand: true, onPressed: () {}));
}

// ---------------------------------------------------------------- 08 marketing + market

Widget procharOffer(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  return _page(c, bn,
      title: s(bn, 'অফার কোড', 'Offer codes'),
      children: [
        DsHeroCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.xs),
                decoration: BoxDecoration(
                  border: Border.all(color: t.primary, width: 1.5),
                  borderRadius: BorderRadius.circular(DsRadius.small),
                ),
                child: Text('SHEET50', style: tx.titleLarge?.copyWith(color: t.primaryInk, fontWeight: FontWeight.w700, letterSpacing: 1.5)),
              ),
              const Spacer(),
              _pill(c, s(bn, 'চালু', 'Live'), tone: 'ok'),
            ]),
            _gap(Gap.sm),
            _body(c, s(bn, '৳৫০ ছাড় · ৳৫০০-র বেশি কেনায় · ৩১ ডিসেম্বর পর্যন্ত · একজন একবার', '৳50 off · orders over ৳500 · until 31 Dec · once per customer')),
          ]),
        ),
        DsSectionHeader(s(bn, 'ফল (আপনার খাতা থেকে)', 'Results (from your ledger)')),
        DsCard(
          child: Row(children: [
            _stat(c, s(bn, '১২টি', '12'), s(bn, 'অর্ডার', 'Orders')),
            _stat(c, s(bn, '৳৮,৪০০', '৳8,400'), s(bn, 'বিক্রি', 'Sales')),
            _stat(c, s(bn, '৳৬০০', '৳600'), s(bn, 'মোট ছাড়', 'Discount given')),
          ]),
        ),
        DsSectionHeader(s(bn, 'কোন পোস্ট থেকে এল', 'Which post brought them')),
        _group(c, [
          _row(c, s(bn, 'ফেসবুক পোস্ট · ১৪ ডিসেম্বর', 'Facebook post · 14 Dec'),
              sub: s(bn, '"শীতের চাদর — নতুন স্টক"', '"Winter shawls — new stock"'),
              leading: _bubble(c, Icons.campaign_rounded),
              trailing: _pill(c, s(bn, '৯টি', '9'), tone: 'ok')),
          _row(c, s(bn, 'WhatsApp স্ট্যাটাস · ১৬ ডিসেম্বর', 'WhatsApp status · 16 Dec'),
              sub: s(bn, 'কোড SHEET50-WA', 'Code SHEET50-WA'),
              leading: _bubble(c, Icons.chat_rounded, color: Brand.success),
              trailing: _pill(c, s(bn, '৩টি', '3'), tone: 'ok')),
        ]),
        _gap(),
        _note(c, Icons.info_outline_rounded,
            s(bn, 'শুধু যে অর্ডারে কোড লেখা হয়েছে সেগুলোই গোনা হয়। অনুমানের সংখ্যা দেখাই না।',
                'Only orders where the code was entered are counted. No guessed numbers.')),
      ],
      bottom: DsButton(label: s(bn, 'নতুন অফার কোড', 'New offer code'), icon: Icons.add_rounded, expand: true, onPressed: () {}));
}

Widget marketVerify(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  Widget step(int n, String a, String b, String state) => _row(c, a,
      sub: b,
      leading: Container(
        width: 32,
        height: 32,
        alignment: Alignment.center,
        decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: state == 'done' ? t.successBg : state == 'wait' ? t.primarySoft : t.cardAlt),
        child: state == 'done'
            ? Icon(Icons.check_rounded, size: 18, color: t.successInk)
            : Text(bn ? '০১২৩৪৫'[n] : '$n',
                style: Theme.of(c).textTheme.labelLarge?.copyWith(color: t.text, fontWeight: FontWeight.w700)),
      ),
      trailing: state == 'done'
          ? _pill(c, s(bn, 'হয়েছে', 'Done'), tone: 'ok')
          : state == 'wait'
              ? _pill(c, s(bn, 'দেখা হচ্ছে', 'In review'), tone: 'warn')
              : const Icon(Icons.chevron_right_rounded));
  return _page(c, bn,
      title: s(bn, 'বিক্রেতা যাচাই', 'Seller verification'),
      children: [
        DsCard(
          child: Row(children: [
            _bubble(c, Icons.storefront_rounded, size: 48),
            const SizedBox(width: Gap.md),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                _title(c, s(bn, 'রহমান স্টোর', 'Rahman Store')),
                _body(c, s(bn, 'মিরপুর ১০, ঢাকা · মুদি', 'Mirpur 10, Dhaka · Grocery'), muted: true),
              ]),
            ),
          ]),
        ),
        DsSectionHeader(s(bn, '৪টি ধাপ', '4 steps')),
        _group(c, [
          step(1, s(bn, 'জাতীয় পরিচয়পত্র', 'National ID'), s(bn, 'দুই পাশের ছবি', 'Photo of both sides'), 'done'),
          step(2, s(bn, 'ট্রেড লাইসেন্স', 'Trade licence'), s(bn, 'ছবি বা PDF', 'Photo or PDF'), 'wait'),
          step(3, s(bn, 'দোকানের লাইভ ছবি', 'Live shop photo'), s(bn, 'এখনই তোলা, সাইনবোর্ডসহ', 'Taken now, with the signboard'), 'todo'),
          step(4, s(bn, 'bKash / Nagad নম্বর মেলানো', 'Match bKash / Nagad number'), s(bn, 'নিজের নামের নম্বর', 'A number in your own name'), 'todo'),
        ]),
        _gap(),
        Wrap(spacing: Gap.sm, runSpacing: Gap.xs, crossAxisAlignment: WrapCrossAlignment.center, children: [
          _body(c, s(bn, 'যাচাই হলে ক্রেতারা দেখবেন:', 'Once verified, buyers see:'), muted: true),
          _pill(c, s(bn, 'যাচাই করা বিক্রেতা', 'Verified seller'), tone: 'ok', icon: Icons.verified_rounded),
        ]),
        _gap(),
        _note(c, Icons.lock_rounded,
            s(bn, 'কাগজ শুধু যাচাইয়ের জন্য। ক্রেতারা কখনো দেখেন না। যাচাই শেষে ৯০ দিন পর মুছে যায়। সাধারণত ২ কাজের দিনে উত্তর।',
                'Documents are used only to verify you. Buyers never see them. Deleted 90 days after review. Answer usually within 2 working days.'),
            tone: 'ok'),
      ],
      bottom: DsButton(label: s(bn, 'পরের ধাপ: দোকানের ছবি', 'Next: shop photo'), icon: Icons.photo_camera_rounded, expand: true, onPressed: () {}));
}

/// 20 (careermkt): the Market "How it works" sheet with ONE new safety line
/// (lines 1–5 are the shipped text; line 6 is the proposal).
Widget marketSafetyLine(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  Widget line(String text, {bool isNew = false}) => Padding(
        padding: const EdgeInsets.only(bottom: Gap.sm),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Padding(
              padding: const EdgeInsets.only(top: 2, right: Gap.sm),
              child: Icon(isNew ? Icons.shield_outlined : Icons.check_circle_outline_rounded,
                  size: 18, color: isNew ? t.primary : t.text)),
          Expanded(child: _body(c, text)),
        ]),
      );
  return _page(c, bn, title: 'Assisto Market', children: [
    DsCard(
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        _title(c, s(bn, 'Assisto Market কীভাবে কাজ করে', 'How Assisto Market works')),
        _gap(),
        line(s(bn, 'কী লাগবে, কত, ঢাকার কোন এলাকা আর কবের মধ্যে — লিখুন।',
            'Write what you need, how much, your Dhaka area and by when.')),
        line(s(bn, 'শুধু Assisto-র অনুমোদিত বিক্রেতারা গোপনে অফার দেন।',
            'Only sellers the Assisto owner approved can send sealed offers.')),
        line(s(bn, 'কোন অফার সেরা ও কেন, Assisto বুঝিয়ে বলে। সবচেয়ে কম দাম সবসময় দেখায়।',
            'Assisto explains which offer is best and why. The lowest price is always shown.')),
        line(s(bn, 'জিনিস হাতে পেয়ে বিক্রেতাকে নগদে টাকা দেবেন। Assisto কখনো আপনার টাকা নেয় না।',
            'You pay the seller in cash when the goods arrive. Assisto never takes your money.')),
        line(s(bn, 'একসাথে কিনুন: পাশের বাসা, অফিস বা মেস যোগ দিয়ে পরিমাণ বাড়াতে পারেন।',
            'Buy together: neighbours, office or mess can join one need.')),
        Row(children: [
          _pill(c, s(bn, 'নতুন লাইন (প্রস্তাব)', 'New line (proposal)'), tone: 'warn'),
        ]),
        _gap(Gap.xs),
        line(
            s(bn,
                'নিরাপদ থাকুন: টাকা দেওয়ার আগে জিনিস দেখে নিন, আর কখনো bKash বা Nagad-এ আগে টাকা পাঠাবেন না। জিনিস ও তার মানের দায় বিক্রেতার; Assisto শুধু যোগাযোগ করিয়ে দেয়। কিছু ভুল হলে "রিপোর্ট" চাপুন — ভোক্তা অধিকারের হটলাইন ১৬১২১-এও অভিযোগ করতে পারেন।',
                'Stay safe: check the goods before you pay, and never send money in advance by bKash or Nagad. The seller is responsible for the goods and their quality; Assisto only connects you. If something is wrong, tap Report — you can also complain to the consumer rights hotline 16121.'),
            isNew: true),
      ]),
    ),
    _gap(),
    _note(c, Icons.info_outline_rounded,
        s(bn, 'সার্ভারে আগেই চালু: অফারের নোটে অগ্রিম টাকা চাওয়া বা ফোন নম্বর দেওয়া যায় না — বাংলায় কারণসহ ফেরত দেয়।',
            'Already on the server: an offer note cannot ask for an advance or carry a phone number — refused with the reason in Bangla.')),
  ]);
}

/// 21 (train-real): the train page header — the shipped freshness chip, plus
/// ONE new grey line under it: WHEN the place was last confirmed and FROM
/// WHAT (riders' GPS, towers, station reports, a shared 16318 reply), or
/// "Estimate · <source>" when it is not live. Never says "live" for a guess.
Widget trainAsofLine(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  Widget chip(IconData icon, String text, Color bg, Color fg) => Container(
        padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xs),
        decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(20)),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          Icon(icon, size: 16, color: fg),
          const SizedBox(width: Gap.xs),
          Flexible(child: Text(text, style: TextStyle(color: fg, fontWeight: FontWeight.w700))),
        ]),
      );
  Widget header(String chipText, IconData icon, Color bg, Color fg, String line) => DsCard(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          _title(c, s(bn, '৭৭১ · রংপুর এক্সপ্রেস', '771 · Rangpur Express')),
          _gap(Gap.xs),
          Wrap(spacing: 8, runSpacing: 8, children: [
            chip(icon, chipText, bg, fg),
            chip(Icons.schedule_rounded, s(bn, '১০ মিনিট দেরি', '10 min late'), t.dangerBg, t.dangerInk),
          ]),
          _gap(Gap.xs),
          Row(children: [_pill(c, s(bn, 'নতুন লাইন (প্রস্তাব)', 'New line (proposal)'), tone: 'warn')]),
          const SizedBox(height: 4),
          _body(c, line, muted: true),
        ]),
      );
  return _page(c, bn, title: s(bn, 'ট্রেন ট্র্যাকার', 'Train Tracker'), children: [
    header(s(bn, 'লাইভ', 'Live'), Icons.sensors_rounded, t.successBg, t.successInk,
        s(bn, 'সর্বশেষ ১৪:১০ · ৩ জন যাত্রীর GPS', 'As of 14:10 · GPS from 3 riders')),
    _gap(),
    header(s(bn, '১২ মিনিট আগের', '12 min ago'), Icons.history_rounded, t.cardAlt, t.text,
        s(bn, 'সর্বশেষ ১৩:৫৫ · শেয়ার করা ১৬৩১৮ উত্তর বা পোস্ট', 'As of 13:55 · a shared 16318 reply or post')),
    _gap(),
    header(s(bn, 'পূর্বাভাস — লাইভ নয়', 'Predicted — not live'), Icons.insights_rounded, t.primarySoft, t.text,
        s(bn, 'আনুমানিক · এই দিনের সাধারণ দেরি, লাইভ নয়', 'Estimate · the usual delay on this day, not live')),
    _gap(),
    _note(c, Icons.info_outline_rounded,
        s(bn, 'সময় সবসময় ঢাকার সময়ে, বাংলা অ্যাপে বাংলা অঙ্কে। উৎস: যাত্রীদের GPS, মোবাইল টাওয়ার, স্টেশনের রিপোর্ট, শেয়ার করা ১৬৩১৮ উত্তর, এই দিনের সাধারণ দেরি বা অফিসিয়াল সময়সূচি।',
            'Times are always Dhaka time, Bangla digits in the Bangla app. Sources: riders\' GPS, mobile towers, station reports, a shared 16318 reply, the usual delay on this day, or the official timetable.')),
  ]);
}

/// 21 (train-real): the train list after searching a station — a new bold
/// line "At Bogura: 15:41" on each row (the shipped fix says it inside the
/// grey times line with existing texts: "at Bogura · Leaves 15:41 · arrives 19:00").
Widget trainStationTime(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  Widget row(String no, String name, String route, String times, String at, {bool off = false}) => Padding(
        padding: const EdgeInsets.only(bottom: Gap.sm),
        child: DsCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            _title(c, '$no · $name'),
            const SizedBox(height: 2),
            _body(c, route),
            _body(c, times, muted: true, small: true),
            const SizedBox(height: 2),
            Text(at, style: Theme.of(c).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700, color: t.text)),
            if (off) ...[
              const SizedBox(height: 4),
              Text(s(bn, 'এই দিনে ট্রেনটি চলে না (সাপ্তাহিক বন্ধ)।', 'This train does not run on this day (weekly off day).'),
                  style: Theme.of(c).textTheme.labelLarge?.copyWith(color: t.dangerInk, fontWeight: FontWeight.w700)),
            ],
          ]),
        ),
      );
  return _page(c, bn, title: s(bn, 'ট্রেন ট্র্যাকার', 'Train Tracker'), children: [
    _field(c, s(bn, 'ট্রেন বা স্টেশন', 'Train or station'), s(bn, 'বগুড়া', 'Bogura'), icon: Icons.search_rounded),
    _gap(Gap.sm),
    Row(children: [_pill(c, s(bn, 'নতুন লাইন (প্রস্তাব)', 'New line (proposal)'), tone: 'warn')]),
    _gap(Gap.sm),
    row(s(bn, '৭১৩', '713'), s(bn, 'করতোয়া এক্সপ্রেস', 'Karatoa Express'), s(bn, 'সান্তাহার → বুড়িমারী', 'Santahar → Burimari'),
        s(bn, 'ছাড়ে ০৯:২৫ · পৌঁছায় ১৬:০০', 'Leaves 09:25 · arrives 16:00'), s(bn, 'বগুড়া স্টেশনে: ১০:১৯', 'At Bogura: 10:19')),
    row(s(bn, '৭৭১', '771'), s(bn, 'রংপুর এক্সপ্রেস', 'Rangpur Express'), s(bn, 'ঢাকা → রংপুর', 'Dhaka → Rangpur'),
        s(bn, 'ছাড়ে ০৯:১০ · পৌঁছায় ১৯:০০', 'Leaves 09:10 · arrives 19:00'), s(bn, 'বগুড়া স্টেশনে: ১৫:৪১', 'At Bogura: 15:41'),
        off: true),
    _note(c, Icons.info_outline_rounded,
        s(bn, 'এখন অ্যাপে (অনুমোদন ছাড়াই, পুরোনো লেখা দিয়ে): ধূসর লাইনেই "বগুড়া স্টেশনে · ছাড়ে ১৫:৪১ · পৌঁছায় ১৯:০০"। হ্যাঁ বললে এই মোটা আলাদা লাইনটি যোগ হবে।',
            'In the app now (no approval needed, existing texts): the grey line says "at Bogura · Leaves 15:41 · arrives 19:00". On your yes this bold separate line is added.')),
  ]);
}

/// 20 (careermkt): Job Hunter results once the owner connects ReliefWeb —
/// the shipped result card, with "ReliefWeb" as the source label.
Widget jobReliefwebCard(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  Widget src(String label, String n, bool ok) => Padding(
        padding: const EdgeInsets.only(bottom: 4),
        child: Row(children: [
          Icon(ok ? Icons.check_circle_rounded : Icons.error_outline_rounded,
              size: 20, color: ok ? t.successInk : t.dangerInk),
          const SizedBox(width: 8),
          Expanded(child: _body(c, '$label: $n')),
        ]),
      );
  Widget card(String title, String org, String deadline) => Padding(
        padding: const EdgeInsets.only(top: Gap.sm),
        child: DsCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            _title(c, title),
            _body(c, org),
            const SizedBox(height: 4),
            Text(s(bn, 'উৎস: ReliefWeb', 'Source: ReliefWeb'),
                style: Theme.of(c).textTheme.labelMedium?.copyWith(color: t.primary)),
            _body(c, deadline, muted: true, small: true),
            const SizedBox(height: Gap.sm),
            Wrap(spacing: 8, runSpacing: 8, children: [
              DsButton.secondary(onPressed: () {}, icon: Icons.playlist_add_rounded, label: s(bn, 'ট্র্যাক করুন', 'Track')),
              DsButton.secondary(onPressed: () {}, icon: Icons.open_in_new_rounded, label: s(bn, 'খুলুন', 'Open')),
            ]),
          ]),
        ),
      );
  return _page(c, bn, title: s(bn, 'আসল চাকরি খুঁজুন', 'Find real jobs'), children: [
    _field(c, s(bn, 'কী কাজ', 'What job'), 'officer', icon: Icons.search_rounded),
    _field(c, s(bn, 'এলাকা', 'Area'), '', icon: Icons.place_outlined),
    DsSectionHeader(s(bn, '২টি চাকরি', '2 jobs')),
    src('Careerjet', s(bn, 'এখনো যুক্ত নয়', 'not connected yet'), false),
    src('ReliefWeb', s(bn, '২টি চাকরি', '2 jobs'), true),
    card('Protection Officer', s(bn, 'UNHCR · কক্সবাজার', "UNHCR · Cox's Bazar"),
        s(bn, 'শেষ তারিখ: ১০ জানুয়ারি — ট্র্যাক করলে এই তারিখেই রিমাইন্ডার', 'Closes 10 January — tracking sets reminders for this date')),
    card('Field Officer', s(bn, 'BRAC · ঢাকা', 'BRAC · Dhaka'),
        s(bn, 'শেষ তারিখ: ১৫ জানুয়ারি', 'Closes 15 January')),
    _gap(),
    _note(c, Icons.link_rounded,
        s(bn, 'শুধু শিরোনাম, সংস্থা, শহর ও শেষ তারিখ দেখায়; পুরো বিজ্ঞপ্তি ReliefWeb-এ খোলে। মালিক appname যুক্ত না করা পর্যন্ত এই উৎস দেখা যায় না।',
            'Shows only title, organisation, city and closing date; the full posting opens on ReliefWeb. Hidden until the owner connects the appname.')),
  ]);
}

// ---------------------------------------------------------------- registry


// ---------------------------------------------------------------- 50
// Row 46, Blood donor — "who sees my number". Text only: the server now shows
// a donor's chosen-to-show number ONLY to a family whose request the donor
// answered "I can donate". BEFORE = the text in the app today (main ARB,
// typed here); AFTER = this branch's ARB (AppLocalizations).
Widget bloodPhoneTexts(BuildContext c, bool bn) {
  final l = AppLocalizations.of(c);
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  Widget box(String label, String text, {required bool after}) => Container(
        width: double.infinity,
        margin: const EdgeInsets.only(top: Gap.xs),
        padding: const EdgeInsets.all(Gap.md),
        decoration: BoxDecoration(
          color: after ? t.primarySoft : t.cardAlt,
          borderRadius: BorderRadius.circular(DsRadius.card),
          border: Border.all(color: t.border),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(label,
              style: tx.labelLarge?.copyWith(color: after ? t.primaryInk : t.muted, fontWeight: FontWeight.w700)),
          const SizedBox(height: 4),
          Text(text, style: tx.bodyMedium?.copyWith(color: t.text)),
        ]),
      );
  Widget pair(String where, String before, String after) => Padding(
        padding: const EdgeInsets.only(bottom: Gap.lg),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(where, style: tx.titleSmall?.copyWith(color: t.text, fontWeight: FontWeight.w800)),
          box(s(bn, 'আগে (এখন অ্যাপে)', 'Before (in the app today)'), before, after: false),
          box(s(bn, 'পরে (প্রস্তাব)', 'After (proposed)'), after, after: true),
        ]),
      );
  return _page(c, bn, title: l.bpPhonePublicConfirmTitle, children: [
    Text(
        s(bn, '৫০ · রক্তদাতা — নম্বর কে দেখবেন (শুধু লেখা বদল, পাতা একই)',
            '50 · Blood donor — who sees the number (text only, same screens)'),
        style: tx.bodySmall?.copyWith(color: t.muted)),
    _gap(),
    pair(
        s(bn, '১. দাতা হওয়ার পাতা — "${l.bpPhonePublic}"-এর নিচের লেখা',
            '1. Become a donor — under "${l.bpPhonePublic}"'),
        s(bn, 'বন্ধ (প্রস্তাবিত): মানুষ অ্যাপে বার্তা দেন। চালু: কাছাকাছি আপনার গ্রুপ খোঁজা যে কেউ নম্বর দেখেন।',
            'Off (recommended): people message you in the app. On: anyone searching your group nearby sees your number.'),
        l.bpPhonePublicWhoSub),
    pair(
        s(bn, '২. নিশ্চিত করার বাক্স — "${l.bpPhonePublicConfirmTitle}"',
            '2. Confirm box — "${l.bpPhonePublicConfirmTitle}"'),
        s(bn,
            'কাছাকাছি আপনার রক্তের গ্রুপ খোঁজা Assisto-র যে কেউ — অচেনা মানুষও — আপনার নম্বর দেখবেন, কল বা SMS করতে পারবেন। "আমি দাতা" ট্যাব থেকে যেকোনো সময় আবার গোপন করতে পারবেন।',
            'Anyone in Assisto who searches your blood group near you will see your number and can call or SMS you — including people you do not know. You can hide it again any time from the "Me as donor" tab.'),
        l.bpPhonePublicConfirmBody),
    pair(
        s(bn, '৩. "আমি দাতা" ট্যাব — নম্বর খোলা থাকলে', '3. "Me as donor" tab — when the number is shown'),
        s(bn, 'কাছাকাছি আপনার গ্রুপ খোঁজা Assisto-র যে কেউ নম্বরটি দেখে কল করতে পারেন। গোপন করতে চাপুন।',
            'Anyone in Assisto who searches your blood group near you can see and call it. Tap to hide it.'),
        l.bpMePhoneShownSub),
  ]);
}

final mocks = <Mock>[
  const Mock('50_blood_phone_texts', bloodPhoneTexts, size: Size(360, 1180)),
  const Mock('01_train_points', trainPoints),
  const Mock('01_travel_shared', travelShared),
  const Mock('02_wake_test', wakeTest),
  const Mock('02_wake_history', wakeHistory),
  const Mock('03_cctv_direct_scan', hikScan),
  const Mock('03_cctv_direct_channels', hikChannels),
  const Mock('03_cctv_direct_result', hikResult),
  const Mock('04_remote_ask', remoteAsk),
  const Mock('04_remote_helper', remoteHelper),
  const Mock('05_meeting_lobby', meetLobby),
  const Mock('05_meeting_call', meetCall),
  const Mock('05_meeting_minutes', meetMinutes),
  const Mock('06_legacy_nominee_view', legacyNomineeView),
  const Mock('06_legacy_inactivity', legacyInactivity),
  const Mock('07_job_alerts', jobAlerts),
  const Mock('07_job_apply_cv', jobApplyCv),
  const Mock('08_prochar_offer_code', procharOffer),
  const Mock('08_market_seller_verify', marketVerify),
  const Mock('19_family_ledger_history', famLedgerHistory),
  const Mock('19_family_ledger_card_added_by', famLedgerCardAddedBy),
  const Mock('20_market_safety_line', marketSafetyLine),
  const Mock('20_job_reliefweb_card', jobReliefwebCard),
  const Mock('21_train_asof_line', trainAsofLine),
  const Mock('21_train_station_time', trainStationTime),
  // 22: Assisto Share cards in the My Circle group (the REAL ShareCardView;
  // "today" = what build 10422 shows from the same server data).
  const Mock('22_share_signal_today', shareSignalToday,
      variants: [('bn', Brightness.light), ('en', Brightness.dark)]),
  const Mock('22_share_signal_new', shareSignalNew, variants: [
    ('bn', Brightness.light),
    ('en', Brightness.light),
    ('bn', Brightness.dark),
    ('en', Brightness.dark),
  ]),
  const Mock('22_share_signal_tp1', shareSignalTp1),
  const Mock('22_share_brief', shareBrief),
  const Mock('22_share_signal_wide', shareSignalNew,
      variants: [('bn', Brightness.light), ('en', Brightness.dark)],
      size: Size(1000, 760)),
  // 77: vault-phone-first (owner 017) — "move my documents to this phone"
  // (before | after), the user's own delete confirm, the done note.
  const Mock('77_vault_move_prompt', vaultMovePrompt, size: Size(720, 800)),
  const Mock('77_vault_move_confirm', vaultMoveConfirm),
  const Mock('77_vault_move_done', vaultMoveDone),
  // 79-84: REMAINING_WORK new-7 / new-1 / new-2 / new-4 / new-6 / new-11
  // (owner order 029 #6) — before | after, nothing built until yes.
  const Mock('79_task_calendar', taskCalendar, size: Size(720, 800)),
  const Mock('79_task_calendar_week', taskCalendarWeek),
  const Mock('80_offers_coupon', offersCoupon, size: Size(720, 800)),
  const Mock('80_offer_shop_post', offerShopPost),
  const Mock('81_sales_setup_interview', salesSetup, size: Size(720, 860)),
  const Mock('82_ps_suggest', psSuggest, size: Size(720, 800)),
  const Mock('83_farmer_feed', farmerFeed, size: Size(720, 900)),
  const Mock('84_vehicle_safe_sale', vehicleSell, size: Size(720, 860)),
];

// ---------------------------------------------------------- 19 family ledger

/// famledger (P1 #13): the shared family ledger's history — who added,
/// removed or settled what, when. Opens from a "History" icon on the ledger
/// header (next to refresh). Server side is built: GET
/// /family/accounting/history?family=<id>.
Widget famLedgerHistory(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  Widget item(IconData icon, Color color, String who, String what, String when,
          {bool struck = false}) =>
      Padding(
        padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.sm + 2),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          _bubble(c, icon, color: color, size: 36),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(who,
                  style: Theme.of(c).textTheme.bodyLarge
                      ?.copyWith(color: t.text, fontWeight: FontWeight.w600)),
              Text(what,
                  style: Theme.of(c).textTheme.bodyMedium?.copyWith(
                      color: t.muted,
                      decoration: struck ? TextDecoration.lineThrough : null)),
              _body(c, when, muted: true, small: true),
            ]),
          ),
        ]),
      );
  return _page(c, bn,
      title: s(bn, 'হিসাবের ইতিহাস', 'Ledger history'),
      children: [
        _note(c, Icons.groups_rounded,
            s(bn, 'রহমান পরিবার — সবাই একই তালিকা দেখেন। কেউ কিছু মুছলেও এখানে লেখা থাকে।',
                'Rahman family — everyone sees this same list. Even a removed entry stays here.')),
        DsSectionHeader(s(bn, 'আজ', 'Today')),
        _group(c, [
          item(Icons.delete_outline_rounded, Brand.warnInk(c), s(bn, 'আম্মু মুছেছেন', 'Ammu removed'),
              s(bn, 'বাজার ৳৯০০.০০ (লিখেছিলেন রাফি)', 'Bazar ৳900.00 (written by Rafi)'),
              s(bn, 'রাত ৯:১২', '9:12 PM'), struck: true),
          item(Icons.handshake_rounded, t.primary, s(bn, 'রাফি', 'Rafi'),
              s(bn, 'আম্মুকে ফেরত দিলেন ৳৪৫০.০০', 'Paid Ammu back ৳450.00'),
              s(bn, 'বিকেল ৪:০৫', '4:05 PM')),
          item(Icons.savings_rounded, t.primary, s(bn, 'রিনা', 'Rina'),
              s(bn, '"ঈদের তহবিল"-এ দিলেন ৳২,৫০০.০০', 'Gave ৳2,500.00 to "Eid fund"'),
              s(bn, 'দুপুর ১:৪০', '1:40 PM')),
        ]),
        DsSectionHeader(s(bn, 'গতকাল', 'Yesterday')),
        _group(c, [
          item(Icons.add_circle_outline_rounded, t.primary, s(bn, 'আপনি যোগ করলেন', 'You added'),
              s(bn, 'গ্যাস বিল ৳১,২৫০.০০ — দিয়েছেন রিনা', 'Gas bill ৳1,250.00 — paid by Rina'),
              s(bn, 'সন্ধ্যা ৭:২০', '7:20 PM')),
          item(Icons.add_circle_outline_rounded, t.primary, s(bn, 'রাফি যোগ করলেন', 'Rafi added'),
              s(bn, 'বাজার ৳৯০০.০০ — দিয়েছেন রাফি', 'Bazar ৳900.00 — paid by Rafi'),
              s(bn, 'সকাল ৮:০২', '8:02 AM')),
        ]),
        _gap(),
        _note(c, Icons.lock_rounded,
            s(bn, 'শুধু এই পরিবারের সদস্যরা দেখেন। কেউ পরিবার ছাড়লে আর দেখতে পান না; তাঁর পুরোনো লেখা নাম-সহ থাকে।',
                'Only members of this family see it. Someone who leaves loses access at once; their old entries stay, with their name.'),
            tone: 'ok'),
      ]);
}

/// famledger: the shared ledger's expense card with ONE new grey line
/// "Added by <name>" under "Paid by" — shown only when the writer is not the
/// payer (Ammu writes down a bill Rina paid). Server field: added_by_name.
Widget famLedgerCardAddedBy(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  Widget card(String note, String paid, String? added, String total,
          List<(String, String)> shares) =>
      Padding(
        padding: const EdgeInsets.only(bottom: Gap.md),
        child: DsCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Icon(Icons.payments_rounded, color: t.text),
              const SizedBox(width: Gap.md),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(note, style: tx.titleMedium?.copyWith(color: t.text)),
                  Text(paid, style: tx.bodyMedium?.copyWith(color: t.muted)),
                  if (added != null)
                    Container(
                      margin: const EdgeInsets.only(top: 2),
                      padding: const EdgeInsets.symmetric(horizontal: 4),
                      decoration: BoxDecoration(
                          border: Border.all(color: Brand.warning, width: 1.5),
                          borderRadius: BorderRadius.circular(4)),
                      child: Text(added, style: tx.bodyMedium?.copyWith(color: t.muted)),
                    ),
                ]),
              ),
              Text(total, style: tx.bodyLarge?.copyWith(color: t.text, fontWeight: FontWeight.w700)),
              const SizedBox(width: Gap.sm),
              Icon(Icons.delete_outline_rounded, color: t.muted),
            ]),
            _gap(Gap.sm),
            for (final (who, amt) in shares)
              Padding(
                padding: const EdgeInsets.only(top: 2),
                child: Row(children: [
                  Icon(Icons.circle_rounded, size: 6, color: t.text),
                  const SizedBox(width: Gap.sm),
                  Expanded(child: _body(c, who)),
                  _body(c, amt),
                ]),
              ),
          ]),
        ),
      );
  return _page(c, bn,
      title: s(bn, 'পরিবারের হিসাব', 'Family ledger'),
      children: [
        _note(c, Icons.edit_note_rounded,
            s(bn, 'নতুন: হলুদ দাগের লাইনটি — কে লিখেছেন, যখন তিনি নিজে টাকা দেননি। বাকি কার্ড আগের মতোই।',
                'New: only the line in the yellow box — who wrote it, when they are not the payer. The rest of the card is unchanged.'),
            tone: 'warn'),
        _gap(),
        card(s(bn, 'গ্যাস বিল', 'Gas bill'), s(bn, 'দিয়েছেন রিনা', 'Paid by Rina'),
            s(bn, 'যোগ করেছেন আম্মু', 'Added by Ammu'), s(bn, '৳১,২৫০.০০', '৳1,250.00'), [
          (s(bn, 'আমি নিজে', 'Myself'), s(bn, '৳৪১৬.৬৭', '৳416.67')),
          (s(bn, 'রিনা', 'Rina'), s(bn, '৳৪১৬.৬৭', '৳416.67')),
          (s(bn, 'রাফি', 'Rafi'), s(bn, '৳৪১৬.৬৬', '৳416.66')),
        ]),
        card(s(bn, 'বাজার', 'Bazar'), s(bn, 'দিয়েছেন আমি নিজে', 'Paid by Myself'), null,
            s(bn, '৳৯০০.০০', '৳900.00'), [
          (s(bn, 'আমি নিজে', 'Myself'), s(bn, '৳৪৫০.০০', '৳450.00')),
          (s(bn, 'রাফি', 'Rafi'), s(bn, '৳৪৫০.০০', '৳450.00')),
        ]),
        _note(c, Icons.info_outline_rounded,
            s(bn, 'যিনি দিয়েছেন তিনিই লিখলে লাইনটি দেখায় না (দ্বিতীয় কার্ড)।',
                'When the payer wrote it themselves, the line is not shown (second card).')),
      ]);
}

// ---------------------------------------------------------- 22 Assisto Share
// The card is the REAL lib/assisto_share/share_card_view.dart. The card JSON
// is what the server would send (server texts come already in the reader's
// language). "today" leaves out the v1.1 fields, exactly as build 10422
// ignores them; "new" adds buy zone, all targets and the score meter.

Map<String, dynamic> _sigCard(bool bn, {bool v11 = true, bool tp1 = false}) => {
      'kind': 'signal',
      'channel': 'public',
      'title': s(bn, 'GP · গ্রামীণফোন', 'GP · Grameenphone'),
      'subtitle': s(bn, '২২ ডিসেম্বর, দুপুর ১:৩০ · পাবলিক', '22 Dec, 1:30 pm · Public'),
      'badge': tp1
          ? {'text': s(bn, 'টার্গেট ১ ছুঁয়েছে', 'Target 1 hit'), 'tone': 'good'}
          : {'text': s(bn, 'খোলা', 'Open'), 'tone': 'info'},
      'levels': {
        'side': 'buy',
        'entry': 314,
        'stop_loss': tp1 ? 314 : 300,
        'target': 330,
        'currency': '৳',
        if (v11) ...{
          'buy_zone_low': 312,
          'buy_zone_high': 316,
          'targets': [330, 345],
          'targets_hit': tp1 ? 1 : 0,
        },
      },
      if (v11) 'score': 78,
      'lines': [
        {'text': s(bn, 'কেনার জোন ৳৩১২–৩১৬', 'Buy zone ৳312–316'), 'role': 'zone'},
        {'text': s(bn, 'টার্গেট ২: ৳৩৪৫', 'Target 2: ৳345'), 'role': 'targets'},
        {'text': s(bn, 'স্কোর ৭৮/১০০', 'Score 78/100'), 'style': 'bold', 'role': 'score'},
        if (tp1)
          {
            'text': s(bn, 'স্টপ লস এখন এন্ট্রিতে (৳৩১৪)', 'Stop loss moved to entry (৳314)'),
            'style': 'good'
          },
      ],
      'text': s(
          bn,
          'কারণ: ভলিউম গড়ের দ্বিগুণ, দাম ৫০ দিনের গড়ের উপরে বন্ধ হয়েছে।',
          'Why: volume is twice the average and the price closed above its 50-day average.'),
      'actions': [
        {
          'id': 'chart',
          'type': 'link',
          'style': 'secondary',
          'url': 'https://shareassisto.halaladz.com/analyze/GP',
          'label_bn': 'চার্ট দেখুন',
          'label_en': 'Open chart',
        }
      ],
      'disclaimer': s(bn, 'বিনিয়োগ পরামর্শ নয়। দাম কমতেও পারে — নিজে বুঝে সিদ্ধান্ত নিন।',
          'Not investment advice. Prices can fall — decide for yourself.'),
    };

/// The My Circle group chat around the cards (announcements-only group).
Widget _shareChat(BuildContext c, bool bn, List<Widget> items) {
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  return Scaffold(
    backgroundColor: t.bg,
    appBar: AppBar(
      backgroundColor: t.bg,
      leading: BackButton(onPressed: () {}),
      titleSpacing: 0,
      title: Row(children: [
        Container(
          width: 36,
          height: 36,
          decoration: const BoxDecoration(shape: BoxShape.circle, gradient: Brand.gradient),
          child: const Icon(Icons.show_chart_rounded, color: Colors.white, size: 20),
        ),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('Assisto Share Market Analysis',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: tx.titleMedium?.copyWith(color: t.text, fontWeight: FontWeight.w700)),
            Text(s(bn, '১,২৪০ সদস্য', '1,240 members'),
                style: tx.bodySmall?.copyWith(color: t.muted)),
          ]),
        ),
      ]),
      actions: [IconButton(onPressed: () {}, icon: const Icon(Icons.more_vert_rounded))],
    ),
    body: ListView(
      padding: const EdgeInsets.symmetric(vertical: Gap.sm),
      children: [
        Center(child: _pill(c, s(bn, 'আজ', 'Today'), tone: 'muted')),
        const SizedBox(height: Gap.xs),
        ...items,
      ],
    ),
    bottomNavigationBar: Container(
      color: t.cardAlt,
      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.md),
      child: Row(children: [
        Icon(Icons.campaign_rounded, size: 18, color: t.muted),
        const SizedBox(width: Gap.sm),
        Expanded(
            child: Text(s(bn, 'শুধু অ্যাডমিনরা পোস্ট করেন', 'Only admins can post'),
                style: tx.bodyMedium?.copyWith(color: t.muted))),
      ]),
    ),
  );
}

/// The bot's short reply bubble (normal group text message with a quote).
Widget _botReply(BuildContext c, bool bn, {required String quote, required String text, required String time}) {
  final cs = Theme.of(c).colorScheme;
  final tx = Theme.of(c).textTheme;
  return Align(
    alignment: Alignment.centerLeft,
    child: Container(
      constraints: BoxConstraints(maxWidth: MediaQuery.sizeOf(c).width * 0.8 > 520 ? 520 : MediaQuery.sizeOf(c).width * 0.8),
      margin: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xs),
      padding: const EdgeInsets.fromLTRB(Gap.md, Gap.sm, Gap.md, Gap.sm),
      decoration: BoxDecoration(
        color: cs.surfaceContainerHigh,
        borderRadius: BorderRadius.circular(Radii.md),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text('Assisto Share',
            style: tx.labelLarge?.copyWith(color: cs.primary, fontWeight: FontWeight.w700)),
        const SizedBox(height: Gap.xs),
        Container(
          margin: const EdgeInsets.only(bottom: Gap.xs),
          padding: const EdgeInsets.fromLTRB(Gap.sm, Gap.xs, Gap.sm, Gap.xs),
          decoration: BoxDecoration(
            color: cs.primary.withValues(alpha: 0.10),
            border: Border(left: BorderSide(color: cs.primary, width: 3)),
            borderRadius: BorderRadius.circular(Radii.sm),
          ),
          child: Text(quote,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: AType.bodySmall.copyWith(color: cs.onSurface)),
        ),
        Text(text, style: tx.bodyLarge?.copyWith(color: cs.onSurface)),
        Align(
          alignment: Alignment.centerRight,
          child: Text(time, style: tx.labelSmall?.copyWith(color: cs.onSurfaceVariant)),
        ),
      ]),
    ),
  );
}

Widget _realCard(Map<String, dynamic> j) => ShareCardView(card: ShareCard.fromJson(j));

Widget shareSignalToday(BuildContext c, bool bn) =>
    _shareChat(c, bn, [_realCard(_sigCard(bn, v11: false))]);

Widget shareSignalNew(BuildContext c, bool bn) =>
    _shareChat(c, bn, [_realCard(_sigCard(bn))]);

Widget shareSignalTp1(BuildContext c, bool bn) => _shareChat(c, bn, [
      _realCard(_sigCard(bn, tp1: true)),
      _botReply(c, bn,
          quote: s(bn, 'GP · গ্রামীণফোন · কেনার জোন ৳৩১২–৩১৬', 'GP · Grameenphone · Buy zone ৳312–316'),
          text: s(bn, 'GP টার্গেট ১ ছুঁয়েছে ৳৩৩০-এ। খরচ বাদে নিট +৪.৮%। বাকি অংশের স্টপ লস এখন এন্ট্রিতে (৳৩১৪)।',
              'GP hit Target 1 at ৳330. Net +4.8% after costs. Stop loss for the rest is now at entry (৳314).'),
          time: s(bn, 'বিকেল ৩:০৫', '3:05 pm')),
    ]);

/// A stand-in for the brief's picture (the server sends a real PNG).
class _BriefChart extends CustomPainter {
  _BriefChart(this.line, this.grid);
  final Color line, grid;
  @override
  void paint(Canvas canvas, Size size) {
    final g = Paint()
      ..color = grid
      ..strokeWidth = 1;
    for (var i = 1; i < 4; i++) {
      final y = size.height * i / 4;
      canvas.drawLine(Offset(0, y), Offset(size.width, y), g);
    }
    const v = [0.62, 0.58, 0.64, 0.55, 0.50, 0.53, 0.44, 0.47, 0.40, 0.36, 0.41, 0.33, 0.30, 0.34, 0.27];
    final path = Path();
    for (var i = 0; i < v.length; i++) {
      final o = Offset(size.width * i / (v.length - 1), size.height * v[i]);
      i == 0 ? path.moveTo(o.dx, o.dy) : path.lineTo(o.dx, o.dy);
    }
    canvas.drawPath(
        path,
        Paint()
          ..color = line
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2.5);
  }

  @override
  bool shouldRepaint(_BriefChart o) => false;
}

Widget shareBrief(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  ShareCardView.debugImage = (_) => Container(
        color: t.cardAlt,
        padding: const EdgeInsets.all(Gap.md),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(s(bn, 'ডিএসইএক্স ৬,২১৪  +০.৮%', 'DSEX 6,214  +0.8%'),
              style: tx.titleMedium?.copyWith(color: t.text, fontWeight: FontWeight.w700)),
          const SizedBox(height: Gap.sm),
          Expanded(child: CustomPaint(painter: _BriefChart(t.successInk, t.border), size: Size.infinite)),
        ]),
      );
  return _shareChat(c, bn, [
    _realCard({
      'kind': 'brief',
      'channel': 'public',
      'title': s(bn, 'আজকের বাজার — ২২ ডিসেম্বর', 'Market today — 22 Dec'),
      'subtitle': s(bn, 'বিকেল ৩:১৫ · পাবলিক', '3:15 pm · Public'),
      'badge': {'text': s(bn, 'দৈনিক ব্রিফ', 'Daily brief'), 'tone': 'public'},
      'image': {'url': 'https://shareassisto.halaladz.com/img/brief.png', 'w': 1200, 'h': 675},
      'text': s(
          bn,
          'ডিএসইএক্স ৪৯ পয়েন্ট বেড়ে ৬,২১৪। লেনদেন ৮৪২ কোটি টাকা।\n'
              'সবচেয়ে বেশি বেড়েছে: ব্যাংক ও ওষুধ খাত।\n'
              'আগামীকাল নজরে: GP, BXPHARMA, SQURPHARMA।',
          'DSEX up 49 points to 6,214. Turnover Tk 842 crore.\n'
              'Best sectors: banks and pharma.\n'
              'Watch tomorrow: GP, BXPHARMA, SQURPHARMA.'),
      'disclaimer': s(bn, 'বিনিয়োগ পরামর্শ নয়। দাম কমতেও পারে — নিজে বুঝে সিদ্ধান্ত নিন।',
          'Not investment advice. Prices can fall — decide for yourself.'),
    }),
  ]);
}

/// A phone-like status strip carrying the "mockup" tag, so nobody mistakes
/// a mockup for a shipped screen (and the tag never covers the design).
Widget _statusStrip(BuildContext c, bool bn) {
  final dark = Theme.of(c).brightness == Brightness.dark;
  final ink = dark ? Colors.white : const Color(0xFF1B1B1F);
  final st = Theme.of(c).textTheme.labelSmall;
  return Container(
    height: 24,
    color: dark ? Colors.black : const Color(0xFFC9D8F7),
    padding: const EdgeInsets.symmetric(horizontal: 12),
    child: Row(children: [
      Text(bn ? '৯:৪১' : '9:41', style: st?.copyWith(color: ink, fontWeight: FontWeight.w600)),
      const Spacer(),
      Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 1),
        decoration: BoxDecoration(color: const Color(0xFF5F5E66), borderRadius: BorderRadius.circular(99)),
        child: Text(bn ? 'নকশা — এখনো তৈরি হয়নি' : 'MOCKUP — not built yet',
            style: st?.copyWith(color: Colors.white, fontWeight: FontWeight.w600)),
      ),
      const Spacer(),
      Icon(Icons.signal_cellular_alt_rounded, size: 14, color: ink),
      const SizedBox(width: 4),
      Icon(Icons.battery_full_rounded, size: 14, color: ink),
    ]),
  );
}

void main() {
  setUpAll(() async {
    await loadAppFonts();
    // Material icons (the gallery loads them the same way).
    final root = Platform.environment['FLUTTER_ROOT'] ??
        '${Platform.environment['HOME']}/assisto/tools/flutter';
    final icons = File('$root/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf');
    if (icons.existsSync()) {
      final l = FontLoader('MaterialIcons')
        ..addFont(icons.readAsBytes().then((b) => ByteData.view(b.buffer)));
      await l.load();
    }
    if (_outDir != null) Directory(_outDir!).createSync(recursive: true);
  });

  const variants = [('bn', Brightness.light), ('en', Brightness.light), ('bn', Brightness.dark)];
  for (final m in mocks) {
    for (final (lang, br) in m.variants ?? variants) {
      final name = '${m.id}_$lang${br == Brightness.dark ? '_dark' : ''}';
      testWidgets('mockup $name', (tester) async {
        debugDisableShadows = false;
        DsPerf.debugLite = false;
        try {
        await tester.binding.setSurfaceSize(m.size);
        addTearDown(() => tester.binding.setSurfaceSize(null));
        final key = GlobalKey();
        final bn = lang == 'bn';
        await tester.pumpWidget(RepaintBoundary(
          key: key,
          child: MediaQuery(
            data: MediaQueryData(size: m.size),
            child: MaterialApp(
              debugShowCheckedModeBanner: false,
              locale: Locale(lang),
              supportedLocales: const [Locale('bn'), Locale('en')],
              localizationsDelegates: const [
                AppLocalizations.delegate,
                GlobalMaterialLocalizations.delegate,
                GlobalWidgetsLocalizations.delegate,
                GlobalCupertinoLocalizations.delegate,
              ],
              theme: AssistoTheme.light,
              darkTheme: AssistoTheme.dark,
              themeMode: br == Brightness.light ? ThemeMode.light : ThemeMode.dark,
              home: Builder(
                  builder: (c) => Column(children: [
                        _statusStrip(c, bn),
                        Expanded(child: m.build(c, bn)),
                      ])),
            ),
          ),
        ));
        for (var i = 0; i < 4; i++) {
          await tester.pump(const Duration(milliseconds: 60));
        }
        expect(tester.takeException(), isNull);
        if (_outDir != null) {
          final boundary = key.currentContext!.findRenderObject() as RenderRepaintBoundary;
          final image = await tester.runAsync(() => boundary.toImage(pixelRatio: 2.0)) as ui.Image;
          final bytes = await tester.runAsync(() => image.toByteData(format: ui.ImageByteFormat.png));
          File('$_outDir/$name.png').writeAsBytesSync(bytes!.buffer.asUint8List());
          image.dispose();
        }
        } finally {
          debugDisableShadows = true;
          DsPerf.debugLite = null;
          ShareCardView.debugImage = null;
        }
      });
    }
  }
}


// ---------------------------------------------------------- 77 vault phone-first

Widget _vaultDocCard(BuildContext c, IconData icon, String title, String sub, Widget? badge) {
  final t = DsTokens.of(c);
  return Padding(
    padding: const EdgeInsets.only(bottom: Gap.sm),
    child: DsCard(
      padding: const EdgeInsets.all(Gap.md),
      child: Row(children: [
        Container(
          width: 44,
          height: 44,
          decoration: BoxDecoration(color: t.primarySoft, borderRadius: BorderRadius.circular(DsRadius.card)),
          child: Icon(icon, color: t.primaryInk),
        ),
        const SizedBox(width: Gap.md),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(title,
                style: Theme.of(c).textTheme.titleMedium?.copyWith(color: t.text, fontWeight: FontWeight.w700)),
            const SizedBox(height: 2),
            Wrap(spacing: Gap.sm, runSpacing: Gap.xs, crossAxisAlignment: WrapCrossAlignment.center, children: [
              _body(c, sub, muted: true, small: true),
              if (badge != null) badge,
            ]),
          ]),
        ),
        Icon(Icons.chevron_right_rounded, color: t.muted),
      ]),
    ),
  );
}

List<Widget> _vaultDocs(BuildContext c, bool bn) => [
      _vaultDocCard(c, Icons.flight_rounded, s(bn, 'পাসপোর্ট (নমুনা)', 'Passport (sample)'),
          s(bn, 'মেয়াদ ১ ফেব ২০২৭', 'Expires 1 Feb 2027'), _pill(c, s(bn, '৩৮ দিন বাকি', '38 days left'), tone: 'warn')),
      _vaultDocCard(c, Icons.badge_rounded, s(bn, 'জাতীয় পরিচয়পত্র', 'National ID'), 'NID', null),
      _vaultDocCard(c, Icons.receipt_long_rounded, s(bn, 'TIN সার্টিফিকেট', 'TIN certificate'),
          s(bn, 'সার্টিফিকেট', 'Certificate'), null),
    ];

Widget _vaultList(BuildContext c, bool bn, {required List<Widget> top}) => _page(c, bn,
    title: s(bn, 'ডকুমেন্টস', 'Documents'),
    actions: [IconButton(onPressed: () {}, icon: const Icon(Icons.search_rounded)),
      IconButton(onPressed: () {}, icon: const Icon(Icons.shield_outlined))],
    children: [...top, ..._vaultDocs(c, bn)]);

Widget _vaultBackupRow(BuildContext c, bool bn, bool on) => Padding(
      padding: const EdgeInsets.only(bottom: Gap.sm),
      child: _group(c, [
        DsListRow(
          leading: _bubble(c, on ? Icons.cloud_done_rounded : Icons.phone_android_rounded),
          title: s(bn, 'এনক্রিপ্টেড ব্যাকআপ', 'Encrypted backup'),
          subtitle: on
              ? s(bn, 'চালু: এন্ড-টু-এন্ড এনক্রিপ্টেড, শুধু আপনিই খুলতে পারবেন',
                  'On: end-to-end encrypted, only you can open it')
              : s(bn, 'বন্ধ: কিছুই এই ফোনের বাইরে যায় না', 'Off: nothing leaves this phone'),
          trailing: Switch(value: on, onChanged: (_) {}),
        ),
      ]),
    );

Widget _vaultMoveSheet(BuildContext c, bool bn) {
  final t = DsTokens.of(c);
  Widget point(IconData i, String text) => Padding(
        padding: const EdgeInsets.only(top: Gap.xs),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(i, size: 18, color: t.primaryInk),
          const SizedBox(width: Gap.sm),
          Expanded(child: _body(c, text)),
        ]),
      );
  return Material(
    color: Colors.transparent,
    child: Container(
    decoration: BoxDecoration(
      color: t.card,
      borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
    ),
    padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.lg),
    child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
      Center(
        child: Container(width: 32, height: 4,
            decoration: BoxDecoration(color: t.border, borderRadius: BorderRadius.circular(2))),
      ),
      _gap(),
      Row(children: [
        _bubble(c, Icons.phone_android_rounded, size: 44),
        const SizedBox(width: Gap.md),
        Expanded(
          child: Text(s(bn, 'আমার কাগজ এই ফোনে আনুন', 'Move my documents to this phone'),
              style: Theme.of(c).textTheme.titleLarge?.copyWith(color: t.text, fontWeight: FontWeight.w800)),
        ),
      ]),
      _gap(Gap.sm),
      _body(c, s(bn, 'আপনার ৩টি কাগজ Assisto-র সার্ভারে রাখা আছে। এই ফোনে আনুন:',
          "3 of your documents are kept on Assisto's server. Move them to this phone:")),
      point(Icons.lock_rounded, s(bn, 'এই ফোনে এনক্রিপ্ট করে রাখা হবে।', 'They are encrypted on this phone.')),
      point(Icons.wifi_off_rounded,
          s(bn, 'নেট ছাড়াও খুলবে, নবায়নের সতর্কতাও আসবে।', 'They open and remind you even without internet.')),
      point(Icons.verified_user_rounded, s(bn, 'আপনি না বললে সার্ভার থেকে কিছুই মোছা হবে না।',
          'Nothing is deleted from the server until you say so.')),
      _gap(),
      Container(
        padding: const EdgeInsets.all(Gap.md),
        decoration: BoxDecoration(
          color: t.dangerBg,
          border: Border.all(color: t.dangerBorder),
          borderRadius: BorderRadius.circular(DsRadius.card),
        ),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(Icons.warning_amber_rounded, color: t.dangerInk),
          const SizedBox(width: Gap.sm),
          Expanded(
            child: Text(
                s(bn, 'ব্যাকআপ বন্ধ। ফোন হারালে বা রিসেট করলে শুধু এই ফোনে থাকা কাগজ চিরতরে হারাবে। আগে এনক্রিপ্টেড ব্যাকআপ চালু করুন: শুধু আপনিই খুলতে পারবেন, আপনার পাসফ্রেজ দিয়ে।',
                    'Backup is off. If you lose or reset this phone, documents kept only on it are lost for good. Turn on the encrypted backup first: only you can open it, with your passphrase.'),
                style: Theme.of(c).textTheme.bodyMedium?.copyWith(color: t.dangerInk)),
          ),
        ]),
      ),
      _gap(),
      DsButton(label: s(bn, 'ব্যাকআপ চালু করে আনুন', 'Turn on backup, then move'), icon: Icons.cloud_done_rounded,
          expand: true, onPressed: () {}),
      _gap(Gap.sm),
      DsButton.secondary(label: s(bn, 'ব্যাকআপ ছাড়াই আনুন', 'Move without backup'), icon: Icons.phone_android_rounded,
          expand: true, onPressed: () {}),
      Center(child: TextButton(onPressed: () {}, child: Text(s(bn, 'এখন না', 'Not now')))),
    ]),
  ));
}

Widget _beforeAfterPane(BuildContext c, String label, Widget child) => Expanded(
      child: Column(children: [
        Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(vertical: 4),
          color: DsTokens.of(c).cardAlt,
          child: Text(label, textAlign: TextAlign.center,
              style: Theme.of(c).textTheme.labelLarge?.copyWith(color: DsTokens.of(c).text, fontWeight: FontWeight.w700)),
        ),
        Expanded(child: child),
      ]),
    );

/// 77 (before | after): today the vault opens the server's list; after, the
/// first open on the phone-first build offers to move the old server copies.
Widget vaultMovePrompt(BuildContext c, bool bn) => Row(children: [
      _beforeAfterPane(
          c,
          s(bn, 'আগে', 'Before'),
          _vaultList(c, bn, top: [
            _note(c, Icons.cloud_rounded,
                s(bn, 'কাগজ সার্ভার থেকে আসে; নেট না থাকলে শুধু সেভ করা কপি।',
                    'Documents load from the server; no internet = only saved copies.')),
            _gap(Gap.sm),
          ])),
      VerticalDivider(width: 1, color: DsTokens.of(c).border),
      _beforeAfterPane(
          c,
          s(bn, 'পরে', 'After'),
          Stack(children: [
            _vaultList(c, bn, top: [_vaultBackupRow(c, bn, false)]),
            Positioned.fill(child: Container(color: Colors.black.withValues(alpha: 0.45))),
            Align(alignment: Alignment.bottomCenter, child: _vaultMoveSheet(c, bn)),
          ])),
    ]);

Widget _vaultDialog(BuildContext c, {required String title, required List<Widget> body, required List<Widget> actions, IconData? icon}) {
  final t = DsTokens.of(c);
  return Center(
    child: Material(
      color: Colors.transparent,
      child: Container(
      margin: const EdgeInsets.symmetric(horizontal: Gap.lg),
      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.lg, Gap.lg, Gap.sm),
      decoration: BoxDecoration(color: t.card, borderRadius: BorderRadius.circular(28)),
      child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
        if (icon != null) Center(child: Icon(icon, color: t.successInk, size: 28)),
        if (icon != null) _gap(Gap.sm),
        Text(title, style: Theme.of(c).textTheme.headlineSmall?.copyWith(color: t.text)),
        _gap(),
        ...body,
        _gap(Gap.sm),
        Wrap(alignment: WrapAlignment.end, spacing: Gap.sm, runSpacing: Gap.xs, children: actions),
      ]),
    )),
  );
}

/// 77: nothing is deleted until the user says so — the confirm.
Widget vaultMoveConfirm(BuildContext c, bool bn) => Stack(children: [
      _vaultList(c, bn, top: [_vaultBackupRow(c, bn, false)]),
      Positioned.fill(child: Container(color: Colors.black.withValues(alpha: 0.45))),
      _vaultDialog(c,
          title: s(bn, 'সার্ভারের পুরোনো কপি মুছবেন?', 'Delete the old server copies?'),
          body: [
            _body(c, s(bn, '৩টি কাগজ এখন এই ফোনে নিরাপদে আছে (মিলিয়ে দেখা হয়েছে)। Assisto-র সার্ভার থেকে পুরোনো কপিগুলো মুছবেন? মুছলে আর ফেরত আসবে না।',
                "3 documents are now safely on this phone (checked). Delete their old copies from Assisto's server? This cannot be undone.")),
            _gap(Gap.sm),
            _note(c, Icons.info_outline_rounded,
                s(bn, 'ব্যাকআপ ছাড়া ফোন হারালে এই কাগজগুলোও হারাবে।',
                    'Without a backup, losing this phone means losing these documents.'),
                tone: 'warn'),
          ],
          actions: [
            TextButton(onPressed: () {}, child: Text(s(bn, 'এখন রাখুন', 'Keep for now'))),
            DsButton.danger(
                label: s(bn, 'সার্ভারের কপি মুছুন', 'Delete server copies'),
                icon: Icons.delete_forever_rounded,
                onPressed: () {}),
          ]),
    ]);

/// 77: after the server said "deleted" — said plainly; the backup row.
Widget vaultMoveDone(BuildContext c, bool bn) => Stack(children: [
      _vaultList(c, bn, top: [_vaultBackupRow(c, bn, true)]),
      Positioned.fill(child: Container(color: Colors.black.withValues(alpha: 0.45))),
      _vaultDialog(c,
          icon: Icons.check_circle_rounded,
          title: s(bn, 'এই ফোনে আনা হয়েছে', 'Moved to this phone'),
          body: [
            _body(c, s(bn, 'সার্ভারের পুরোনো কপি মোছা হয়েছে (৩টি)। আপনার কাগজ এই ফোনে আছে, সাথে এমন এনক্রিপ্টেড ব্যাকআপ যা শুধু আপনিই খুলতে পারবেন।',
                'Deleted the old server copies (3). Your documents are on this phone, with an encrypted backup only you can open.')),
          ],
          actions: [FilledButton(onPressed: () {}, child: const Text('OK'))]),
    ]);


// ------------------------------------------- 79-84 remaining-work mockups
// owner order 029 #6: the open-for-us rows of REMAINING_WORK_BN.md that need
// a new screen (new-7, new-1, new-2, new-4, new-6, new-11). Before | after,
// drawn with the app theme; nothing is built until the owner's yes.

const _bnDigits = ['০', '১', '২', '৩', '৪', '৫', '৬', '৭', '৮', '৯'];
String _n(bool bn, int v) =>
    bn ? '$v'.split('').map((d) => _bnDigits[int.parse(d)]).join() : '$v';

Widget _baRow(BuildContext c, bool bn, Widget before, Widget after) => Row(children: [
      _beforeAfterPane(c, s(bn, 'আগে (এখন)', 'Before (today)'), before),
      VerticalDivider(width: 1, color: DsTokens.of(c).border),
      _beforeAfterPane(c, s(bn, 'পরে (নকশা)', 'After (design)'), after),
    ]);

Widget _taskRow(BuildContext c, bool bn, String title, String due, String status, {String tone = 'info'}) =>
    _row(c, title,
        sub: due,
        leading: _bubble(c, Icons.check_circle_outline_rounded, size: 36),
        trailing: _pill(c, status, tone: tone));

// ---------------------------------------------------------- 79 task calendar

Widget _taskListToday(BuildContext c, bool bn, {Widget? header}) => _page(c, bn,
        title: s(bn, 'বাসা বদল', 'House move'),
        children: [
          if (header != null) ...[header, _gap(Gap.sm)],
          _group(c, [
            _taskRow(c, bn, s(bn, 'ভ্যান ঠিক করা', 'Book the van'), s(bn, 'শেষ তারিখ: ৮ জানু', 'Due: 8 Jan'), s(bn, 'চলছে', 'Doing')),
            _taskRow(c, bn, s(bn, 'বাড়িওয়ালাকে জানানো', 'Tell the landlord'), s(bn, 'শেষ তারিখ: ৫ জানু', 'Due: 5 Jan'), s(bn, 'বাকি', 'To do'), tone: 'warn'),
            _taskRow(c, bn, s(bn, 'বাক্স কেনা', 'Buy boxes'), s(bn, 'শেষ তারিখ: ৩ জানু · রিনা', 'Due: 3 Jan · Rina'), s(bn, 'শেষ', 'Done'), tone: 'ok'),
            _taskRow(c, bn, s(bn, 'গ্যাস লাইন বন্ধের আবেদন', 'Gas line close request'), s(bn, 'শেষ তারিখ: ১২ জানু', 'Due: 12 Jan'), s(bn, 'বাকি', 'To do'), tone: 'warn'),
          ]),
        ],
        bottom: DsButton(label: s(bn, 'নতুন টাস্ক', 'New task'), icon: Icons.add_rounded, onPressed: () {}, expand: true));

Widget _viewSwitch(BuildContext c, bool bn, bool calendar) => SegmentedButton<int>(
      segments: [
        ButtonSegment(value: 0, icon: const Icon(Icons.view_list_rounded), label: Text(s(bn, 'তালিকা', 'List'))),
        ButtonSegment(value: 1, icon: const Icon(Icons.calendar_month_rounded), label: Text(s(bn, 'ক্যালেন্ডার', 'Calendar'))),
      ],
      selected: {calendar ? 1 : 0},
      onSelectionChanged: (_) {},
    );

Widget _monthGrid(BuildContext c, bool bn, {required Map<int, int> dots, required int picked}) {
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  final heads = bn ? ['শনি', 'রবি', 'সোম', 'মঙ্গল', 'বুধ', 'বৃহঃ', 'শুক্র'] : ['Sat', 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri'];
  // January 2027 starts on a Friday (col 6 with a Saturday-first week).
  const firstCol = 6;
  final cells = <Widget>[];
  for (var i = 0; i < 42; i++) {
    final day = i - firstCol + 1;
    if (day < 1 || day > 31) {
      cells.add(const SizedBox(height: 40));
      continue;
    }
    final sel = day == picked;
    final n = dots[day] ?? 0;
    cells.add(SizedBox(
      height: 40,
      child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
        Container(
          width: 28,
          height: 24,
          alignment: Alignment.center,
          decoration: sel ? BoxDecoration(color: t.primary, borderRadius: BorderRadius.circular(12)) : null,
          child: Text(_n(bn, day),
              style: tx.bodySmall?.copyWith(color: sel ? t.onPrimary : t.text, fontWeight: sel ? FontWeight.w700 : null)),
        ),
        const SizedBox(height: 2),
        Row(mainAxisAlignment: MainAxisAlignment.center, children: [
          for (var k = 0; k < n.clamp(0, 3); k++)
            Container(
                width: 5,
                height: 5,
                margin: const EdgeInsets.symmetric(horizontal: 1),
                decoration: BoxDecoration(color: k == 0 ? t.primary : t.successInk, shape: BoxShape.circle)),
        ]),
      ]),
    ));
  }
  return DsCard(
    padding: const EdgeInsets.all(Gap.sm),
    child: Column(children: [
      Row(children: [
        IconButton(onPressed: () {}, icon: const Icon(Icons.chevron_left_rounded)),
        Expanded(child: Text(s(bn, 'জানুয়ারি ২০২৭', 'January 2027'), textAlign: TextAlign.center, style: tx.titleSmall?.copyWith(color: t.text, fontWeight: FontWeight.w700))),
        IconButton(onPressed: () {}, icon: const Icon(Icons.chevron_right_rounded)),
      ]),
      Row(children: [
        for (final h in heads)
          Expanded(child: Text(h, textAlign: TextAlign.center, style: tx.labelSmall?.copyWith(color: t.muted))),
      ]),
      for (var r = 0; r < 6; r++)
        Row(children: [for (var k = 0; k < 7; k++) Expanded(child: cells[r * 7 + k])]),
    ]),
  );
}

Widget taskCalendar(BuildContext c, bool bn) => _baRow(
    c,
    bn,
    _taskListToday(c, bn),
    _page(c, bn,
        title: s(bn, 'বাসা বদল', 'House move'),
        children: [
          _viewSwitch(c, bn, true),
          _gap(Gap.sm),
          _monthGrid(c, bn, dots: const {3: 1, 5: 1, 8: 2, 12: 1, 20: 1}, picked: 8),
          _gap(Gap.sm),
          _title(c, s(bn, 'শুক্রবার, ৮ জানুয়ারি — ২টি টাস্ক', 'Friday, 8 January — 2 tasks')),
          _gap(Gap.xs),
          _group(c, [
            _taskRow(c, bn, s(bn, 'ভ্যান ঠিক করা', 'Book the van'), s(bn, 'আমার', 'Mine'), s(bn, 'চলছে', 'Doing')),
            _taskRow(c, bn, s(bn, 'চাবি হস্তান্তর', 'Hand over keys'), s(bn, 'শেয়ার করা · রিনা', 'Shared · Rina'), s(bn, 'বাকি', 'To do'), tone: 'warn'),
          ]),
          _gap(Gap.sm),
          _body(c, s(bn, 'বিন্দু = সেদিন শেষ-তারিখের টাস্ক (নীল = আমার, সবুজ = শেয়ার করা)। শেষ-তারিখ ছাড়া টাস্ক তালিকায় থাকে।',
              'Dot = a task due that day (blue = mine, green = shared). Tasks without a due date stay in the list.'), muted: true, small: true),
        ],
        bottom: DsButton(label: s(bn, '৮ জানুয়ারিতে নতুন টাস্ক', 'New task on 8 January'), icon: Icons.add_rounded, onPressed: () {}, expand: true)));

Widget taskCalendarWeek(BuildContext c, bool bn) {
  final days = bn
      ? ['শনি ২', 'রবি ৩', 'সোম ৪', 'মঙ্গল ৫', 'বুধ ৬', 'বৃহঃ ৭', 'শুক্র ৮']
      : ['Sat 2', 'Sun 3', 'Mon 4', 'Tue 5', 'Wed 6', 'Thu 7', 'Fri 8'];
  final items = <int, List<String>>{
    1: [s(bn, 'বাক্স কেনা ✓', 'Buy boxes ✓')],
    3: [s(bn, 'বাড়িওয়ালাকে জানানো', 'Tell the landlord')],
    6: [s(bn, 'ভ্যান ঠিক করা', 'Book the van'), s(bn, 'চাবি হস্তান্তর', 'Hand over keys')],
  };
  return _page(c, bn, title: s(bn, 'বাসা বদল', 'House move'), children: [
    _viewSwitch(c, bn, true),
    _gap(Gap.sm),
    Row(children: [
      Expanded(child: _title(c, s(bn, 'এই সপ্তাহ', 'This week'))),
      _pill(c, s(bn, 'মাস', 'Month'), tone: 'muted'),
      const SizedBox(width: Gap.xs),
      _pill(c, s(bn, 'সপ্তাহ', 'Week')),
    ]),
    _gap(Gap.sm),
    _group(c, [
      for (var i = 0; i < 7; i++)
        _row(c, days[i],
            sub: (items[i] ?? []).isEmpty ? s(bn, 'কোনো টাস্ক নেই', 'No tasks') : items[i]!.join(' · '),
            leading: _bubble(c, (items[i] ?? []).isEmpty ? Icons.event_available_rounded : Icons.event_note_rounded, size: 32)),
    ]),
  ]);
}

// ---------------------------------------------------------- 80 offers + coupons

Widget _offerCard(BuildContext c, bool bn, String brand, String title, {String? code, String? until, String? src}) {
  final t = DsTokens.of(c);
  return Padding(
    padding: const EdgeInsets.only(bottom: Gap.sm),
    child: DsCard(
      padding: const EdgeInsets.all(Gap.md),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          _bubble(c, Icons.local_offer_rounded, size: 32),
          const SizedBox(width: Gap.sm),
          Expanded(child: Text(brand, style: Theme.of(c).textTheme.labelLarge?.copyWith(color: t.muted))),
          if (until != null) _pill(c, until, tone: 'warn'),
        ]),
        _gap(Gap.sm),
        _title(c, title),
        if (code != null) ...[
          _gap(Gap.sm),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.sm),
            decoration: BoxDecoration(border: Border.all(color: t.primary), borderRadius: BorderRadius.circular(DsRadius.small)),
            child: Row(children: [
              Expanded(child: Text(code, style: Theme.of(c).textTheme.titleSmall?.copyWith(color: t.text, fontWeight: FontWeight.w700, letterSpacing: 1.2))),
              Icon(Icons.copy_rounded, size: 18, color: t.primaryInk),
              const SizedBox(width: 4),
              Text(s(bn, 'কপি', 'Copy'), style: Theme.of(c).textTheme.labelLarge?.copyWith(color: t.primaryInk)),
            ]),
          ),
        ],
        if (src != null) ...[_gap(Gap.xs), _body(c, src, muted: true, small: true)],
      ]),
    ),
  );
}

Widget offersCoupon(BuildContext c, bool bn) => _baRow(
    c,
    bn,
    _page(c, bn, title: s(bn, 'অফার', 'Offers'), children: [
      _offerCard(c, bn, s(bn, 'একটি সুপারশপ', 'A supershop'), s(bn, 'সব সবজিতে ১০% ছাড়', '10% off all vegetables')),
      _offerCard(c, bn, s(bn, 'একটি ফোন-দোকান', 'A phone shop'), s(bn, 'চার্জার কিনলে কেবল ফ্রি', 'Free cable with a charger')),
      _body(c, s(bn, 'কোড, শেষ তারিখ বা উৎস দেখা যায় না।', 'No code, end date or source is shown.'), muted: true, small: true),
    ]),
    _page(c, bn, title: s(bn, 'অফার', 'Offers'), children: [
      Wrap(spacing: Gap.xs, runSpacing: Gap.xs, children: [
        _pill(c, s(bn, 'সব', 'All')),
        _pill(c, s(bn, 'কাছের দোকান', 'Nearby shops'), tone: 'muted'),
        _pill(c, s(bn, 'কোড আছে', 'Has a code'), tone: 'muted'),
      ]),
      _gap(Gap.sm),
      _offerCard(c, bn, s(bn, 'রহিম স্টোর · মিরপুর ১০', 'Rahim Store · Mirpur 10'), s(bn, 'সব সবজিতে ১০% ছাড়', '10% off all vegetables'),
          code: 'RAHIM10', until: s(bn, 'শেষ ৩১ জানু', 'Ends 31 Jan'),
          src: s(bn, 'দোকানের নিজের অফার · যাচাই ২৬ ডিসে', "Shop's own offer · checked 26 Dec")),
      _offerCard(c, bn, s(bn, 'একটি ফোন-দোকান', 'A phone shop'), s(bn, 'চার্জার কিনলে কেবল ফ্রি', 'Free cable with a charger'),
          until: s(bn, 'শেষ ১০ জানু', 'Ends 10 Jan'), src: s(bn, 'ব্র্যান্ডের ঘোষণা · যাচাই ২৪ ডিসে', 'Brand notice · checked 24 Dec')),
      _note(c, Icons.near_me_rounded,
          s(bn, 'কাছের অফার শুধু অ্যাপ খোলা থাকলে দেখায় (মোটা এলাকা, সঠিক ঠিকানা নয়)। দিনে সর্বোচ্চ ২টি নোটিফিকেশন।',
              'Nearby offers show only while the app is open (rough area, never your exact address). At most 2 notifications a day.')),
    ]));

Widget offerShopPost(BuildContext c, bool bn) => _page(c, bn,
        title: s(bn, 'দোকানের অফার দিন', 'Post a shop offer'),
        children: [
          _field(c, s(bn, 'অফার', 'Offer'), s(bn, 'সব সবজিতে ১০% ছাড়', '10% off all vegetables')),
          _field(c, s(bn, 'কুপন কোড (ঐচ্ছিক)', 'Coupon code (optional)'), 'RAHIM10'),
          _field(c, s(bn, 'শেষ তারিখ', 'Ends on'), s(bn, '৩১ জানুয়ারি ২০২৭', '31 January 2027'), icon: Icons.event_rounded),
          _field(c, s(bn, 'বিভাগ', 'Category'), s(bn, 'বাজার ও মুদি', 'Groceries')),
          _group(c, [
            _toggleRow(c, s(bn, 'বুস্ট — বেশি মানুষকে দেখান', 'Boost — show to more people'),
                s(bn, '৭ দিন · Business ক্রেডিট থেকে (দাম আপনার প্ল্যানে লেখা)', '7 days · from Business credits (price shown in your plan)'), false),
          ]),
          _gap(Gap.sm),
          _note(c, Icons.verified_user_rounded,
              s(bn, 'শুধু যাচাই-করা দোকান অফার দিতে পারে। ভুয়া বা মেয়াদ-পেরোনো অফার নিজে থেকে সরে যায়।',
                  'Only verified shops can post. Fake or expired offers are removed automatically.'),
              tone: 'ok'),
        ],
        bottom: DsButton(label: s(bn, 'অফার প্রকাশ করুন', 'Publish offer'), onPressed: () {}, expand: true));

// ---------------------------------------------------------- 81 AI sales setup

Widget salesSetup(BuildContext c, bool bn) => _baRow(
    c,
    bn,
    _page(c, bn, title: s(bn, 'AI সেলস সেটিংস', 'AI sales settings'), children: [
      _group(c, [
        _row(c, s(bn, 'পণ্যের তালিকা', 'Products'), sub: s(bn, '১২টি পণ্য', '12 products'), leading: _bubble(c, Icons.inventory_2_rounded, size: 36)),
        _row(c, s(bn, 'ডেলিভারি চার্জ', 'Delivery charge'), sub: s(bn, 'দেওয়া হয়নি', 'Not set'), leading: _bubble(c, Icons.local_shipping_rounded, size: 36)),
        _row(c, s(bn, 'প্রশ্ন-উত্তর (FAQ)', 'Questions (FAQ)'), sub: s(bn, '৪টি', '4'), leading: _bubble(c, Icons.quiz_rounded, size: 36)),
      ]),
      _gap(Gap.sm),
      _note(c, Icons.info_outline_rounded,
          s(bn, 'দোকানের ঠিকানার আলাদা ঘর নেই — AI FAQ থেকে আন্দাজ করে।', 'No separate shop-address field — the AI guesses from the FAQ.'),
          tone: 'warn'),
    ]),
    _page(c, bn, title: s(bn, '৫ মিনিটে দোকান সেটআপ', '5-minute shop setup'), children: [
      LinearProgressIndicator(value: 0.6, borderRadius: BorderRadius.circular(4)),
      _gap(Gap.xs),
      _body(c, s(bn, 'প্রশ্ন ৩/৫', 'Question 3 of 5'), muted: true, small: true),
      _gap(Gap.sm),
      _note(c, Icons.smart_toy_rounded,
          s(bn, 'ঢাকার ভেতরে আর বাইরে ডেলিভারি চার্জ কত? জানা না থাকলে "পরে" লিখুন — তখন ক্রেতাকে বলব "দোকান নিশ্চিত করে জানাবে", কখনো ৳০ নয়।',
              'What is your delivery charge inside and outside Dhaka? Not sure? Write "later" — then buyers hear "the shop will confirm", never ৳0.')),
      _gap(Gap.sm),
      _field(c, s(bn, 'ঢাকার ভেতরে', 'Inside Dhaka'), s(bn, '৳৬০', '৳60')),
      _field(c, s(bn, 'ঢাকার বাইরে', 'Outside Dhaka'), s(bn, '৳১২০', '৳120')),
      _group(c, [
        _row(c, s(bn, 'দোকানের ঠিকানা', 'Shop address'), sub: s(bn, 'বাড়ি ১২, রোড ৩, মিরপুর ১০ ✓', 'House 12, Road 3, Mirpur 10 ✓'), leading: _bubble(c, Icons.storefront_rounded, size: 36)),
        _row(c, s(bn, 'বাকি', 'Next'), sub: s(bn, 'খোলার সময় · পেমেন্ট (বিকাশ/নগদ/COD) · ফেরত-নীতি', 'Opening hours · payment (bKash/Nagad/COD) · returns'), leading: _bubble(c, Icons.pending_actions_rounded, size: 36)),
      ]),
      _gap(Gap.sm),
      _body(c, s(bn, 'প্রতিটি উত্তর আপনি দেখে "সেভ" চাপলে তবেই কাজে লাগে।', 'Each answer is used only after you review it and tap "Save".'), muted: true, small: true),
    ]));

// ---------------------------------------------------------- 82 PS suggestions

Widget _phoneNotif(BuildContext c, bool bn, {required String app, required String title, required String text, List<String> actions = const []}) {
  final t = DsTokens.of(c);
  return DsCard(
    padding: const EdgeInsets.all(Gap.md),
    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Row(children: [
        Icon(Icons.assistant_rounded, size: 16, color: t.primaryInk),
        const SizedBox(width: 6),
        Expanded(child: Text(app, style: Theme.of(c).textTheme.labelMedium?.copyWith(color: t.muted))),
      ]),
      _gap(Gap.xs),
      _title(c, title),
      _body(c, text),
      if (actions.isNotEmpty) ...[
        _gap(Gap.sm),
        Wrap(spacing: Gap.sm, runSpacing: Gap.xs, children: [
          for (var i = 0; i < actions.length; i++)
            i == 0
                ? DsButton(label: actions[i], onPressed: () {})
                : DsButton.secondary(label: actions[i], onPressed: () {}),
        ]),
      ],
    ]),
  );
}

Widget psSuggest(BuildContext c, bool bn) => _baRow(
    c,
    bn,
    _page(c, bn, title: s(bn, 'পিএস — আজ', 'PS — today'), children: [
      _note(c, Icons.content_paste_rounded,
          s(bn, 'মেসেজ থেকে কাজ তুলতে এখন লেখা কপি করে এখানে পেস্ট করতে হয়।', 'To turn a message into a task you copy the text and paste it here.')),
      _gap(Gap.sm),
      _field(c, s(bn, 'মেসেজ পেস্ট করুন', 'Paste a message'), s(bn, 'শুক্রবার বিকেল ৩টায় অফিসে মিটিং', 'Meeting at the office Friday 3 pm')),
      DsButton.secondary(label: s(bn, 'তারিখ খুঁজুন', 'Find the date'), onPressed: () {}),
    ]),
    _page(c, bn, title: s(bn, 'পিএস প্রস্তাব', 'PS suggestions'), children: [
      _phoneNotif(c, bn,
          app: s(bn, 'Assisto পিএস · এই ফোনেই পড়া', 'Assisto PS · read on this phone only'),
          title: s(bn, 'শুক্রবার ৩:০০ — অফিসে মিটিং', 'Friday 3:00 pm — office meeting'),
          text: s(bn, 'রাশেদের মেসেজে পাওয়া। রিমাইন্ডার দেব?', "Found in Rashed's message. Add a reminder?"),
          actions: [s(bn, 'হ্যাঁ, যোগ করুন', 'Yes, add'), s(bn, 'না', 'No')]),
      _gap(Gap.md),
      _group(c, [
        _toggleRow(c, s(bn, 'চ্যাট থেকে পিএস প্রস্তাব', 'PS suggestions from chats'),
            s(bn, 'শুধু যে অ্যাপগুলো আপনি বেছেছেন; ডিফল্ট বন্ধ', 'Only the apps you pick; off by default'), true),
        _row(c, s(bn, 'কোন অ্যাপ', 'Which apps'), sub: s(bn, '২টি চ্যাট অ্যাপ বাছা', '2 chat apps picked'), trailing: const Icon(Icons.chevron_right_rounded)),
      ]),
      _gap(Gap.sm),
      _note(c, Icons.lock_rounded,
          s(bn, 'মেসেজের লেখা কখনো সার্ভারে যায় না। ব্যাংক, OTP, টাকা-পাঠানো ও SOS মেসেজ কখনো পড়া হয় না। আপনি "হ্যাঁ" না বললে কিছু সেভ হয় না।',
              'Message text never leaves the phone. Bank, OTP, money-transfer and SOS messages are never read. Nothing is saved until you say "Yes".'),
          tone: 'ok'),
    ]));

// ---------------------------------------------------------- 83 farmer feed/prices/listing

Widget farmerFeed(BuildContext c, bool bn) => _baRow(
    c,
    bn,
    _page(c, bn, title: s(bn, 'কৃষক মোড', 'Farmer mode'), children: [
      _group(c, [
        _row(c, s(bn, 'ফসলের ক্যালেন্ডার', 'Crop calendar'), leading: _bubble(c, Icons.grass_rounded, size: 36)),
        _row(c, s(bn, 'টিকার সময়', 'Vaccine schedule'), leading: _bubble(c, Icons.vaccines_rounded, size: 36)),
        _row(c, s(bn, 'বাজারদর (DAM সাইট খোলে)', 'Market prices (opens the DAM site)'), leading: _bubble(c, Icons.open_in_new_rounded, size: 36)),
      ]),
      _gap(Gap.sm),
      _body(c, s(bn, 'গবাদিপশুর খাবারের হিসাব নেই; দাম অ্যাপে দেখায় না।', 'No livestock feed calculator; prices are not shown in the app.'), muted: true, small: true),
    ]),
    _page(c, bn, title: s(bn, 'গবাদিপশুর খাবার', 'Livestock feed'), children: [
      Wrap(spacing: Gap.xs, runSpacing: Gap.xs, children: [
        _pill(c, s(bn, 'গরু (দুধেল)', 'Cow (milking)')),
        _pill(c, s(bn, 'ষাঁড়/মোটাতাজা', 'Bull/fattening'), tone: 'muted'),
        _pill(c, s(bn, 'ছাগল', 'Goat'), tone: 'muted'),
      ]),
      _gap(Gap.sm),
      Row(children: [
        Expanded(child: _field(c, s(bn, 'ওজন (কেজি)', 'Weight (kg)'), s(bn, '৩০০', '300'))),
        const SizedBox(width: Gap.sm),
        Expanded(child: _field(c, s(bn, 'দুধ/দিন (লি.)', 'Milk/day (L)'), s(bn, '৮', '8'))),
      ]),
      DsCard(
        padding: const EdgeInsets.all(Gap.md),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          _title(c, s(bn, 'দিনে আনুমানিক', 'About per day')),
          _gap(Gap.xs),
          _body(c, s(bn, 'কাঁচা ঘাস: [নির্দেশিকা থেকে] কেজি', 'Green grass: [from guideline] kg')),
          _body(c, s(bn, 'খড়: [নির্দেশিকা থেকে] কেজি', 'Straw: [from guideline] kg')),
          _body(c, s(bn, 'দানাদার মিশ্রণ: [নির্দেশিকা থেকে] কেজি', 'Concentrate mix: [from guideline] kg')),
          _gap(Gap.xs),
          _body(c, s(bn, 'সূত্র: প্রাণিসম্পদ অধিদপ্তরের প্রকাশিত নির্দেশিকা · তারিখসহ', 'Source: Department of Livestock Services guideline · with date'), muted: true, small: true),
        ]),
      ),
      _gap(Gap.sm),
      _group(c, [
        _row(c, s(bn, 'আজকের বাজারদর', "Today's market prices"), sub: s(bn, 'মোটা চাল, আলু, পেঁয়াজ… · সূত্র ও তারিখসহ', 'Coarse rice, potato, onion… · with source and date'), leading: _bubble(c, Icons.price_change_rounded, size: 36)),
        _row(c, s(bn, 'কৃষক ও পশুর তালিকা', 'Farmers & animals list'), sub: s(bn, 'যোগাযোগ শুধু অনুরোধে — নম্বর সরাসরি দেখায় না', 'Contact by request only — numbers never shown directly'), leading: _bubble(c, Icons.groups_rounded, size: 36)),
      ]),
      _gap(Gap.sm),
      _note(c, Icons.medical_services_rounded,
          s(bn, 'এটি সাধারণ হিসাব। অসুস্থ বা গর্ভবতী পশুর জন্য উপজেলা প্রাণিসম্পদ কর্মকর্তার সাথে কথা বলুন।',
              'This is a general estimate. For a sick or pregnant animal, talk to the upazila livestock officer.'),
          tone: 'warn'),
    ]));

// ---------------------------------------------------------- 84 vehicle safe sale

Widget vehicleSell(BuildContext c, bool bn) => _baRow(
    c,
    bn,
    _page(c, bn, title: s(bn, 'আমার গাড়ি', 'My vehicles'), children: [
      _group(c, [
        _row(c, s(bn, 'ঢাকা মেট্রো গ-১২৩৪', 'Dhaka Metro Ga-1234'), sub: s(bn, 'ট্র্যাকার চালু · শেষ দেখা ২ মিনিট আগে', 'Tracker on · last seen 2 min ago'), leading: _bubble(c, Icons.directions_car_rounded, size: 36)),
      ]),
      _gap(Gap.sm),
      _note(c, Icons.info_outline_rounded,
          s(bn, 'গাড়ি বিক্রি করলে ট্র্যাকার নতুন মালিককে দেওয়ার কোনো ধাপ নেই — পুরোনো মালিকের অ্যাকাউন্টেই থেকে যায়।',
              "Selling a vehicle has no step to hand the tracker to the new owner — it stays in the old owner's account."),
          tone: 'warn'),
    ]),
    _page(c, bn, title: s(bn, 'গাড়ি নিরাপদে বিক্রি', 'Sell vehicle safely'), children: [
      Center(
        child: Container(
          width: 148,
          height: 148,
          decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(DsRadius.card), border: Border.all(color: DsTokens.of(c).border)),
          child: const Icon(Icons.qr_code_2_rounded, size: 132, color: Colors.black),
        ),
      ),
      _gap(Gap.sm),
      Center(child: Text('K7P-4QX', style: Theme.of(c).textTheme.headlineSmall?.copyWith(color: DsTokens.of(c).text, fontWeight: FontWeight.w700, letterSpacing: 2))),
      Center(child: _body(c, s(bn, 'ক্রেতা Assisto-তে এই কোড দেবেন · ২৪ ঘণ্টা বৈধ', 'The buyer enters this code in Assisto · valid 24 hours'), muted: true, small: true)),
      _gap(Gap.md),
      _group(c, [
        _row(c, s(bn, 'ক্রেতা পাবেন', 'The buyer gets'), sub: s(bn, 'গাড়ি, ট্র্যাকার, লাইভ লোকেশন — আজ থেকে', 'Vehicle, tracker, live location — from today'), leading: _bubble(c, Icons.check_rounded, size: 32)),
        _row(c, s(bn, 'ক্রেতা পাবেন না', 'The buyer does not get'), sub: s(bn, 'আপনার আগের যাত্রা, ড্রাইভার, রিপোর্ট', 'Your past trips, drivers, reports'), leading: _bubble(c, Icons.block_rounded, size: 32)),
        _row(c, s(bn, 'ইঞ্জিন-বন্ধ ক্ষমতা', 'Engine cut-off'), sub: s(bn, 'ক্রেতার কাছে আবার যাচাইয়ের পর চালু', 'Turned on again only after the buyer re-verifies'), leading: _bubble(c, Icons.power_settings_new_rounded, size: 32)),
      ]),
      _gap(Gap.sm),
      _note(c, Icons.shield_rounded,
          s(bn, 'চুরির রিপোর্ট খোলা থাকলে বা গত ৭ দিনে চুরির সংকেত থাকলে হস্তান্তর আটকে থাকবে।',
              'The transfer is blocked while a theft report is open or after a theft signal in the last 7 days.'),
          tone: 'ok'),
    ],
        bottom: DsButton(label: s(bn, 'কোড ক্রেতাকে দেখান', 'Show the code to the buyer'), icon: Icons.qr_code_rounded, onPressed: () {}, expand: true)));
