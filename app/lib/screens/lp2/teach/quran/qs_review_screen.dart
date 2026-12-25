/// quranshikhi — SPACED REPETITION REVIEW, MISTAKES NOTEBOOK and DAILY GOAL
/// for Quran Shikhi (server: /lp/teach/review|mistakes|summary|goal/qur).
/// Review = the due cards one by one on the Quran card (quick check, the
/// server moves each card's box: 1/2/4/7/15/30/60 days). Mistakes = what went
/// wrong (reading choice, tracing/building, recitation) and how many right
/// answers in a row are still needed to clear it. Goal = cards per day
/// (10/20/30/50) with the streak. No ads.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../../ds/ds.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../state.dart';
import '../../../../theme.dart';
import '../../../../widgets/app_sheet.dart';
import '../../../../widgets/local_digits.dart';
import '../teach_api.dart';
import '../teach_lesson_screen.dart' show QuranTeachCard;
import 'qs_bits.dart';
import 'qs_trace.dart' show kQsArabicFont;

/// Review / Mistakes / Goal buttons on the Quran course path.
class QsPathTools extends StatelessWidget {
  final String lang;
  final Map<String, dynamic> summary;
  final VoidCallback onChanged;
  const QsPathTools({super.key, required this.lang, required this.summary, required this.onChanged});

  Future<void> _push(BuildContext context, Widget w) async {
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => w));
    onChanged();
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final due = tInt(summary['due']);
    final mistakes = tInt(summary['mistakes']);
    return Wrap(
      spacing: Gap.sm,
      runSpacing: Gap.sm,
      children: [
        DsButton(
          key: const Key('qs-review'),
          label: tr.qsReviewN(ld(context, due)),
          icon: Icons.replay_circle_filled_rounded,
          onPressed: () => _push(context, QsReviewScreen(lang: lang)),
        ),
        DsButton.secondary(
          key: const Key('qs-mistakes'),
          label: tr.qsMistakesN(ld(context, mistakes)),
          icon: Icons.menu_book_outlined,
          onPressed: () => _push(context, QsMistakesScreen(lang: lang)),
        ),
        DsButton.secondary(
          key: const Key('qs-goal'),
          label: tr.qsGoalN(ld(context, tInt(summary['goal'], 20))),
          icon: Icons.flag_rounded,
          onPressed: () async {
            await qsPickGoal(context, lang, tInt(summary['goal'], 20));
            onChanged();
          },
        ),
      ],
    );
  }
}

/// Goal sheet: 10 / 20 / 30 / 50 cards a day (server keeps it per course).
Future<void> qsPickGoal(BuildContext context, String lang, int current) async {
  final tr = AppLocalizations.of(context);
  final api = TeachApi(context.read<AppState>().api);
  final picked = await showAppSheet<int>(
    context: context,
    isScrollControlled: true,
    builder: (c) => SingleChildScrollView(
      padding: Gap.screen,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(tr.qsGoalTitle, style: AType.titleLarge.copyWith(fontWeight: FontWeight.w800)),
          const SizedBox(height: Gap.xs),
          Text(tr.qsGoalHint, style: AType.bodyMedium),
          const SizedBox(height: Gap.md),
          for (final g in const [10, 20, 30, 50])
            Padding(
              padding: const EdgeInsets.only(bottom: Gap.sm),
              child: g == current
                  ? DsButton(
                      key: ValueKey('qs-goal-$g'),
                      label: tr.qsGoalCards(ld(c, g)),
                      icon: Icons.check_rounded,
                      expand: true,
                      onPressed: () => Navigator.of(c).pop(g),
                    )
                  : DsButton.secondary(
                      key: ValueKey('qs-goal-$g'),
                      label: tr.qsGoalCards(ld(c, g)),
                      expand: true,
                      onPressed: () => Navigator.of(c).pop(g),
                    ),
            ),
        ],
      ),
    ),
  );
  if (picked == null || picked == current) return;
  try {
    await api.setGoal(lang, picked);
  } catch (e) {
    if (context.mounted) {
      ScaffoldMessenger.of(context)
        ..clearSnackBars()
        ..showSnackBar(SnackBar(content: Text(teachError(tr, e))));
    }
  }
}

/// Due cards one by one (or the given [items], e.g. from the mistakes notebook).
class QsReviewScreen extends StatefulWidget {
  final String lang;
  final List<Map<String, dynamic>>? items;
  const QsReviewScreen({super.key, required this.lang, this.items});
  @override
  State<QsReviewScreen> createState() => _QsReviewScreenState();
}

class _QsReviewScreenState extends State<QsReviewScreen> {
  List<Map<String, dynamic>>? _items;
  Object? _err;
  int _at = 0;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    if (widget.items != null) {
      setState(() => _items = widget.items);
      return;
    }
    try {
      final r = await TeachApi(context.read<AppState>().api).review(widget.lang);
      _items = tList(r['items']);
    } catch (e) {
      _err = e;
    }
    if (mounted) setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final items = _items;
    Widget body;
    if (items == null && _err == null) {
      body = const Center(child: CircularProgressIndicator());
    } else if (items == null) {
      body = Padding(
        padding: Gap.screen,
        child: DsEmptyState(
          icon: Icons.replay_rounded,
          title: teachError(tr, _err!),
          actionKey: const Key('qs-review-retry'),
          actionLabel: tr.ltRetry,
          onAction: _load,
        ),
      );
    } else if (items.isEmpty || _at >= items.length) {
      body = Padding(
        padding: Gap.screen,
        child: DsEmptyState(
          key: const Key('qs-review-done'),
          icon: Icons.check_circle_rounded,
          title: items.isEmpty ? tr.qsReviewNone : tr.qsReviewDone(ld(context, items.length)),
          actionKey: const Key('qs-review-back'),
          actionLabel: tr.ltBackToPath,
          onAction: () => Navigator.of(context).maybePop(),
        ),
      );
    } else {
      body = QuranTeachCard(
        key: ValueKey('qs-review-card-${items[_at]['id']}'),
        lessonId: 'review',
        item: items[_at],
        index: _at,
        count: items.length,
        onProgress: (_) {},
        onNext: () => setState(() => _at++),
      );
    }
    return Scaffold(
      appBar: AppBar(title: Text(widget.items != null ? tr.qsMistakesTitle : tr.qsReviewTitle)),
      body: SafeArea(
        child: Column(
          children: [
            Expanded(child: body),
            Padding(
              padding: const EdgeInsets.fromLTRB(Gap.md, 0, Gap.md, Gap.sm),
              child: Text(tr.qsReviewHow, style: AType.bodySmall.copyWith(color: t.muted)),
            ),
          ],
        ),
      ),
    );
  }
}

/// The mistakes notebook.
class QsMistakesScreen extends StatefulWidget {
  final String lang;
  const QsMistakesScreen({super.key, required this.lang});
  @override
  State<QsMistakesScreen> createState() => _QsMistakesScreenState();
}

class _QsMistakesScreenState extends State<QsMistakesScreen> {
  List<Map<String, dynamic>>? _items;
  Object? _err;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final r = await TeachApi(context.read<AppState>().api).mistakes(widget.lang);
      _items = tList(r['items']);
      _err = null;
    } catch (e) {
      _err = e;
    }
    if (mounted) setState(() {});
  }

  String _what(AppLocalizations tr, Map<String, dynamic> it) => switch ('${it['wrong_mode']}') {
    'write' => tr.qsWrongWrite,
    'speak' => tr.qsWrongSpeak('${it['wrong'] ?? ''}'),
    _ => tr.qsWrongCheck,
  };

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final items = _items;
    return Scaffold(
      appBar: AppBar(title: Text(tr.qsMistakesTitle)),
      body: items == null && _err == null
          ? const Center(child: CircularProgressIndicator())
          : items == null
          ? Padding(
              padding: Gap.screen,
              child: DsEmptyState(
                icon: Icons.menu_book_outlined,
                title: teachError(tr, _err!),
                actionKey: const Key('qs-mistakes-retry'),
                actionLabel: tr.ltRetry,
                onAction: _load,
              ),
            )
          : items.isEmpty
          ? Padding(
              padding: Gap.screen,
              child: DsEmptyState(
                key: const Key('qs-mistakes-empty'),
                icon: Icons.emoji_events_outlined,
                title: tr.qsMistakesNone,
              ),
            )
          : ListView(
              key: const Key('qs-mistakes-list'),
              padding: Gap.screen,
              children: [
                Text(tr.qsMistakesHow, style: AType.bodyMedium.copyWith(color: t.text)),
                const SizedBox(height: Gap.md),
                for (final it in items)
                  Padding(
                    padding: const EdgeInsets.only(bottom: Gap.sm),
                    child: DsCard(
                      key: ValueKey('qs-mistake-${it['id']}'),
                      padding: const EdgeInsets.all(Gap.md),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(
                            '${it['target']}',
                            textDirection: TextDirection.rtl,
                            textAlign: TextAlign.right,
                            maxLines: 3,
                            overflow: TextOverflow.ellipsis,
                            style: AType.bodyLarge.copyWith(
                              fontFamily: kQsArabicFont,
                              fontSize: 30,
                              height: 1.9,
                              color: t.text,
                            ),
                          ),
                          Row(
                            children: [
                              Expanded(
                                child: Text(
                                  '${it['pron_bn']}',
                                  style: AType.bodyLarge.copyWith(color: t.primaryInk, fontWeight: FontWeight.w600),
                                ),
                              ),
                              QsPronReviewChip(human: it['pron_review'] == 'human'),
                            ],
                          ),
                          const SizedBox(height: Gap.xs),
                          Text(_what(tr, it), style: AType.bodyMedium.copyWith(color: t.text)),
                          Text(
                            tr.qsFixes(ld(context, tInt(it['fixes'])), ld(context, tInt(it['fixes_needed'], 3))),
                            style: AType.bodySmall.copyWith(color: t.muted),
                          ),
                        ],
                      ),
                    ),
                  ),
                const SizedBox(height: Gap.sm),
                DsButton(
                  key: const Key('qs-mistakes-practise'),
                  label: tr.qsPractiseNow,
                  icon: Icons.play_arrow_rounded,
                  expand: true,
                  onPressed: () async {
                    await Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => QsReviewScreen(lang: widget.lang, items: items),
                      ),
                    );
                    _load();
                  },
                ),
                const SizedBox(height: Gap.xl),
              ],
            ),
    );
  }
}
