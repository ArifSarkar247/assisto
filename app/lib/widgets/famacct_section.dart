import '../api.dart';
import 'money_digits.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state.dart';
import '../theme.dart';
import '../famacct_api.dart';
import '../l10n/app_localizations.dart';
import 'skeleton.dart';
import 'famacct_sheets.dart';
import 'famacct_history.dart'; // mock19
import 'money_digits.dart'; // gap-familycare
import '../family_v3/fc_manage.dart' show fcrTextSheet; // gap-familycare

/// FAMILY ACCOUNTING section (#61, SPEC v2.1 §21) — a fully self-contained,
/// clearly-bounded widget embedded as ONE tab inside FamilyScreen. Everything
/// family-money lives here and in famacct_sheets.dart / famacct_api.dart /
/// famacct_strings.dart, so FamilyScreen's own edit is a single tab + one line
/// of delegation (D6 can touch FamilyScreen later without colliding).
///
/// It reuses the SAME family/circle contacts FamilyScreen already loads (passed
/// in as [members]) — it defines no new contact store. All money is integer
/// poisha end to end (see FamAcctLocal); no float ever enters the ledger.
///
/// States (§21): loading (skeleton) · error + retry · empty-per-sub-tab ·
/// honest "settled/—" instead of fake zeros. The server is the ledger.
class FamAcctSection extends StatefulWidget {
  final List<Map<String, dynamic>> members;

  /// famcare: the empty Members sub-tab opens the My Circle picker.
  final VoidCallback? onAddMember;

  /// gap-familycare: a Family Care v3 family id = the SHARED family ledger
  /// (every member sees and adds; named goals instead of the monthly pool).
  /// null = my own household ledger (unchanged).
  final int? familyId;

  /// Gallery: which sub-tab opens first (shared: 0 expenses, 1 goals; own: 2 pool).
  final int initialTab;
  const FamAcctSection(
      {super.key, required this.members, this.onAddMember, this.familyId, this.initialTab = 0});

  @override
  State<FamAcctSection> createState() => _FamAcctSectionState();
}

class _FamAcctSectionState extends State<FamAcctSection> {
  bool loading = true;
  bool errored = false;

  Map<String, dynamic> summary = {};
  List<Map<String, dynamic>> expenses = [];
  Map<String, dynamic> pool = {};

  @override
  void initState() {
    super.initState();
    _load();
  }

  ApiClient get _api => context.read<AppState>().api;

  int? get _fam => widget.familyId;
  bool get _shared => widget.familyId != null;
  List<Map<String, dynamic>> goals = [];

  String _name(dynamic memberId) {
    for (final m in widget.members) {
      if (m['id'] == memberId) return (m['name'] ?? '').toString();
    }
    // gap-familycare: names the server knows (members of the shared ledger)
    if (memberId != 'self') {
      for (final m in (summary['members'] as List? ?? const [])) {
        if (m is Map && m['member'] == memberId && '${m['name'] ?? ''}'.isNotEmpty) {
          return '${m['name']}';
        }
      }
    }
    // 'self' is the account owner; everything else is a family member id.
    if (memberId == 'self' || memberId == null) {
      return AppLocalizations.of(context).medForSelf;
    }
    // famledger: someone who left / deleted their account — never a raw 'u12'
    if (_shared && RegExp(r'^u\d+$').hasMatch('$memberId')) {
      return AppLocalizations.of(context).faFormerMember;
    }
    return memberId.toString();
  }

  // reality SV_famacct_pool_save: every reload swapped the whole section for
  // a skeleton, which rebuilt the tab bar at its first tab — after "Set
  // target" / "Contribute" / a settle the user was thrown back to Expenses
  // and never saw the change. Only the FIRST load shows the skeleton; later
  // reloads refresh in place (same tab, same scroll).
  bool _loadedOnce = false;

  Future<void> _load() async {
    final first = !_loadedOnce;
    setState(() {
      if (first) loading = true;
      errored = false;
    });
    try {
      final s = await _api.famAcctSummary(family: _fam);
      final e = await _api.famAcctExpenses(family: _fam);
      if (!mounted) return;
      setState(() {
        summary = s;
        expenses = (e['expenses'] as List? ?? []).cast<Map<String, dynamic>>();
        pool = (s['pool'] as Map?)?.cast<String, dynamic>() ?? {};
        goals = [
          for (final g in (s['goals'] as List? ?? const []))
            if (g is Map) g.cast<String, dynamic>()
        ];
        loading = false;
        _loadedOnce = true;
      });
    } catch (e) {
      // Honest error + retry. The server is the ledger; no local guesswork.
      if (!mounted) return;
      if (!first) {
        // the shown figures stay (last server copy); say the refresh failed
        _failSnack(e);
        return;
      }
      setState(() {
        errored = true;
        loading = false;
      });
    }
  }

  void _failSnack(Object e) {
    final t = AppLocalizations.of(context);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
        content: Text(e is ApiException && e.message.isNotEmpty
            ? e.message
            : t.grpActionFailed)));
  }

  @override
  Widget build(BuildContext context) {
    syncMoneyDigits(context); // design3: Bangla digits in bn
    if (loading) return const SkeletonList();
    if (errored) {
      return StateMessage(
        icon: Icons.cloud_off_rounded,
        title: AppLocalizations.of(context).msgLoadFailed,
        action: FilledButton.icon(
            onPressed: _load,
            icon: const Icon(Icons.refresh_rounded),
            label: Text(AppLocalizations.of(context).retry)),
      );
    }
    return DefaultTabController(
      length: 4,
      initialIndex: widget.initialTab.clamp(0, 3),
      child: Column(children: [
        _brandHeader(),
        // gap-familycare: in the shared family ledger Goals is the 2nd tab
        // (the 3rd sat off-screen on a 360 dp phone)
        TabBar(isScrollable: true, tabs: [
          Tab(text: AppLocalizations.of(context).faTabExpenses),
          if (_shared) Tab(key: const ValueKey('fcg-goals-tab'), text: AppLocalizations.of(context).fcgGoalsTab),
          Tab(text: AppLocalizations.of(context).faTabSettle),
          if (!_shared) Tab(text: AppLocalizations.of(context).faTabPool),
          Tab(text: AppLocalizations.of(context).faTabMembers),
        ]),
        Expanded(
          child: TabBarView(children: [
            _expensesTab(),
            if (_shared) _goalsTab(),
            _settleTab(),
            if (!_shared) _poolTab(),
            _membersTab(),
          ]),
        ),
      ]),
    );
  }

  TextStyle? get _headerSub => Theme.of(context)
      .textTheme
      .titleSmall
      ?.copyWith(color: Colors.white, fontSize: 14, fontWeight: FontWeight.w700);

  Widget _brandHeader() {
    return Container(
      margin: const EdgeInsets.all(Gap.md),
      padding: const EdgeInsets.all(Gap.lg),
      decoration: BoxDecoration(
        gradient: Brand.gradient,
        borderRadius: BorderRadius.circular(Radii.lg),
      ),
      child: Row(children: [
        const Icon(Icons.diversity_3_rounded, color: Colors.white),
        const SizedBox(width: Gap.md),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(AppLocalizations.of(context).faTitle,
                style: const TextStyle(
                    color: Colors.white, fontWeight: FontWeight.w700, fontSize: 16)),
            const SizedBox(height: 2),
            Text(
                AppLocalizations.of(context).faTotalSpent.replaceFirst('%s',
                    FamAcctLocal.fmtPoisha(
                        (summary['total_poisha'] as num?)?.toInt() ?? 0)),
                // gap-familycare: 14 bold white = large-text contrast on the brand gradient
                style: _headerSub),
            if (_shared)
              Text(
                  AppLocalizations.of(context)
                      .fcgLedgerShared('${(summary['family'] as Map?)?['name'] ?? ''}'),
                  key: const ValueKey('fcg-ledger-shared'),
                  style: _headerSub),
          ]),
        ),
        // mock19: the shared ledger's history (who added / changed / deleted)
        if (_shared)
          IconButton(
              key: const ValueKey('fa-history'),
              tooltip: AppLocalizations.of(context).faHistory,
              onPressed: _openHistory,
              icon: const Icon(Icons.history_rounded, color: Colors.white)),
        IconButton(
            tooltip: AppLocalizations.of(context).refresh,
            onPressed: _load,
            icon: const Icon(Icons.sync_rounded, color: Colors.white)),
      ]),
    );
  }

  void _openHistory() {
    final fam = _fam;
    if (fam == null) return;
    Navigator.of(context).push(MaterialPageRoute<void>(
        builder: (_) => FamLedgerHistoryPage(
            familyId: fam,
            familyName: '${(summary['family'] as Map?)?['name'] ?? ''}')));
  }

  // --------------------------- EXPENSES ----------------------------------
  Widget _expensesTab() {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      floatingActionButton: FloatingActionButton(
          tooltip: AppLocalizations.of(context).faAddExpense,
          onPressed: _openAddExpense, child: const Icon(Icons.add_rounded)),
      body: expenses.isEmpty
          ? StateMessage(
              icon: Icons.receipt_long_rounded,
              title: AppLocalizations.of(context).faEmptyExpenses,
              message: AppLocalizations.of(context).faEmptyExpensesSub,
              action: FilledButton.icon(
                  onPressed: _openAddExpense,
                  icon: const Icon(Icons.add_rounded),
                  label: Text(AppLocalizations.of(context).faAddExpense)))
          : ListView(
              padding: const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 88),
              children: [for (final e in expenses) _expenseCard(e, scheme)]),
    );
  }

  Widget _expenseCard(Map<String, dynamic> e, ColorScheme scheme) {
    final totalP = (e['total_poisha'] as num?)?.toInt() ?? 0;
    final shares = (e['shares'] as List? ?? []).cast<Map<String, dynamic>>();
    final aiCaptured = e['ai_captured'] == true;
    final note = (e['note'] ?? '').toString();
    final pn = '${e['payer_name'] ?? ''}';
    // famledger: 'self' reads as "Myself" like the split rows below it
    final payerName = pn.isNotEmpty && e['payer'] != 'self' ? pn : _name(e['payer']);
    // mock19 (19_family_ledger_card_added_by): who WROTE it, only when that
    // is not who paid (Ammu writes the bill Rina paid). The name is the one
    // this user sees (nickname first, server side); 'self' = "Myself".
    final addedBy = e['added_by'];
    final an = '${e['added_by_name'] ?? ''}';
    final addedByName = addedBy == 'self' || an.isEmpty ? _name(addedBy) : an;
    final showAddedBy = _shared && addedBy != null && addedBy != e['payer'];
    return Padding(
      padding: const EdgeInsets.only(bottom: Gap.md),
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(Gap.lg),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              const Icon(Icons.payments_rounded),
              const SizedBox(width: Gap.md),
              Expanded(
                child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(note.isEmpty ? AppLocalizations.of(context).faTabExpenses : note,
                          style: Theme.of(context).textTheme.titleMedium),
                      Text(AppLocalizations.of(context).faPaidBy.replaceFirst('%s', payerName),
                          style: TextStyle(color: scheme.onSurfaceVariant)),
                      if (showAddedBy)
                        Text(AppLocalizations.of(context).faAddedBy(addedByName),
                            key: ValueKey('fa-added-by-${e['id']}'),
                            style: TextStyle(color: scheme.onSurfaceVariant)),
                    ]),
              ),
              Text(FamAcctLocal.fmtPoisha(totalP),
                  style: const TextStyle(fontWeight: FontWeight.w700)),
              if (!_shared || e['can_delete'] == true) // gap-familycare
                IconButton(
                    key: ValueKey('fa-delete-${e['id']}'), // mock19: e2e finds it by key
                    tooltip: MaterialLocalizations.of(context).deleteButtonTooltip,
                    icon: const Icon(Icons.delete_outline_rounded),
                    onPressed: () => _deleteExpense(e)),
            ]),
            if (aiCaptured) ...[
              const SizedBox(height: Gap.xs),
              _aiChip(scheme),
            ],
            if (shares.isNotEmpty) ...[
              const SizedBox(height: Gap.sm),
              for (final s in shares)
                Padding(
                  padding: const EdgeInsets.only(top: 2),
                  child: Row(children: [
                    const Icon(Icons.circle_rounded, size: 6),
                    const SizedBox(width: Gap.sm),
                    Expanded(
                        child: Text(s['member'] != 'self' && '${s['name'] ?? ''}'.isNotEmpty
                            ? '${s['name']}'
                            : _name(s['member']))),
                    Text(FamAcctLocal.fmtPoisha(
                        (s['share_poisha'] as num?)?.toInt() ?? 0)),
                  ]),
                ),
            ],
          ]),
        ),
      ),
    );
  }

  Widget _aiChip(ColorScheme scheme) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: 2),
      decoration: BoxDecoration(
        color: scheme.tertiaryContainer,
        borderRadius: BorderRadius.circular(Radii.pill),
      ),
      child: Row(mainAxisSize: MainAxisSize.min, children: [
        Icon(Icons.auto_awesome_rounded, size: 12, color: scheme.onTertiaryContainer),
        const SizedBox(width: 4),
        Text(AppLocalizations.of(context).faAiCaptured,
            style: TextStyle(
                fontSize: 11, color: scheme.onTertiaryContainer)),
      ]),
    );
  }

  Future<void> _openAddExpense() async {
    final body = await showAddExpenseSheet(context, widget.members);
    if (body == null) return;
    try {
      final ref = famClientRef(); // famledger: a resend is the same spend
      await famSendOnce(() => _api.famAcctAddExpense(body, family: _fam, ref: ref));
      await _load();
    } catch (e) {
      if (mounted) _failSnack(e);
    }
  }

  Future<void> _deleteExpense(Map<String, dynamic> e) async {
    final ok = await showDialog<bool>(
        context: context,
        builder: (ctx) => AlertDialog(
              scrollable: true, // insets: 200% text / keyboard
              content: Text(AppLocalizations.of(context).faDeleteExpenseQ),
              actions: [
                TextButton(
                    onPressed: () => Navigator.pop(ctx, false),
                    child: Text(AppLocalizations.of(context).cancel)),
                FilledButton(
                    onPressed: () => Navigator.pop(ctx, true),
                    child: Text(AppLocalizations.of(context).delete)),
              ],
            ));
    if (ok != true) return;
    final id = e['id'];
    if (id is! int) return;
    try {
      await _api.famAcctDeleteExpense(id, family: _fam);
      await _load();
    } catch (err) {
      if (mounted) _failSnack(err);
    }
  }

  // --------------------------- SETTLE UP ---------------------------------
  Widget _settleTab() {
    final settlements =
        (summary['settlements'] as List? ?? []).cast<Map<String, dynamic>>();
    if (settlements.isEmpty) {
      return StateMessage(
        icon: Icons.handshake_rounded,
        title: AppLocalizations.of(context).faSettleEmpty,
        message: AppLocalizations.of(context).faSettleEmptySub,
        tint: Brand.success,
      );
    }
    return ListView(
      padding: const EdgeInsets.all(Gap.md),
      children: [for (final s in settlements) _settleCard(s)],
    );
  }

  Widget _settleCard(Map<String, dynamic> s) {
    final from = _name(s['from']);
    final to = _name(s['to']);
    final amt = (s['amount_poisha'] as num?)?.toInt() ?? 0;
    // 'X owes Y ৳Z' — the message text comes localized from the server when
    // online; offline we compose it from the bilingual template + formatted amt.
    final serverMsg = (s['message'] is Map)
        ? (s['message'] as Map)[
            Localizations.localeOf(context).languageCode == 'bn' ? 'bn' : 'en']
        : null;
    // gap-familycare: the server's amount digits follow the app language
    final line = serverMsg != null ? moneyDigits(serverMsg.toString()) : _owesLine(from, to, amt);
    return Card(
      child: ListTile(
        leading: const CircleAvatar(child: Icon(Icons.swap_horiz_rounded)),
        title: Text(line),
        trailing: TextButton(
          onPressed: () => _markPaid(s),
          child: Text(AppLocalizations.of(context).faMarkPaid),
        ),
      ),
    );
  }

  String _owesLine(String from, String to, int amountPoisha) {
    final amt = FamAcctLocal.fmtPoisha(amountPoisha);
    // Reuse the existing bilingual "owes" style; kept parameterised so the two
    // names + amount are substituted without any Bangla literal in this file.
    final isBn = Localizations.localeOf(context).languageCode == 'bn';
    return isBn ? '$from → $to  $amt' : '$from owes $to $amt';
  }

  Future<void> _markPaid(Map<String, dynamic> s) async {
    final messenger = ScaffoldMessenger.of(context);
    final from = s['from'], to = s['to'];
    final amt = (s['amount_poisha'] as num?)?.toInt() ?? 0;
    final done = AppLocalizations.of(context).faSettledDone;
    try {
      // 'self' (the account owner) or a family-member id; the server checks
      // the amount against what is actually outstanding.
      final ref = famClientRef();
      await famSendOnce(() => _api.famAcctSettle(from, to, amt, family: _fam, ref: ref));
      await _load();
      messenger.showSnackBar(SnackBar(content: Text(done)));
    } catch (e) {
      if (mounted) _failSnack(e);
    }
  }

  // ----------------------------- POOL ------------------------------------
  Widget _poolTab() {
    final scheme = Theme.of(context).colorScheme;
    final target = (pool['target'] as num?)?.toInt() ?? 0;
    if (target <= 0) {
      return StateMessage(
        icon: Icons.savings_rounded,
        title: AppLocalizations.of(context).faPoolNone,
        message: AppLocalizations.of(context).faPoolNoneSub,
        action: FilledButton.icon(
            onPressed: _setPoolTarget,
            icon: const Icon(Icons.flag_rounded),
            label: Text(AppLocalizations.of(context).faPoolSetTarget)),
      );
    }
    final collected = (pool['collected'] as num?)?.toInt() ?? 0;
    final remaining = (pool['remaining'] as num?)?.toInt() ?? (target - collected);
    final pct = (pool['pct'] as num?)?.toInt() ??
        (target > 0 ? (collected * 100 ~/ target).clamp(0, 100) : 0);
    return ListView(padding: const EdgeInsets.all(Gap.md), children: [
      Card(
        child: Padding(
          padding: const EdgeInsets.all(Gap.lg),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(AppLocalizations.of(context).faPoolTarget,
                style: Theme.of(context).textTheme.labelLarge),
            const SizedBox(height: Gap.xs),
            Text(FamAcctLocal.fmtPoisha(target),
                style: Theme.of(context).textTheme.headlineSmall),
            const SizedBox(height: Gap.md),
            ClipRRect(
              borderRadius: BorderRadius.circular(Radii.pill),
              child: LinearProgressIndicator(
                value: pct / 100.0,
                minHeight: 10,
                backgroundColor: scheme.surfaceContainerHighest,
              ),
            ),
            const SizedBox(height: Gap.sm),
            Text(AppLocalizations.of(context).faPoolCollected.replaceFirst('%s',
                FamAcctLocal.fmtPoisha(collected))),
            Text(AppLocalizations.of(context).faPoolRemaining.replaceFirst('%s',
                FamAcctLocal.fmtPoisha(remaining < 0 ? 0 : remaining))),
          ]),
        ),
      ),
      const SizedBox(height: Gap.md),
      Row(children: [
        Expanded(
          child: OutlinedButton.icon(
              onPressed: _setPoolTarget,
              icon: const Icon(Icons.flag_rounded),
              label: Text(AppLocalizations.of(context).faPoolSetTarget)),
        ),
        const SizedBox(width: Gap.md),
        Expanded(
          child: FilledButton.icon(
              onPressed: _contribute,
              icon: const Icon(Icons.add_rounded),
              label: Text(AppLocalizations.of(context).faPoolContribute)),
        ),
      ]),
    ]);
  }

  Future<void> _setPoolTarget() async {
    final p = await showAmountSheet(context, AppLocalizations.of(context).faPoolSetTarget);
    if (p == null) return;
    try {
      await _api.famAcctSetPoolTarget(p);
      await _load();
    } catch (e) {
      if (mounted) _failSnack(e);
    }
  }

  Future<void> _contribute() async {
    final member = await showMemberPicker(context, widget.members);
    if (member == null || !mounted) return;
    final p = await showAmountSheet(context, AppLocalizations.of(context).faPoolContribute);
    if (p == null) return;
    try {
      await _api.famAcctContribute(member, p);
      await _load();
    } catch (e) {
      if (mounted) _failSnack(e);
    }
  }

  // ----------------------------- GOALS (shared family) -------------------
  Widget _goalsTab() {
    final t = AppLocalizations.of(context);
    if (goals.isEmpty) {
      return StateMessage(
        icon: Icons.savings_rounded,
        title: t.fcgGoalsEmpty,
        message: t.fcgGoalsEmptySub,
        action: FilledButton.icon(
            key: const ValueKey('fcg-goal-new'),
            onPressed: _newGoal,
            icon: const Icon(Icons.flag_rounded),
            label: Text(t.fcgGoalNew)),
      );
    }
    final open = goals.where((g) => g['closed'] != true).toList();
    final closed = goals.where((g) => g['closed'] == true).toList();
    return ListView(padding: const EdgeInsets.all(Gap.md), children: [
      Align(
        alignment: AlignmentDirectional.centerStart,
        child: FilledButton.tonalIcon(
            key: const ValueKey('fcg-goal-new'),
            onPressed: _newGoal,
            icon: const Icon(Icons.flag_rounded),
            label: Text(t.fcgGoalNew)),
      ),
      const SizedBox(height: Gap.sm),
      for (final g in open) _goalCard(g),
      if (closed.isNotEmpty) ...[
        Padding(
          padding: const EdgeInsets.only(top: Gap.md, bottom: Gap.xs),
          child: Text(t.fcgGoalDone, style: Theme.of(context).textTheme.titleSmall),
        ),
        for (final g in closed) _goalCard(g),
      ],
    ]);
  }

  Widget _goalCard(Map<String, dynamic> g) {
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final id = (g['id'] as num).toInt();
    final target = (g['target_poisha'] as num?)?.toInt() ?? 0;
    final got = (g['collected_poisha'] as num?)?.toInt() ?? 0;
    final pct = (g['pct'] as num?)?.toInt() ?? 0;
    final closed = g['closed'] == true;
    final met = g['state'] == 'met';
    final gifts = (g['breakdown'] as List? ?? const []).whereType<Map>().toList();
    return Card(
      key: ValueKey('fcg-goal-$id'),
      child: Padding(
        padding: const EdgeInsets.all(Gap.lg),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            Icon(met ? Icons.emoji_events_rounded : Icons.savings_rounded,
                color: met ? Brand.success : scheme.primary),
            const SizedBox(width: Gap.sm),
            Expanded(
                child: Text('${g['name'] ?? ''}',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))),
            if (met)
              Text(t.fcgGoalReached,
                  style: Theme.of(context).textTheme.labelLarge?.copyWith(
                      color: Brand.success, fontWeight: FontWeight.w700)),
          ]),
          const SizedBox(height: Gap.sm),
          ClipRRect(
            borderRadius: BorderRadius.circular(Radii.pill),
            child: LinearProgressIndicator(
              value: (pct.clamp(0, 100)) / 100.0,
              minHeight: 10,
              backgroundColor: scheme.surfaceContainerHighest,
            ),
          ),
          const SizedBox(height: Gap.xs),
          Text(
              t.fcgGoalProgress(FamAcctLocal.fmtPoisha(got), FamAcctLocal.fmtPoisha(target),
                  moneyDigits('$pct')),
              key: ValueKey('fcg-goal-progress-$id')),
          for (final b in gifts)
            Text('${b['member'] == 'self' ? _name('self') : (b['name'] ?? '')} · '
                '${FamAcctLocal.fmtPoisha((b['amount_poisha'] as num?)?.toInt() ?? 0)}',
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onSurfaceVariant)),
          const SizedBox(height: Gap.sm),
          Wrap(spacing: Gap.sm, runSpacing: Gap.xs, children: [
            if (!closed)
              FilledButton.icon(
                  key: ValueKey('fcg-goal-add-$id'),
                  onPressed: () => _giveToGoal(id),
                  icon: const Icon(Icons.add_rounded),
                  label: Text(t.fcgGoalAdd)),
            if (g['can_close'] == true)
              OutlinedButton(
                  key: ValueKey('fcg-goal-close-$id'),
                  onPressed: () => _closeGoal(id, reopen: closed),
                  child: Text(closed ? t.fcgGoalReopen : t.fcgGoalClose)),
          ]),
        ]),
      ),
    );
  }

  Future<void> _newGoal() async {
    final t = AppLocalizations.of(context);
    final fam = _fam;
    if (fam == null) return;
    final name = await fcrTextSheet(context,
        title: t.fcgGoalNew, hint: t.fcgGoalNameHint, max: 60,
        fieldKey: const ValueKey('fcg-goal-name'), action: t.save);
    if (name == null || name.trim().isEmpty || !mounted) return;
    final target = await showAmountSheet(context, t.fcgGoalTarget);
    if (target == null || !mounted) return;
    try {
      await _api.famGoalCreate(fam, name.trim(), target);
      await _load();
    } catch (e) {
      if (mounted) _failSnack(e);
    }
  }

  Future<void> _giveToGoal(int id) async {
    final member = await showMemberPicker(context, widget.members);
    if (member == null || !mounted) return;
    final p = await showAmountSheet(context, AppLocalizations.of(context).fcgGoalAdd);
    if (p == null) return;
    try {
      final ref = famClientRef();
      await famSendOnce(() => _api.famGoalContribute(id, member, p, ref: ref));
      await _load();
    } catch (e) {
      if (mounted) _failSnack(e);
    }
  }

  Future<void> _closeGoal(int id, {bool reopen = false}) async {
    final t = AppLocalizations.of(context);
    if (!reopen) {
      final ok = await showDialog<bool>(
          context: context,
          builder: (ctx) => AlertDialog(
                scrollable: true,
                content: Text(t.fcgGoalCloseQ),
                actions: [
                  TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t.cancel)),
                  FilledButton(
                      key: const ValueKey('fcg-goal-close-ok'),
                      onPressed: () => Navigator.pop(ctx, true),
                      child: Text(t.fcgGoalClose)),
                ],
              ));
      if (ok != true) return;
    }
    try {
      await _api.famGoalAction(id, reopen ? 'reopen' : 'close');
      await _load();
    } catch (e) {
      if (mounted) _failSnack(e);
    }
  }

  // ---------------------------- MEMBERS ----------------------------------
  Widget _membersTab() {
    final scheme = Theme.of(context).colorScheme;
    final rows =
        (summary['members'] as List? ?? []).cast<Map<String, dynamic>>();
    if (rows.isEmpty) {
      return StateMessage(
          icon: Icons.groups_rounded,
          title: AppLocalizations.of(context).faMembersEmpty,
          message: AppLocalizations.of(context).fcAcctMembersBenefit,
          action: widget.onAddMember == null
              ? null
              : FilledButton.icon(
                  key: const ValueKey('fam-empty-primary'),
                  onPressed: widget.onAddMember,
                  icon: const Icon(Icons.group_add_rounded),
                  label: Text(AppLocalizations.of(context).fcPickFromCircle)));
    }
    return ListView(
      padding: const EdgeInsets.all(Gap.md),
      children: [for (final r in rows) _memberCard(r, scheme)],
    );
  }

  Widget _memberCard(Map<String, dynamic> r, ColorScheme scheme) {
    final net = (r['net_poisha'] as num?)?.toInt() ?? 0;
    final paid = (r['paid_poisha'] as num?)?.toInt();
    final share = (r['share_poisha'] as num?)?.toInt();
    Color netColor;
    String netLabel;
    if (net > 0) {
      netColor = Brand.success;
      netLabel = AppLocalizations.of(context).faGetsBack.replaceFirst('%s', FamAcctLocal.fmtPoisha(net));
    } else if (net < 0) {
      netColor = Brand.danger;
      netLabel = AppLocalizations.of(context).faOwesFamily.replaceFirst('%s', FamAcctLocal.fmtPoisha(-net));
    } else {
      netColor = scheme.onSurfaceVariant;
      netLabel = AppLocalizations.of(context).faEven;
    }
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(Gap.lg),
        child: Row(children: [
          CircleAvatar(
            backgroundColor: scheme.secondaryContainer,
            child: Icon(Icons.person_rounded, color: scheme.onSecondaryContainer),
          ),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(_name(r['member']),
                  style: Theme.of(context).textTheme.titleMedium),
              if (paid != null || share != null)
                Text(
                    '${AppLocalizations.of(context).faMemberPaid} ${FamAcctLocal.fmtPoisha(paid ?? 0)}  ·  '
                    '${AppLocalizations.of(context).faMemberShare} ${FamAcctLocal.fmtPoisha(share ?? 0)}',
                    style: TextStyle(
                        fontSize: 12, color: scheme.onSurfaceVariant)),
            ]),
          ),
          Text(netLabel,
              style: TextStyle(fontWeight: FontWeight.w700, color: netColor)),
        ]),
      ),
    );
  }
}
