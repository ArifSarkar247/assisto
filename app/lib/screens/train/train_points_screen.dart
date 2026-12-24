import 'dart:async';

import 'package:flutter/material.dart';
import 'package:intl/intl.dart' show DateFormat;
import 'package:provider/provider.dart';

import '../../api.dart';
import '../../ds/ds.dart';
import '../../l10n/app_localizations.dart';
import '../../state.dart';
import '../../theme.dart';
import '../../train/train_api.dart';
import '../../widgets/app_sheet.dart' show withNavBarInset;
import '../../widgets/local_digits.dart';

/// mock-01 (owner mockup 01_train_points, row 41): "My rider points".
/// Points come ONLY from confirmed reports (server: core/train_points.py);
/// a refused report is listed with 0 and the reason. Points are never money;
/// whole blocks can be redeemed for AI credits at the owner's rate.
class TrainPointsScreen extends StatefulWidget {
  const TrainPointsScreen({super.key});

  @override
  State<TrainPointsScreen> createState() => _TrainPointsScreenState();
}

class _TrainPointsScreenState extends State<TrainPointsScreen> {
  ApiClient get _api => context.read<AppState>().api;
  Map<String, dynamic>? _v;
  bool _failed = false, _busy = false;

  @override
  void initState() {
    super.initState();
    unawaited(_load());
  }

  Future<void> _load() async {
    setState(() => _failed = false);
    try {
      final r = await _api.trainPointsMine();
      if (mounted) setState(() => _v = r);
    } catch (_) {
      if (mounted) setState(() => _failed = true);
    }
  }

  Future<void> _redeem() async {
    final t = AppLocalizations.of(context);
    setState(() => _busy = true);
    String msg;
    try {
      final r = await _api.trainPointsRedeem();
      msg = ld(context, t.mtpRedeemDone('${r['credits'] ?? 0}'));
      await _load();
    } on ApiException catch (e) {
      msg = e.message;
    } catch (_) {
      msg = t.trLoadFailed;
    }
    if (!mounted) return;
    setState(() => _busy = false);
    ScaffoldMessenger.of(context)
      ..clearSnackBars()
      ..showSnackBar(SnackBar(content: Text(msg)));
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final v = _v;
    return Scaffold(
      appBar: AppBar(title: Text(t.mtpTitle)),
      body: v == null
          ? Center(
              child: _failed
                  ? Padding(
                      padding: const EdgeInsets.all(Gap.lg),
                      child: Column(mainAxisSize: MainAxisSize.min, children: [
                        Text(t.trLoadFailed, textAlign: TextAlign.center, style: AType.bodyLarge),
                        const SizedBox(height: Gap.md),
                        DsButton(onPressed: _load, icon: Icons.refresh_rounded, label: t.trRetry),
                      ]),
                    )
                  : const CircularProgressIndicator())
          : RefreshIndicator(onRefresh: _load, child: _body(t, v)),
    );
  }

  Widget _body(AppLocalizations t, Map<String, dynamic> v) {
    final ds = DsTokens.of(context);
    final rate = Map<String, dynamic>.from(v['rate'] as Map? ?? const {});
    final rp = '${rate['points'] ?? 100}', rc = '${rate['credits'] ?? 10}';
    final can = v['can_redeem'] == true;
    final rows = [
      for (final r in (v['history'] as List? ?? const [])) Map<String, dynamic>.from(r as Map)
    ];
    return ListView(
      key: const ValueKey('mtp_list'),
      padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.xxl)),
      children: [
        DsHeroCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Container(
                width: 56,
                height: 56,
                decoration: BoxDecoration(
                  color: Brand.warning.withValues(alpha: ds.isDark ? 0.24 : 0.14),
                  borderRadius: BorderRadius.circular(DsRadius.card),
                ),
                child: const Icon(Icons.stars_rounded, color: Brand.warning, size: 32),
              ),
              const SizedBox(width: Gap.lg),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Semantics(
                    header: true,
                    child: Text(ld(context, t.mtpPoints('${v['points'] ?? 0}')),
                        key: const ValueKey('mtp_points'),
                        style: AType.headlineSmall.copyWith(fontWeight: FontWeight.w800, color: ds.text)),
                  ),
                  Text(ld(context, t.mtpMonth('${v['month'] ?? 0}')),
                      key: const ValueKey('mtp_month'),
                      style: AType.bodyLarge.copyWith(color: ds.muted)),
                ]),
              ),
            ]),
            const SizedBox(height: Gap.md),
            Text(t.mtpThanks, style: AType.bodyLarge.copyWith(color: ds.text)),
            const SizedBox(height: Gap.md),
            Text(ld(context, t.mtpRate(rp, rc)),
                key: const ValueKey('mtp_rate'), style: AType.bodyLarge.copyWith(color: ds.muted)),
            const SizedBox(height: Gap.sm),
            DsButton(
              buttonKey: const ValueKey('mtp_redeem'),
              expand: true,
              busy: _busy,
              icon: Icons.redeem_rounded,
              label: t.mtpRedeem,
              onPressed: can && !_busy ? _redeem : null,
            ),
            if (!can)
              Padding(
                padding: const EdgeInsets.only(top: Gap.xs),
                // owner 24 Dec: at most 50 AI credits a month from points
                child: Text(
                    ld(
                        context,
                        ((v['points'] as num?) ?? 0) >= (num.tryParse(rp) ?? 100) &&
                                ((v['month_left'] as num?) ?? 1 << 20) < (num.tryParse(rc) ?? 10)
                            ? t.mtpCapReached('${v['month_cap'] ?? 50}')
                            : t.mtpRedeemNeed(rp)),
                    key: const ValueKey('mtp_redeem_why'),
                    style: AType.bodySmall.copyWith(color: ds.muted)),
              ),
          ]),
        ),
        DsSectionHeader(t.mtpHowTitle),
        if (rows.isEmpty)
          DsCard(child: Text(t.mtpEmpty, key: const ValueKey('mtp_empty'), style: AType.bodyMedium))
        else
          DsSurface(
            padding: const EdgeInsets.symmetric(vertical: Gap.xs),
            child: Column(children: [
              for (var i = 0; i < rows.length; i++) ...[
                if (i > 0)
                  Divider(height: 1, indent: Gap.lg, endIndent: Gap.lg, color: ds.border.withValues(alpha: 0.6)),
                _row(t, rows[i]),
              ],
            ]),
          ),
        const SizedBox(height: Gap.lg),
        Container(
          key: const ValueKey('mtp_trust'),
          padding: const EdgeInsets.all(Gap.lg),
          decoration: BoxDecoration(
            color: ds.successBg,
            borderRadius: BorderRadius.circular(DsRadius.card),
          ),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Icon(Icons.verified_user_rounded, color: ds.successInk),
            const SizedBox(width: Gap.md),
            Expanded(child: Text(t.mtpTrust, style: AType.bodyLarge.copyWith(color: ds.successInk))),
          ]),
        ),
      ],
    );
  }

  Widget _row(AppLocalizations t, Map<String, dynamic> r) {
    final ds = DsTokens.of(context);
    final bn = Localizations.localeOf(context).languageCode == 'bn';
    final kind = '${r['kind'] ?? ''}';
    final pts = (r['points'] as num?)?.toInt() ?? 0;
    final train = trainPointsTrain(r, bn);
    final station = bn && '${r['st_bn'] ?? ''}'.isNotEmpty ? '${r['st_bn']}' : '${r['st_en'] ?? ''}';
    final date = trainPointsDate(context, '${r['at'] ?? ''}');
    final (String title, String sub, IconData icon, Color tint) = switch (kind) {
      'live_share' => (
          t.mtpLive(train),
          [date, trainPointsDuration(t, (r['min'] as num?)?.toInt() ?? 0)].where((s) => s.isNotEmpty).join(' · '),
          Icons.train_rounded,
          ds.primaryInk
        ),
      'checkin_match' => (
          t.mtpCheckin,
          [station, date].where((s) => s.isNotEmpty).join(' · '),
          Icons.where_to_vote_rounded,
          ds.successInk
        ),
      'text_match' => (
          t.mtpText,
          [trainPointsName(r, bn), date].where((s) => s.isNotEmpty).join(' · '),
          Icons.sms_rounded,
          Brand.info
        ),
      'checkin_far' => (t.mtpNotCounted, t.mtpNotCountedFar, Icons.remove_circle_rounded, ds.muted),
      'redeem' => (t.mtpRedeemRow('${(r['credits'] as num?)?.toInt() ?? 0}'), date, Icons.redeem_rounded, ds.primaryInk),
      _ => (t.mtpEarlier, date, Icons.stars_rounded, Brand.warning),
    };
    final (Color pillBg, Color pillFg) = pts > 0
        ? (ds.successBg, ds.successInk)
        : (pts < 0 ? (ds.cardHigh, ds.text) : (ds.cardAlt, ds.muted));
    return Padding(
      key: ValueKey('mtp_row_${r['id']}'),
      padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.md),
      child: Row(children: [
        Container(
          width: 48,
          height: 48,
          decoration: BoxDecoration(
            color: tint.withValues(alpha: ds.isDark ? 0.24 : 0.12),
            borderRadius: BorderRadius.circular(DsRadius.card),
          ),
          child: Icon(icon, color: tint),
        ),
        const SizedBox(width: Gap.md),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(ld(context, title), style: AType.titleMedium.copyWith(color: ds.text, fontWeight: FontWeight.w600)),
            if (sub.isNotEmpty) Text(ld(context, sub), style: AType.bodyMedium.copyWith(color: ds.muted)),
          ]),
        ),
        const SizedBox(width: Gap.sm),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.xs),
          decoration: BoxDecoration(color: pillBg, borderRadius: BorderRadius.circular(20)),
          child: Text(ld(context, pts > 0 ? '+$pts' : '$pts'),
              style: AType.labelLarge.copyWith(color: pillFg, fontWeight: FontWeight.w700)),
        ),
      ]),
    );
  }
}

/// "Rangpur Express 771" / its Bangla name (digits localised by the caller).
String trainPointsTrain(Map r, bool bn) {
  final name = trainPointsName(r, bn);
  final no = '${r['no'] ?? ''}';
  return [name, no].where((s) => s.isNotEmpty).join(' ');
}

String trainPointsName(Map r, bool bn) {
  final b = '${r['name_bn'] ?? ''}', e = '${r['name_en'] ?? ''}';
  return bn && b.isNotEmpty ? b : (e.isNotEmpty ? e : b);
}

/// "19 Dec" (Bangla month name + Bangla digits in Bangla) on Dhaka's calendar.
String trainPointsDate(BuildContext context, String iso) {
  final d = DateTime.tryParse(iso);
  if (d == null) return '';
  final l = d.toUtc().add(const Duration(hours: 6));
  final bn = Localizations.localeOf(context).languageCode == 'bn';
  return DateFormat(bn ? 'd MMMM' : 'd MMM', bn ? 'bn' : 'en').format(l);
}

String trainPointsDuration(AppLocalizations t, int minutes) {
  if (minutes <= 0) return '';
  final h = minutes ~/ 60, m = minutes % 60;
  return h > 0 ? t.mtpDurHm('$h', '$m') : t.mtpDurM('$m');
}
