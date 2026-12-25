/// lpteach — DAILY GOAL AND STREAK (mockup 63): today's cards against the
/// goal, the streak and the best streak, the last 7 days, and the goal choice
/// (10 / 20 / 30 / 50 cards). Counted on the server from checked cards only —
/// opening a screen never counts.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../ds/ds.dart';
import '../../../l10n/app_localizations.dart';
import '../../../state.dart';
import '../../../theme.dart';
import '../../../widgets/local_digits.dart';
import 'teach_api.dart';

class TeachGoalScreen extends StatefulWidget {
  final String lang;
  const TeachGoalScreen({super.key, this.lang = 'de'});

  @override
  State<TeachGoalScreen> createState() => _TeachGoalScreenState();
}

class _TeachGoalScreenState extends State<TeachGoalScreen> {
  Map<String, dynamic>? _s;
  Object? _err;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      _s = await TeachApi(context.read<AppState>().api).summary(widget.lang);
    } catch (e) {
      _err = e;
    }
    if (mounted) setState(() {});
  }

  Future<void> _set(int g) async {
    setState(() => _busy = true);
    try {
      _s = await TeachApi(context.read<AppState>().api).setGoal(widget.lang, g);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
          ..clearSnackBars()
          ..showSnackBar(SnackBar(content: Text(teachError(AppLocalizations.of(context), e))));
      }
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final s = _s;
    if (s == null) {
      return Scaffold(
        appBar: AppBar(title: Text(tr.ltGoalTitle)),
        body: _err == null
            ? const Center(child: CircularProgressIndicator())
            : Padding(
                padding: Gap.screen,
                child: DsEmptyState(icon: Icons.error_outline_rounded, title: teachError(tr, _err!)),
              ),
      );
    }
    final goal = tInt(s['goal'], 20);
    final today = tInt(s['today']);
    final week = tList(s['week']);
    final maxCards = week.fold<int>(goal, (m, d) => tInt(d['cards']) > m ? tInt(d['cards']) : m);
    return Scaffold(
      appBar: AppBar(title: Text(tr.ltGoalTitle)),
      body: ListView(
        key: const Key('lt-goal'),
        padding: Gap.screen,
        children: [
          DsHeroCard(
            child: Row(
              children: [
                SizedBox(
                  width: 96,
                  height: 96,
                  child: Stack(
                    alignment: Alignment.center,
                    children: [
                      SizedBox(
                        width: 96,
                        height: 96,
                        child: CircularProgressIndicator(
                          value: goal == 0 ? 0 : (today / goal).clamp(0, 1).toDouble(),
                          strokeWidth: 10,
                          backgroundColor: t.cardHighest,
                          semanticsLabel: tr.ltGoalToday(ld(context, today), ld(context, goal)),
                        ),
                      ),
                      Text(
                        '${ld(context, today)}/${ld(context, goal)}',
                        style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800, color: t.text),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: Gap.md),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        s['met_today'] == true
                            ? tr.ltGoalMet
                            : tr.ltGoalLeft(ld(context, (goal - today).clamp(0, goal))),
                        key: const Key('lt-goal-today'),
                        style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800, color: t.text),
                      ),
                      const SizedBox(height: Gap.xs),
                      Row(
                        children: [
                          Icon(Icons.local_fire_department_rounded, color: Brand.onTint(context, Brand.warning)),
                          const SizedBox(width: Gap.xs),
                          Expanded(
                            child: Text(
                              tr.ltStreakDays(ld(context, tInt(s['streak']))),
                              key: const Key('lt-goal-streak'),
                              style: AType.bodyLarge.copyWith(fontWeight: FontWeight.w700, color: t.text),
                            ),
                          ),
                        ],
                      ),
                      Text(
                        tr.ltBestStreak(ld(context, tInt(s['best_streak']))),
                        style: AType.bodySmall.copyWith(color: t.muted),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: Gap.md),
          DsSectionHeader(tr.ltLast7Days),
          const SizedBox(height: Gap.sm),
          DsCard(
            child: SizedBox(
              height: 150,
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  for (final d in week)
                    Expanded(
                      child: Semantics(
                        label: '${d['day']}: ${ld(context, tInt(d['cards']))}',
                        excludeSemantics: true,
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.end,
                          children: [
                            Text(ld(context, tInt(d['cards'])), style: AType.labelSmall.copyWith(color: t.muted)),
                            const SizedBox(height: Gap.xxs),
                            Container(
                              height:
                                  100 * (tInt(d['cards']) / (maxCards == 0 ? 1 : maxCards)).clamp(0.04, 1).toDouble(),
                              margin: const EdgeInsets.symmetric(horizontal: Gap.xs),
                              decoration: BoxDecoration(
                                color: d['met'] == true ? Brand.success : t.primary.withValues(alpha: 0.35),
                                borderRadius: BorderRadius.circular(6),
                              ),
                            ),
                            const SizedBox(height: Gap.xxs),
                            Icon(
                              d['met'] == true ? Icons.check_circle_rounded : Icons.circle_outlined,
                              size: 14,
                              color: d['met'] == true ? Brand.success : t.muted,
                            ),
                          ],
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
          const SizedBox(height: Gap.md),
          DsSectionHeader(tr.ltChooseGoal),
          const SizedBox(height: Gap.sm),
          Wrap(
            spacing: Gap.sm,
            runSpacing: Gap.sm,
            children: [
              for (final g in [
                for (final x in (s['goals'] as List? ?? const [10, 20, 30, 50])) tInt(x),
              ])
                ChoiceChip(
                  key: ValueKey('lt-goal-$g'),
                  label: Text(tr.ltGoalCards(ld(context, g))),
                  selected: g == goal,
                  onSelected: _busy ? null : (_) => g == goal ? null : _set(g),
                ),
            ],
          ),
          const SizedBox(height: Gap.sm),
          Text(tr.ltGoalHow, style: AType.bodySmall.copyWith(color: t.muted)),
          const SizedBox(height: Gap.md),
          Wrap(
            spacing: Gap.sm,
            runSpacing: Gap.sm,
            children: [
              _Mini(icon: Icons.style_rounded, text: tr.ltLearnedN(ld(context, tInt(s['learned'])))),
              _Mini(icon: Icons.replay_rounded, text: tr.ltDueN(ld(context, tInt(s['due'])))),
              _Mini(icon: Icons.error_outline_rounded, text: tr.ltMistakesN(ld(context, tInt(s['mistakes'])))),
            ],
          ),
          const SizedBox(height: Gap.xl),
        ],
      ),
    );
  }
}

class _Mini extends StatelessWidget {
  final IconData icon;
  final String text;
  const _Mini({required this.icon, required this.text});
  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context).colorScheme.ds;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xs),
      decoration: BoxDecoration(color: t.cardHighest, borderRadius: BorderRadius.circular(16)),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 16, color: t.primaryInk),
          const SizedBox(width: Gap.xs),
          Flexible(
            child: Text(text, style: AType.labelLarge.copyWith(color: t.text)),
          ),
        ],
      ),
    );
  }
}
