import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api.dart';
import '../ds/ds.dart';
import '../famacct_api.dart';
import '../l10n/app_localizations.dart';
import '../l10n/fc_brain_bn.dart' show fcDayPartBn;
import '../state.dart';
import '../theme.dart' show Brand;
import 'money_digits.dart';
import 'skeleton.dart';

/// mock19 (owner mockup 19_family_ledger_history, board row 10): the SHARED
/// family ledger's "Ledger history" — who added, changed, deleted or paid
/// back what, and who put money into a goal, newest first, grouped by day
/// (Dhaka time). A deleted spend stays listed, struck through, with its
/// amount and who first wrote it; it is not counted in any total.
///
/// The server (GET /family/accounting/history) is the append-only audit and
/// answers only members of that family (404 for anyone else, including
/// someone who left). Every name comes as THIS user sees that person (their
/// own My Circle nickname first); 'self' reads as "You".
class FamLedgerHistoryPage extends StatefulWidget {
  final int familyId;

  /// Shown until the server's own family name arrives.
  final String familyName;
  const FamLedgerHistoryPage({super.key, required this.familyId, this.familyName = ''});

  @override
  State<FamLedgerHistoryPage> createState() => _FamLedgerHistoryPageState();
}

class _FamLedgerHistoryPageState extends State<FamLedgerHistoryPage> {
  bool _loading = true;
  bool _failed = false;
  List<Map<String, dynamic>> _events = const [];
  String _family = '';

  @override
  void initState() {
    super.initState();
    _family = widget.familyName;
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _failed = false;
      if (_events.isEmpty) _loading = true;
    });
    try {
      final r = await context.read<AppState>().api.famAcctHistory(widget.familyId);
      if (!mounted) return;
      setState(() {
        _events = [
          for (final e in (r['events'] as List? ?? const []))
            if (e is Map) e.cast<String, dynamic>(),
        ];
        final n = '${(r['family'] as Map?)?['name'] ?? ''}';
        if (n.isNotEmpty) _family = n;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _failed = true;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    syncMoneyDigits(context);
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    Widget body;
    if (_loading) {
      body = const SkeletonList();
    } else if (_failed && _events.isEmpty) {
      body = StateMessage(
        icon: Icons.cloud_off_rounded,
        title: t.msgLoadFailed,
        action: FilledButton.icon(
          key: const ValueKey('fah-retry'),
          onPressed: _load,
          icon: const Icon(Icons.refresh_rounded),
          label: Text(t.retry),
        ),
      );
    } else {
      final days = _byDay();
      body = RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          key: const ValueKey('fah-list'),
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xl),
          children: [
            _note(
              Icons.groups_rounded,
              t.faHistoryIntro(_family.isEmpty ? t.faTitle : _family),
              ds.primarySoft,
              ds.text,
              ds.primary,
              key: const ValueKey('fah-intro'),
            ),
            if (_events.isEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: Gap.lg),
                child: DsCard(
                  key: const ValueKey('fah-empty'),
                  child: Column(
                    children: [
                      DsIllustration(icon: Icons.history_rounded, color: ds.primary),
                      const SizedBox(height: Gap.md),
                      Text(
                        t.faHistEmpty,
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.titleMedium
                            ?.copyWith(fontWeight: FontWeight.w700, color: ds.text),
                      ),
                      const SizedBox(height: Gap.sm),
                      Text(
                        t.faHistEmptySub,
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.bodyMedium
                            ?.copyWith(color: ds.muted, height: 1.4),
                      ),
                    ],
                  ),
                ),
              ),
            for (final d in days) ...[
              Padding(
                padding: const EdgeInsets.only(top: Gap.xl, bottom: Gap.sm),
                child: Semantics(
                  header: true,
                  child: Text(
                    d.label,
                    style: Theme.of(context).textTheme.titleMedium
                        ?.copyWith(fontWeight: FontWeight.w800, color: ds.text),
                  ),
                ),
              ),
              DsGroup(margin: EdgeInsets.zero, children: [for (final e in d.events) _row(e)]),
            ],
            const SizedBox(height: Gap.xl),
            _note(
              Icons.lock_rounded,
              t.faHistoryPrivacy,
              ds.successBg,
              ds.successInk,
              ds.successInk,
              key: const ValueKey('fah-privacy'),
            ),
          ],
        ),
      );
    }
    return Scaffold(
      appBar: AppBar(
        title: Text(t.faHistory),
        actions: [
          IconButton(tooltip: t.refresh, onPressed: _load, icon: const Icon(Icons.sync_rounded)),
        ],
      ),
      body: SafeArea(top: false, child: body),
    );
  }

  Widget _note(IconData icon, String text, Color bg, Color ink, Color iconColor, {Key? key}) {
    return DsSurface(
      key: key,
      flat: true,
      color: bg,
      padding: const EdgeInsets.all(Gap.lg),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.only(top: 2),
            child: Icon(icon, size: 22, color: iconColor),
          ),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Text(
              text,
              style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: ink, height: 1.45),
            ),
          ),
        ],
      ),
    );
  }

  // ------------------------------------------------------------- rows
  String _person(Object? ref, Object? name) {
    final t = AppLocalizations.of(context);
    if (ref == 'self') return t.faHistYou;
    final n = '${name ?? ''}'.trim();
    return n.isNotEmpty ? n : t.faFormerMember;
  }

  String _payer(Map<String, dynamic> e) {
    final t = AppLocalizations.of(context);
    if (e['payer'] == 'self') return t.medForSelf;
    final n = '${e['payer_name'] ?? ''}'.trim();
    return n.isNotEmpty ? n : t.faFormerMember;
  }

  String _item(Map<String, dynamic> e) {
    final n = '${e['note'] ?? ''}'.trim();
    return n.isNotEmpty ? n : AppLocalizations.of(context).faTabExpenses;
  }

  String _amt(Map<String, dynamic> e) =>
      FamAcctLocal.fmtPoisha((e['amount_poisha'] as num?)?.toInt() ?? 0);

  Widget _row(Map<String, dynamic> e) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final kind = '${e['kind'] ?? ''}';
    final by = _person(e['by'], e['by_name']);
    late String title;
    late String line;
    String? was;
    var struck = false;
    late IconData icon;
    var iconBg = ds.primarySoft;
    var iconInk = ds.primary;
    switch (kind) {
      case 'removed':
        title = t.faHistRemoved(by);
        line = t.faHistItemWritten(_item(e), _amt(e), _person(e['added_by'], e['added_by_name']));
        struck = true;
        icon = Icons.delete_outline_rounded;
        iconInk = Brand.warnInk(context);
        iconBg = iconInk.withValues(alpha: 0.14);
      case 'edited':
        title = t.faHistEdited(by);
        line = t.faHistItemPaid(_item(e), _amt(e), _payer(e));
        final b = (e['before'] as Map?)?.cast<String, dynamic>();
        if (b != null) was = t.faHistWas('${_item(b)} ${_amt(b)}');
        icon = Icons.edit_rounded;
      case 'settled':
        title = _person(e['from'], e['from_name']);
        line = e['to'] == 'self'
            ? t.faHistSettledToYou(_amt(e))
            : t.faHistSettledTo(_person(e['to'], e['to_name']), _amt(e));
        icon = Icons.handshake_rounded;
      case 'goal_gift':
        title = _person(e['member'], e['member_name']);
        line = t.faHistGoalGift('${e['goal_name'] ?? ''}', _amt(e));
        icon = Icons.savings_rounded;
      default: // added
        title = t.faHistAdded(by);
        line = t.faHistItemPaid(_item(e), _amt(e), _payer(e));
        icon = Icons.add_circle_outline_rounded;
    }
    final when = _time(e['at']);
    final muted = Theme.of(context).textTheme.bodyLarge?.copyWith(color: ds.muted, height: 1.4);
    return MergeSemantics(
      key: ValueKey('fah-${e['kind']}-${e['event_id'] ?? e['id']}'),
      child: Semantics(
        // a deleted spend: say it, strike-through alone is not read out
        hint: struck ? t.faHistNotCounted : null,
        child: Padding(
          padding: const EdgeInsets.all(Gap.lg),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  color: iconBg,
                  borderRadius: BorderRadius.circular(DsRadius.small),
                ),
                child: Icon(icon, color: iconInk, size: 24),
              ),
              const SizedBox(width: Gap.lg),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: Theme.of(context).textTheme.titleMedium
                          ?.copyWith(fontWeight: FontWeight.w700, color: ds.text),
                    ),
                    const SizedBox(height: Gap.xxs),
                    Text(
                      line,
                      style: struck
                          ? muted?.copyWith(
                              decoration: TextDecoration.lineThrough,
                              decorationColor: ds.muted,
                            )
                          : muted,
                    ),
                    if (was != null)
                      Text(
                        was,
                        style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: ds.muted),
                      ),
                    if (when.isNotEmpty) ...[
                      const SizedBox(height: Gap.xxs),
                      Text(
                        when,
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(color: ds.muted),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  // ------------------------------------------------------- day / time
  /// Server times are UTC; families read them on Dhaka's clock.
  static DateTime? _dhaka(Object? at) {
    final d = DateTime.tryParse('${at ?? ''}');
    return d?.toUtc().add(const Duration(hours: 6));
  }

  String _time(Object? at) {
    final d = _dhaka(at);
    if (d == null) return '';
    if (Localizations.localeOf(context).languageCode == 'bn') {
      final h12 = d.hour % 12 == 0 ? 12 : d.hour % 12;
      return '${fcDayPartBn(d.hour)} ${toBanglaDigits('$h12:${d.minute.toString().padLeft(2, '0')}')}';
    }
    return MaterialLocalizations.of(context)
        .formatTimeOfDay(TimeOfDay(hour: d.hour, minute: d.minute));
  }

  List<_Day> _byDay() {
    final t = AppLocalizations.of(context);
    final now = DateTime.now().toUtc().add(const Duration(hours: 6));
    final today = DateTime.utc(now.year, now.month, now.day);
    final out = <_Day>[];
    for (final e in _events) {
      final d = _dhaka(e['at']);
      final day = d == null ? null : DateTime.utc(d.year, d.month, d.day);
      final key = day?.toIso8601String() ?? '';
      if (out.isEmpty || out.last.key != key) {
        String label;
        if (day == null) {
          label = '';
        } else if (day == today) {
          label = t.faHistToday;
        } else if (day == today.subtract(const Duration(days: 1))) {
          label = t.faHistYesterday;
        } else {
          label = moneyDigitsFor(context, MaterialLocalizations.of(context).formatMediumDate(day));
        }
        out.add(_Day(key, label));
      }
      out.last.events.add(e);
    }
    return out;
  }
}

class _Day {
  final String key;
  final String label;
  final List<Map<String, dynamic>> events = [];
  _Day(this.key, this.label);
}
