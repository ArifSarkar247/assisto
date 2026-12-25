import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../../api.dart' show ApiException;
import '../../ds/ds.dart';
import '../../theme.dart' show Brand;
import '../../l10n/app_localizations.dart';
import '../../services/error_kind.dart' show honestFailText;
import '../../state.dart';
import '../../widgets/app_sheet.dart';
import '../../widgets/bn_day_periods.dart' show appDateLocale;
import '../../widgets/local_counter.dart';
import '../../widgets/local_digits.dart';
import '../../widgets/skeleton.dart';
import 'job_find_screen.dart';

/// mock07 (owner mockup 07_job_alerts; board row 27, flag career_plus):
/// "Job alerts" — each saved Job Hunter search can tell the user when NEW
/// jobs appear. The server checks the searches switched ON (daily 09:00 or
/// Friday 09:00 Dhaka; core/career_alerts.py) against the approved sources
/// only and pushes each new job once. Shows per search: on/off, how often,
/// new today / when it was last checked; plus the deadline-reminder and
/// quiet-time switches. A push "job_alert" opens this screen. Zero Bangla
/// literals (all text via ARB).
class JobAlertsScreen extends StatefulWidget {
  const JobAlertsScreen({super.key});

  @override
  State<JobAlertsScreen> createState() => _JobAlertsScreenState();
}

class _JobAlertsScreenState extends State<JobAlertsScreen> {
  bool _loading = true, _failed = false;
  Object? _failCause;
  List<Map<String, dynamic>> _searches = [];
  Map<String, dynamic> _prefs = const {'deadline_remind': true, 'quiet': true};
  final Set<int> _busy = {};

  AppLocalizations get t => AppLocalizations.of(context);

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _failed = false;
    });
    try {
      final r = await context.read<AppState>().api.getJson('/career/alerts');
      _searches = [
        for (final s in (r['searches'] as List? ?? const []))
          if (s is Map) s.cast<String, dynamic>(),
      ];
      if (r['prefs'] is Map) _prefs = (r['prefs'] as Map).cast<String, dynamic>();
    } catch (e) {
      _failed = true;
      _failCause = e;
    }
    if (mounted) setState(() => _loading = false);
  }

  void _toast(String m) => ScaffoldMessenger.of(context)
    ..clearSnackBars()
    ..showSnackBar(SnackBar(content: Text(m)));

  String _err(Object e) =>
      e is ApiException && e.status == 400 && e.message.isNotEmpty ? e.message : honestFailText(t, e);

  Future<void> _toggle(Map<String, dynamic> s, bool on) async {
    final id = (s['id'] as num?)?.toInt();
    if (id == null || _busy.contains(id)) return;
    setState(() {
      _busy.add(id);
      s['alert'] = on;
    });
    try {
      final r = await context.read<AppState>().api.patchJson('/career/alerts/$id', {'alert': on});
      s
        ..clear()
        ..addAll(r);
      if (mounted) _toast(on ? t.mk07AlertOnToast : t.mk07AlertOffToast);
    } catch (e) {
      s['alert'] = !on;
      if (mounted) _toast(_err(e));
    }
    if (mounted) setState(() => _busy.remove(id));
  }

  Future<void> _setPref(String key, bool v) async {
    final before = Map<String, dynamic>.from(_prefs);
    setState(() => _prefs = {..._prefs, key: v});
    try {
      final r = await context.read<AppState>().api.postJson('/career/alerts/prefs', {key: v});
      if (mounted) setState(() => _prefs = r);
    } catch (e) {
      if (mounted) {
        setState(() => _prefs = before);
        _toast(_err(e));
      }
    }
  }

  Future<void> _add() async {
    final row = await showAppSheet<Map<String, dynamic>>(
      context: context,
      isScrollControlled: true,
      builder: (_) => const _NewAlertSheet(),
    );
    if (row == null || !mounted) return;
    setState(() => _searches = [..._searches, row]);
    _toast(t.mk07AlertOnToast);
  }

  Future<void> _manage(Map<String, dynamic> s) async {
    final id = (s['id'] as num?)?.toInt();
    if (id == null) return;
    final act = await showAppSheet<String>(
      context: context,
      builder: (c) => _ManageSheet(search: s, title: _title(s)),
    );
    if (act == null || !mounted) return;
    final api = context.read<AppState>().api;
    if (act == 'daily' || act == 'weekly') {
      try {
        final r = await api.patchJson('/career/alerts/$id', {'freq': act});
        if (mounted) {
          setState(
            () => s
              ..clear()
              ..addAll(r),
          );
        }
      } catch (e) {
        if (mounted) _toast(_err(e));
      }
    } else if (act == 'search') {
      await Navigator.of(context).push(
        MaterialPageRoute(
          builder: (_) => JobFindScreen(initialQuery: '${s['q'] ?? ''}', initialLocation: '${s['loc'] ?? ''}'),
        ),
      );
    } else if (act == 'delete') {
      try {
        await api.deleteItem('career/searches', id);
        if (mounted) setState(() => _searches = _searches.where((x) => x['id'] != s['id']).toList());
      } catch (e) {
        if (mounted) _toast(_err(e));
      }
    }
  }

  String _title(Map<String, dynamic> s) {
    final loc = '${s['loc'] ?? ''}'.trim();
    return '${s['q'] ?? ''} · ${loc.isEmpty ? t.mk07AnyPlace : loc}';
  }

  String _when(String iso) {
    final d = DateTime.tryParse(iso)?.toLocal();
    if (d == null) return '';
    final loc = appDateLocale(context);
    final now = DateTime.now();
    final time = ld(context, DateFormat.jm(loc).format(d));
    if (d.year == now.year && d.month == now.month && d.day == now.day) return t.mk07Today(time);
    return ld(context, DateFormat('d MMMM', loc).format(d));
  }

  String _subtitle(Map<String, dynamic> s) {
    if (s['alert'] != true) return t.mk07Off;
    final freq = s['freq'] == 'weekly' ? t.mk07FreqWeekly : t.mk07FreqDaily;
    final n = (s['new_today'] as num?)?.toInt() ?? 0;
    final last = '${s['last_checked'] ?? ''}';
    final String status;
    if (n > 0) {
      status = t.mk07NewToday(ld(context, n));
    } else if (last.isEmpty) {
      status = t.mk07NotChecked;
    } else if (s['last_ok'] == false) {
      status = t.mk07SourceFailed;
    } else {
      status = t.mk07LastChecked(_when(last));
    }
    return '$freq · $status';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(t.mk07AlertsTitle)),
      body: _loading
          ? const SkeletonList()
          : _failed
          ? StateMessage(
              icon: Icons.cloud_off_rounded,
              title: honestFailText(t, _failCause),
              action: DsButton.secondary(onPressed: _load, icon: Icons.refresh_rounded, label: t.retry),
            )
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView(
                padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.xxl)),
                children: [
                  if (_searches.isNotEmpty) ...[
                    _Preview(search: _searches.firstWhere((s) => s['alert'] == true, orElse: () => _searches.first)),
                    const SizedBox(height: Gap.sm),
                    Text(t.mk07PreviewCaption, style: AType.bodySmall.copyWith(color: DsTokens.of(context).muted)),
                  ],
                  DsSectionHeader(t.mk07MySearches, action: t.mk07New, onAction: _add),
                  if (_searches.isEmpty)
                    DsEmptyState(
                      icon: Icons.notifications_active_outlined,
                      title: t.mk07Empty,
                      actionLabel: t.mk07AddTitle,
                      onAction: _add,
                      actionKey: const ValueKey('mk07-empty-add'),
                    )
                  else
                    DsSurface(
                      padding: EdgeInsets.zero,
                      child: Column(
                        children: [
                          for (var i = 0; i < _searches.length; i++) ...[
                            if (i > 0)
                              Divider(height: 1, indent: Gap.lg, endIndent: Gap.lg, color: DsTokens.of(context).border),
                            _searchRow(_searches[i]),
                          ],
                        ],
                      ),
                    ),
                  const SizedBox(height: Gap.lg),
                  DsSurface(
                    padding: EdgeInsets.zero,
                    child: Column(
                      children: [
                        _switchRow(
                          key: const ValueKey('mk07-deadline'),
                          title: t.mk07DeadlineRemind,
                          subtitle: t.mk07DeadlineRemindSub,
                          value: _prefs['deadline_remind'] != false,
                          onChanged: (v) => _setPref('deadline_remind', v),
                        ),
                        Divider(height: 1, indent: Gap.lg, endIndent: Gap.lg, color: DsTokens.of(context).border),
                        _switchRow(
                          key: const ValueKey('mk07-quiet'),
                          title: t.mk07Quiet,
                          subtitle: t.mk07QuietSub,
                          value: _prefs['quiet'] != false,
                          onChanged: (v) => _setPref('quiet', v),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: Gap.lg),
                  DsSurface(
                    flat: true,
                    color: DsTokens.of(context).cardHighest,
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Icon(Icons.verified_rounded, color: DsTokens.of(context).text),
                        const SizedBox(width: Gap.md),
                        Expanded(child: Text(t.mk07SourcesNote)),
                      ],
                    ),
                  ),
                ],
              ),
            ),
    );
  }

  Widget _searchRow(Map<String, dynamic> s) {
    final tk = DsTokens.of(context);
    final on = s['alert'] == true;
    final id = (s['id'] as num?)?.toInt() ?? 0;
    return InkWell(
      key: ValueKey('mk07-search-$id'),
      onTap: () => _manage(s),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.md),
        child: Row(
          children: [
            Container(
              width: 52,
              height: 52,
              decoration: BoxDecoration(
                color: on ? tk.primarySoft : tk.cardAlt,
                borderRadius: BorderRadius.circular(DsRadius.small),
              ),
              child: Icon(Icons.search_rounded, color: on ? tk.primary : tk.muted),
            ),
            const SizedBox(width: Gap.md),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    _title(s),
                    style: AType.bodyLarge.copyWith(color: tk.text, fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: Gap.xxs),
                  Text(_subtitle(s), style: AType.bodyMedium.copyWith(color: tk.muted)),
                ],
              ),
            ),
            const SizedBox(width: Gap.sm),
            MergeSemantics(
              child: Semantics(
                label: _title(s),
                child: Switch(
                  key: ValueKey('mk07-switch-$id'),
                  value: on,
                  onChanged: _busy.contains(id) ? null : (v) => _toggle(s, v),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _switchRow({
    required Key key,
    required String title,
    required String subtitle,
    required bool value,
    required ValueChanged<bool> onChanged,
  }) {
    final tk = DsTokens.of(context);
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.md),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: AType.bodyLarge.copyWith(color: tk.text, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: Gap.xxs),
                Text(subtitle, style: AType.bodyMedium.copyWith(color: tk.muted)),
              ],
            ),
          ),
          const SizedBox(width: Gap.sm),
          MergeSemantics(
            child: Semantics(
              label: title,
              child: Switch(key: key, value: value, onChanged: onChanged),
            ),
          ),
        ],
      ),
    );
  }
}

/// "This is how the notification will look": the push the server sends for
/// this search (count = its real last count, else an example of 3).
class _Preview extends StatelessWidget {
  const _Preview({required this.search});
  final Map<String, dynamic> search;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final tk = DsTokens.of(context);
    final n = (search['last_new'] as num?)?.toInt() ?? 0;
    final loc = '${search['loc'] ?? ''}'.trim();
    var title = t.mk07NewJobsTitle(ld(context, n > 0 ? n : 3), '${search['q'] ?? ''}');
    if (loc.isNotEmpty) title = '$title, $loc';
    final close = DateTime.now().add(const Duration(days: 7));
    final date = ld(context, DateFormat('d MMMM', appDateLocale(context)).format(close));
    return DsSurface(
      key: const ValueKey('mk07-preview'),
      flat: true,
      color: tk.cardAlt,
      borderColor: tk.border,
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(borderRadius: BorderRadius.circular(DsRadius.small), gradient: Brand.gradient),
            child: const Icon(Icons.work_rounded, color: Colors.white, size: 24),
          ),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Assisto · ${t.mk07PreviewTime}', style: AType.bodySmall.copyWith(color: tk.muted)),
                const SizedBox(height: Gap.xxs),
                Text(
                  title,
                  style: AType.bodyLarge.copyWith(color: tk.text, fontWeight: FontWeight.w700),
                ),
                Text(t.mk07PreviewBody(date), style: AType.bodySmall.copyWith(color: tk.muted)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _ManageSheet extends StatelessWidget {
  const _ManageSheet({required this.search, required this.title});
  final Map<String, dynamic> search;
  final String title;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final weekly = search['freq'] == 'weekly';
    return AppSheetBody(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: MainAxisSize.min,
        children: [
          DsSheetHeader(title),
          Text(t.mk07HowOften, style: Theme.of(context).textTheme.labelLarge),
          const SizedBox(height: Gap.sm),
          Wrap(
            spacing: Gap.sm,
            runSpacing: Gap.sm,
            children: [
              ChoiceChip(
                key: const ValueKey('mk07-freq-daily'),
                label: Text(t.mk07FreqDaily),
                selected: !weekly,
                onSelected: (_) => Navigator.pop(context, 'daily'),
              ),
              ChoiceChip(
                key: const ValueKey('mk07-freq-weekly'),
                label: Text(t.mk07FreqWeekly),
                selected: weekly,
                onSelected: (_) => Navigator.pop(context, 'weekly'),
              ),
            ],
          ),
          const SizedBox(height: Gap.lg),
          Wrap(
            spacing: Gap.sm,
            runSpacing: Gap.sm,
            children: [
              DsButton.secondary(
                onPressed: () => Navigator.pop(context, 'search'),
                icon: Icons.search_rounded,
                label: t.mk07SearchNow,
              ),
              DsButton.danger(
                onPressed: () => Navigator.pop(context, 'delete'),
                icon: Icons.delete_outline_rounded,
                label: t.crrJobsDeleteSearch,
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _NewAlertSheet extends StatefulWidget {
  const _NewAlertSheet();

  @override
  State<_NewAlertSheet> createState() => _NewAlertSheetState();
}

class _NewAlertSheetState extends State<_NewAlertSheet> {
  final _q = TextEditingController();
  final _loc = TextEditingController();
  String _freq = 'daily';
  bool _saving = false;
  String? _error;

  @override
  void dispose() {
    _q.dispose();
    _loc.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final t = AppLocalizations.of(context);
    if (_q.text.trim().isEmpty) {
      setState(() => _error = t.crrJobsQueryNeeded);
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      final r = await context.read<AppState>().api.postJson('/career/alerts', {
        'q': _q.text.trim(),
        'loc': _loc.text.trim(),
        'freq': _freq,
      });
      if (mounted) Navigator.pop(context, r);
      return;
    } catch (e) {
      if (mounted) {
        setState(
          () =>
              _error = e is ApiException && e.status == 400 && e.message.isNotEmpty ? e.message : honestFailText(t, e),
        );
      }
    }
    if (mounted) setState(() => _saving = false);
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: AppSheetBody(
        primary: DsButton(
          key: const ValueKey('mk07-new-save'),
          onPressed: _saving ? null : _save,
          busy: _saving,
          icon: Icons.notifications_active_rounded,
          label: t.save,
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          mainAxisSize: MainAxisSize.min,
          children: [
            DsSheetHeader(t.mk07AddTitle),
            TextField(
              key: const ValueKey('mk07-new-q'),
              controller: _q,
              maxLength: 120,
              buildCounter: localCounter,
              decoration: InputDecoration(labelText: t.crrJobsQuery, prefixIcon: const Icon(Icons.search_rounded)),
            ),
            TextField(
              key: const ValueKey('mk07-new-loc'),
              controller: _loc,
              maxLength: 60,
              buildCounter: localCounter,
              decoration: InputDecoration(labelText: t.crrJobsLocation, prefixIcon: const Icon(Icons.place_outlined)),
            ),
            Text(t.mk07HowOften, style: Theme.of(context).textTheme.labelLarge),
            const SizedBox(height: Gap.sm),
            Wrap(
              spacing: Gap.sm,
              runSpacing: Gap.sm,
              children: [
                ChoiceChip(
                  label: Text(t.mk07FreqDaily),
                  selected: _freq == 'daily',
                  onSelected: (_) => setState(() => _freq = 'daily'),
                ),
                ChoiceChip(
                  label: Text(t.mk07FreqWeekly),
                  selected: _freq == 'weekly',
                  onSelected: (_) => setState(() => _freq = 'weekly'),
                ),
              ],
            ),
            if (_error != null) ...[
              const SizedBox(height: Gap.sm),
              Text(_error!, style: AType.bodyMedium.copyWith(color: Theme.of(context).colorScheme.error)),
            ],
          ],
        ),
      ),
    );
  }
}
