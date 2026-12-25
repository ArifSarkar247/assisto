// legacy (row 60) — the two digital-legacy pages the owner approved on 24 Dec
// (owner_actions/mockups/06_legacy_inactivity + 06_legacy_nominee_view):
//
//   LegacyRuleScreen   "If I stop responding": 30 / 60 / 90 days (default 60),
//                      the real ladder as days (from the server's waits), the
//                      2 trusted people, the nominees, Save, "I'm here".
//   LegacySharedScreen the nominee's page after a release: only the chosen
//                      parts, view only, every opening recorded server-side.
//
// Owner condition (24 Dec): push, email and in-app steps are free; SMS and
// call steps run only when the SMS gateway is set AND their cost is covered
// inside the one-time legacy price — the server says which (paid_steps) and
// this page shows the honest line when they are skipped.
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../api.dart' show ApiException;
import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import '../theme.dart' show AssistoTokens;
import '../widgets/bn_day_periods.dart' show appDateLocale;
import '../widgets/local_digits.dart';
import '../widgets/nominee_scope_picker.dart' show NomineeScope;
import 'legacy_source.dart';

const _ladder = {'push', 'sms_call', 'trusted', 'final_wait', 'released'};

enum LgNoteKind { info, ok }

class LgNote extends StatelessWidget {
  final IconData icon;
  final String text;
  final LgNoteKind kind;
  const LgNote(this.icon, this.text, {super.key, this.kind = LgNoteKind.info});
  @override
  Widget build(BuildContext context) {
    final a = AssistoTokens.of(context);
    final (bg, ink) =
        kind == LgNoteKind.ok ? (a.successContainer, a.onSuccessContainer) : (a.infoContainer, a.onInfoContainer);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(Gap.lg),
      decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(DsRadius.card)),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(icon, color: ink, size: 22),
        const SizedBox(width: Gap.md),
        Expanded(child: Text(text, style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: ink))),
      ]),
    );
  }
}

String _lgErr(AppLocalizations t, Object e) {
  final code = e is ApiException ? (e.reason ?? '') : '';
  return switch (code) {
    'nominee_required' || 'bad_nominees' => t.lgcErrNominee,
    'two_trusted_required' || 'bad_trusted' => t.lgcErrTwo,
    _ => t.lgcErrGeneric,
  };
}

// ================================================================ the rule
class LegacyRuleScreen extends StatefulWidget {
  final LegacySource source;

  /// Opens the nominee list to add one (default: pop back to it).
  final VoidCallback? onAddNominee;
  const LegacyRuleScreen({super.key, required this.source, this.onAddNominee});

  @override
  State<LegacyRuleScreen> createState() => _LegacyRuleScreenState();
}

class _LegacyRuleScreenState extends State<LegacyRuleScreen> {
  Map<String, dynamic>? _st;
  bool _loading = true, _failed = false, _saving = false;
  int _window = 60;
  List<Map<String, dynamic>> _trusted = const [];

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
      _apply(await widget.source.rule());
    } catch (_) {
      _failed = true;
    }
    if (mounted) setState(() => _loading = false);
  }

  void _apply(Map<String, dynamic> st) {
    _st = st;
    final w = (st['window_days'] as num?)?.toInt() ?? (st['window_default'] as num?)?.toInt() ?? 60;
    _window = w;
    _trusted = lgList(st['trusted']);
  }

  List<int> get _windows {
    final w = [for (final x in (_st?['windows'] as List? ?? const [30, 60, 90])) (x as num).toInt()];
    return w.isEmpty ? const [30, 60, 90] : w;
  }

  Future<void> _pickTrusted() async {
    final t = AppLocalizations.of(context);
    List<Map<String, dynamic>> people;
    try {
      people = await widget.source.circle();
    } catch (_) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.lgcLoadFail)));
      return;
    }
    if (!mounted) return;
    final chosen = <int>{for (final p in _trusted) (p['id'] as num).toInt()};
    final out = await showAppSheet<List<Map<String, dynamic>>>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(builder: (ctx, set) {
        final tx = Theme.of(ctx).textTheme;
        return SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(Gap.lg),
            child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Text(t.lgcPickTitle, style: tx.titleLarge),
              const SizedBox(height: Gap.xs),
              Text(t.lgcPickCount(ld(ctx, chosen.length)), style: tx.bodyMedium),
              const SizedBox(height: Gap.sm),
              if (people.isEmpty)
                Padding(padding: const EdgeInsets.symmetric(vertical: Gap.lg), child: Text(t.lgcPickNone))
              else
                Flexible(
                  child: ListView(shrinkWrap: true, children: [
                    for (final p in people)
                      CheckboxListTile(
                        key: ValueKey('lgc-person-${p['user_id']}'),
                        value: chosen.contains(p['user_id']),
                        title: Text((p['name'] ?? '').toString()),
                        onChanged: (v) => set(() {
                          final id = (p['user_id'] as num).toInt();
                          if (v == true) {
                            if (chosen.length < 2) chosen.add(id);
                          } else {
                            chosen.remove(id);
                          }
                        }),
                      ),
                  ]),
                ),
              const SizedBox(height: Gap.md),
              DsButton(
                key: const ValueKey('lgc-pick-done'),
                label: t.lgcDone,
                expand: true,
                onPressed: () => Navigator.of(ctx).pop([
                  for (final p in people)
                    if (chosen.contains(p['user_id'])) {'id': p['user_id'], 'name': p['name']},
                ]),
              ),
            ]),
          ),
        );
      }),
    );
    if (out != null && mounted) setState(() => _trusted = out);
  }

  Future<void> _save({bool on = true}) async {
    final t = AppLocalizations.of(context);
    final msg = ScaffoldMessenger.of(context);
    final noms = [for (final n in lgList(_st?['nominees'])) (n['id'] as num).toInt()];
    if (on && noms.isEmpty) {
      (msg..hideCurrentSnackBar()).showSnackBar(SnackBar(content: Text(t.lgcErrNominee)));
      return;
    }
    if (on && _trusted.length != 2) {
      (msg..hideCurrentSnackBar()).showSnackBar(SnackBar(content: Text(t.lgcErrTwo)));
      return;
    }
    setState(() => _saving = true);
    try {
      final st = await widget.source.save({
        'enabled': on,
        'window_days': _window,
        'nominee_ids': noms,
        'trusted_user_ids': [for (final p in _trusted) (p['id'] as num).toInt()],
      });
      if (!mounted) return;
      setState(() => _apply(st));
      (msg..hideCurrentSnackBar()).showSnackBar(SnackBar(content: Text(on ? t.lgcSaved : t.lgcTurnedOff)));
    } catch (e) {
      (msg..hideCurrentSnackBar()).showSnackBar(SnackBar(content: Text(_lgErr(t, e))));
    }
    if (mounted) setState(() => _saving = false);
  }

  Future<void> _imHere() async {
    final t = AppLocalizations.of(context);
    final msg = ScaffoldMessenger.of(context);
    setState(() => _saving = true);
    try {
      final st = await widget.source.imHere();
      if (mounted) setState(() => _apply(st));
      (msg..hideCurrentSnackBar()).showSnackBar(SnackBar(content: Text(t.lgcStopped)));
    } catch (_) {
      (msg..hideCurrentSnackBar()).showSnackBar(SnackBar(content: Text(t.lgcErrGeneric)));
    }
    if (mounted) setState(() => _saving = false);
  }

  /// The SMS step's honest line (owner condition 24 Dec).
  (String, bool) _smsLine(AppLocalizations t) {
    final ps = lgMap(_st?['paid_steps']);
    final sms = lgMap(ps['sms']), call = lgMap(ps['call']);
    if (sms['on'] == true) return (call['on'] == true ? t.lgcStepSms : t.lgcStepSmsOnly, true);
    return (sms['why'] == 'sms_gateway_not_set' ? t.lgcStepSmsOffGateway : t.lgcStepSmsOffCost, false);
  }

  Widget _timeline(AppLocalizations t) {
    final ds = DsTokens.of(context);
    final a = AssistoTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final saved = (_st?['window_days'] as num?)?.toInt() ?? _window;
    final tl = lgList(_st?['timeline']);
    int day(String step, int fallback) {
      final x = tl.where((e) => e['step'] == step).firstOrNull;
      final d = (x?['day'] as num?)?.toInt();
      return d == null ? _window + fallback : d - saved + _window;
    }

    final wait = (tl.where((e) => e['step'] == 'final_wait').firstOrNull?['wait_days'] as num?)?.toInt() ?? 7;
    final (sms, smsOn) = _smsLine(t);
    final steps = [
      (day('push', 0), t.lgcStepPush, true, false),
      (day('sms_call', 3), sms, smsOn, false),
      (day('trusted', 6), t.lgcStepTrusted, true, false),
      (day('final_wait', 6), t.lgcStepFinal(ld(context, wait)), true, true),
    ];
    return DsCard(
      child: Column(children: [
        for (var i = 0; i < steps.length; i++)
          IntrinsicHeight(
            child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
              SizedBox(
                width: 24,
                child: Column(children: [
                  const SizedBox(height: 4),
                  Container(
                    width: 16,
                    height: 16,
                    decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: !steps[i].$3 ? ds.muted : (steps[i].$4 ? a.warning : ds.primary)),
                  ),
                  if (i < steps.length - 1)
                    Expanded(child: Container(width: 2, color: ds.primary.withValues(alpha: 0.25))),
                ]),
              ),
              const SizedBox(width: Gap.md),
              Expanded(
                child: Padding(
                  padding: EdgeInsets.only(bottom: i < steps.length - 1 ? Gap.lg : 0),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(t.lgcDay(ld(context, steps[i].$1)),
                        style: tx.titleMedium?.copyWith(color: ds.primaryInk, fontWeight: FontWeight.w700)),
                    Text(steps[i].$2,
                        key: ValueKey('lgc-step-$i'),
                        style: tx.bodyLarge?.copyWith(color: steps[i].$3 ? ds.text : ds.muted)),
                  ]),
                ),
              ),
            ]),
          ),
      ]),
    );
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final st = _st;
    final running = _ladder.contains(st?['state']);
    final noms = lgList(st?['nominees']);
    return Scaffold(
      appBar: AppBar(title: Text(t.lgcRuleTitle)),
      bottomNavigationBar: _loading || _failed
          ? null
          : SafeArea(
              top: false,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.lg),
                child: DsButton(
                    key: const ValueKey('lgc-save'),
                    label: t.lgcSave,
                    expand: true,
                    busy: _saving,
                    onPressed: () => _save()),
              ),
            ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _failed
              ? DsEmptyState(
                  icon: Icons.cloud_off_rounded,
                  title: t.lgcLoadFail,
                  actionLabel: t.lgcRetry,
                  onAction: _load,
                )
              : ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xl), children: [
                  if (running) ...[
                    DsHeroCard(
                      danger: true,
                      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        Text(t.lgcRunningTitle,
                            style: tx.titleLarge?.copyWith(color: ds.onDangerHero, fontWeight: FontWeight.w700)),
                        const SizedBox(height: Gap.xs),
                        Text(t.lgcRunningBody, style: tx.bodyLarge?.copyWith(color: ds.onDangerHeroSoft)),
                        const SizedBox(height: Gap.md),
                        DsButton.secondary(
                            key: const ValueKey('lgc-im-here'),
                            label: t.lgcImHere,
                            expand: true,
                            busy: _saving,
                            onPressed: _imHere),
                      ]),
                    ),
                    const SizedBox(height: Gap.lg),
                  ],
                  Text(t.lgcAsk, style: tx.bodyLarge?.copyWith(color: ds.text)),
                  const SizedBox(height: Gap.md),
                  Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
                    for (final w in _windows)
                      DsChip(
                        key: ValueKey('lgc-window-$w'),
                        label: t.lgcDays(ld(context, w)),
                        selected: w == _window,
                        onSelected: (_) => setState(() => _window = w),
                      ),
                  ]),
                  DsSectionHeader(t.lgcWhatFirst),
                  _timeline(t),
                  const SizedBox(height: Gap.lg),
                  DsCard(
                    child: Row(children: [
                      Expanded(
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          Text(t.lgcTwoPeople,
                              style: tx.titleMedium?.copyWith(color: ds.text, fontWeight: FontWeight.w700)),
                          const SizedBox(height: Gap.xxs),
                          Text(
                              _trusted.length == 2
                                  ? t.lgcTwoNames('${_trusted[0]['name']}', '${_trusted[1]['name']}')
                                  : t.lgcTwoPick,
                              style: tx.bodyLarge?.copyWith(color: ds.muted)),
                          const SizedBox(height: Gap.xxs),
                          Row(children: [
                            Icon(Icons.verified_user_rounded, size: 18, color: ds.primaryInk),
                            const SizedBox(width: Gap.xs),
                            Expanded(child: Text(t.lgcTwoAlways, style: tx.bodyMedium?.copyWith(color: ds.primaryInk))),
                          ]),
                        ]),
                      ),
                      const SizedBox(width: Gap.sm),
                      DsButton(
                          key: const ValueKey('lgc-choose'),
                          label: t.lgcChoose,
                          kind: DsButtonKind.ghost,
                          onPressed: _saving ? null : _pickTrusted),
                    ]),
                  ),
                  const SizedBox(height: Gap.md),
                  DsCard(
                    child: Row(children: [
                      Expanded(
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          Text(t.lgcNominees,
                              style: tx.titleMedium?.copyWith(color: ds.text, fontWeight: FontWeight.w700)),
                          const SizedBox(height: Gap.xxs),
                          Text(
                              noms.isEmpty
                                  ? t.lgcNoNominee
                                  : t.lgcNomineesSub(noms.map((n) => '${n['name']}').join(', ')),
                              style: tx.bodyLarge?.copyWith(color: ds.muted)),
                        ]),
                      ),
                      if (noms.isEmpty) ...[
                        const SizedBox(width: Gap.sm),
                        DsButton(
                            key: const ValueKey('lgc-add-nominee'),
                            label: t.lgcAddNominee,
                            kind: DsButtonKind.ghost,
                            onPressed: widget.onAddNominee ?? () => Navigator.of(context).maybePop()),
                      ],
                    ]),
                  ),
                  const SizedBox(height: Gap.lg),
                  LgNote(Icons.shield_rounded, t.lgcNeverSilent, kind: LgNoteKind.ok),
                  if (st?['enabled'] == true) ...[
                    const SizedBox(height: Gap.md),
                    Center(
                      child: DsButton(
                          key: const ValueKey('lgc-turn-off'),
                          label: t.lgcTurnOff,
                          kind: DsButtonKind.ghost,
                          onPressed: _saving ? null : () => _save(on: false)),
                    ),
                  ],
                ]),
    );
  }
}

// ============================================================ the nominee
class LegacySharedScreen extends StatefulWidget {
  final LegacySource source;
  const LegacySharedScreen({super.key, required this.source});

  @override
  State<LegacySharedScreen> createState() => _LegacySharedScreenState();
}

class _LegacySharedScreenState extends State<LegacySharedScreen> {
  List<Map<String, dynamic>>? _grants;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _failed = false);
    try {
      final g = await widget.source.shared();
      if (mounted) setState(() => _grants = g);
    } catch (_) {
      if (mounted) setState(() => _failed = true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final g = _grants;
    if (g != null && g.length == 1) return LegacyGrantScreen(source: widget.source, grant: g.first);
    return Scaffold(
      appBar: AppBar(title: Text(t.lgcSharedListTitle)),
      body: _failed
          ? DsEmptyState(icon: Icons.cloud_off_rounded, title: t.lgcLoadFail, actionLabel: t.lgcRetry, onAction: _load)
          : g == null
              ? const Center(child: CircularProgressIndicator())
              : g.isEmpty
                  ? DsEmptyState(icon: Icons.inbox_rounded, title: t.lgcNothingShared)
                  : ListView(padding: const EdgeInsets.all(Gap.lg), children: [
                      DsGroup(margin: EdgeInsets.zero, children: [
                        for (final x in g)
                          DsListRow(
                            key: ValueKey('lgc-grant-${x['id']}'),
                            leading: DsAvatar(name: '${x['owner_name']}'),
                            title: t.lgcSharedTitle('${x['owner_name']}'),
                            subtitle: t.lgcNamedYou,
                            trailing: const Icon(Icons.chevron_right_rounded),
                            onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
                                builder: (_) => LegacyGrantScreen(source: widget.source, grant: x))),
                          ),
                      ]),
                    ]),
    );
  }
}

/// One released grant: the mockup 06_legacy_nominee_view page.
class LegacyGrantScreen extends StatelessWidget {
  final LegacySource source;
  final Map<String, dynamic> grant;
  const LegacyGrantScreen({super.key, required this.source, required this.grant});

  static String sub(AppLocalizations t, String scope) => switch (scope) {
        'documents' => t.lgcSubDocuments,
        'accounts' => t.lgcSubAccounts,
        'insurance' => t.lgcSubInsurance,
        'wishes' => t.lgcSubWishes,
        _ => t.lgcSubEmergency,
      };

  Widget _box(BuildContext context, IconData icon, {bool muted = false}) {
    final ds = DsTokens.of(context);
    return Container(
      width: 44,
      height: 44,
      decoration: BoxDecoration(
          color: muted ? ds.cardAlt : ds.primarySoft, borderRadius: BorderRadius.circular(DsRadius.card)),
      child: Icon(icon, color: muted ? ds.muted : ds.primaryInk),
    );
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final name = '${grant['owner_name'] ?? ''}';
    final scopes = [for (final s in (grant['scopes'] as List? ?? const [])) '$s'];
    final open = [for (final s in NomineeScope.all) if (scopes.contains(s.key)) s];
    final closed = [for (final s in NomineeScope.all) if (!scopes.contains(s.key)) s];
    final at = DateTime.tryParse('${grant['released_at'] ?? ''}');
    final date = at == null ? '' : ld(context, DateFormat('d MMMM', appDateLocale(context)).format(at.toLocal()));
    final id = (grant['id'] as num?)?.toInt() ?? 0;
    return Scaffold(
      appBar: AppBar(title: Text(t.lgcSharedTitle(name))),
      body: ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xl), children: [
        DsHeroCard(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              DsAvatar(name: name, size: 52),
              const SizedBox(width: Gap.lg),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(name, style: tx.titleLarge?.copyWith(color: ds.text, fontWeight: FontWeight.w700)),
                  Text(t.lgcNamedYou, style: tx.bodyLarge?.copyWith(color: ds.muted)),
                ]),
              ),
            ]),
            if (date.isNotEmpty) ...[
              const SizedBox(height: Gap.md),
              Text(
                  t.lgcOpenedOn(date, ld(context, grant['wait_days'] ?? 7), ld(context, grant['confirmed_by'] ?? 2)),
                  style: tx.bodyLarge?.copyWith(color: ds.text)),
            ],
          ]),
        ),
        DsSectionHeader(t.lgcOpenedForYou),
        DsGroup(margin: EdgeInsets.zero, children: [
          for (final s in open)
            DsListRow(
              key: ValueKey('lgc-open-${s.key}'),
              leading: _box(context, s.icon),
              title: s.label(t),
              subtitle: sub(t, s.key),
              trailing: const Icon(Icons.chevron_right_rounded),
              onTap: () => _show(context, id, s),
            ),
        ]),
        DsSectionHeader(t.lgcNotOpened),
        DsGroup(margin: EdgeInsets.zero, children: [
          for (final s in closed)
            DsListRow(
              leading: _box(context, s.icon, muted: true),
              title: s.label(t),
              subtitle: t.lgcNotShared,
              trailing: Icon(Icons.lock_rounded, color: ds.muted),
            ),
          // never shareable at all (the server has no such scope)
          DsListRow(
              leading: _box(context, Icons.key_rounded, muted: true),
              title: t.lgcPasswords,
              subtitle: t.lgcNotShared,
              trailing: Icon(Icons.lock_rounded, color: ds.muted)),
          DsListRow(
              leading: _box(context, Icons.chat_rounded, muted: true),
              title: t.lgcChats,
              subtitle: t.lgcNotShared,
              trailing: Icon(Icons.lock_rounded, color: ds.muted)),
        ]),
        const SizedBox(height: Gap.lg),
        LgNote(Icons.visibility_rounded, t.lgcViewOnly),
      ]),
    );
  }

  void _show(BuildContext context, int id, NomineeScope s) {
    showAppSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => _ScopeSheet(source: source, grantId: id, scope: s),
    );
  }
}

class _ScopeSheet extends StatefulWidget {
  final LegacySource source;
  final int grantId;
  final NomineeScope scope;
  const _ScopeSheet({required this.source, required this.grantId, required this.scope});
  @override
  State<_ScopeSheet> createState() => _ScopeSheetState();
}

class _ScopeSheetState extends State<_ScopeSheet> {
  late final Future<Map<String, dynamic>> _f = widget.source.view(widget.grantId, widget.scope.key);

  List<(String, String)> _rows(AppLocalizations t, Object? data) {
    String s(Object? v) => v is List ? v.map((e) => e is Map ? e.values.join(' · ') : '$e').join('\n') : '${v ?? ''}';
    final m = lgMap(data);
    switch (widget.scope.key) {
      case 'emergency':
        return [
          (t.lgcBlood, s(m['blood_group'])),
          (t.lgcAllergies, s(m['allergies'])),
          (t.lgcMedicines, s(m['medicines'])),
          (t.lgcConditions, s(m['conditions'])),
          (t.lgcContacts, s(m['contacts'])),
        ].where((r) => r.$2.trim().isNotEmpty).toList();
      case 'documents':
        return [
          for (final d in lgList(data))
            ('${d['title'] ?? ''}',
                d['expiry_date'] == null ? '${d['type'] ?? ''}' : t.lgcExpires(ld(context, d['expiry_date']))),
        ];
      case 'accounts':
        return [for (final a in lgList(data)) ('${a['name'] ?? ''}', '${a['type'] ?? ''}')];
      case 'insurance':
        return [if (s(m['insurance']).trim().isNotEmpty) (widget.scope.label(t), s(m['insurance']))];
      default:
        return [if (s(m['wishes']).trim().isNotEmpty) ('', s(m['wishes']))];
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.all(Gap.lg),
        child: FutureBuilder<Map<String, dynamic>>(
          future: _f,
          builder: (ctx, snap) {
            Widget body;
            if (snap.connectionState != ConnectionState.done) {
              body = const Padding(padding: EdgeInsets.all(Gap.xl), child: Center(child: CircularProgressIndicator()));
            } else if (snap.hasError) {
              final e = snap.error;
              body = Text(e is ApiException && (e.status == 404 || e.status == 403) ? t.lgcRevoked : t.lgcLoadFail);
            } else {
              final rows = _rows(t, snap.data?['data']);
              body = rows.isEmpty
                  ? Text(t.lgcViewEmpty, style: tx.bodyLarge?.copyWith(color: ds.muted))
                  : Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      for (final r in rows)
                        Padding(
                          padding: const EdgeInsets.only(bottom: Gap.md),
                          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                            if (r.$1.isNotEmpty)
                              Text(r.$1, style: tx.titleSmall?.copyWith(color: ds.text, fontWeight: FontWeight.w700)),
                            SelectableText(r.$2, style: tx.bodyLarge?.copyWith(color: ds.text)),
                          ]),
                        ),
                    ]);
            }
            return SingleChildScrollView(
              child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                Text(widget.scope.label(t), style: tx.titleLarge),
                const SizedBox(height: Gap.md),
                body,
                const SizedBox(height: Gap.md),
                LgNote(Icons.visibility_rounded, t.lgcViewOnly),
              ]),
            );
          },
        ),
      ),
    );
  }
}
