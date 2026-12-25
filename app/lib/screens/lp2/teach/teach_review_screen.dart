/// lpteach — REVIEW (spaced repetition, mockup 60) and MISTAKES NOTEBOOK
/// (mockup 61). Review = the cards the server says are due today, one lesson
/// card each (meaning check counts for the daily goal; right = the card moves
/// up a box, wrong = back to today + into the notebook). The notebook lists
/// every card the learner got wrong, what they wrote, and how many right
/// reviews in a row are still needed to clear it.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../ds/ds.dart';
import '../../../l10n/app_localizations.dart';
import '../../../state.dart';
import '../../../theme.dart';
import '../../../widgets/local_digits.dart';
import '../lp_ui.dart' show LpAdExit;
import 'teach_api.dart';
import 'teach_lesson_screen.dart' show TeachCard;

class TeachReviewScreen extends StatefulWidget {
  final String lang;

  /// Practise these cards instead of the due list (from the notebook).
  final List<Map<String, dynamic>>? items;
  const TeachReviewScreen({super.key, this.lang = 'de', this.items});

  @override
  State<TeachReviewScreen> createState() => _TeachReviewScreenState();
}

class _TeachReviewScreenState extends State<TeachReviewScreen> {
  List<Map<String, dynamic>> _items = const [];
  int _due = 0;
  int _at = 0;
  Object? _err;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    if (widget.items != null) {
      _items = widget.items!;
      _due = _items.length;
      setState(() => _loading = false);
      return;
    }
    try {
      final r = await TeachApi(context.read<AppState>().api).review(widget.lang);
      _items = tList(r['items']);
      _due = tInt(r['due'], _items.length);
    } catch (e) {
      _err = e;
    }
    if (mounted) setState(() => _loading = false);
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    Widget body;
    if (_loading) {
      body = const Center(child: CircularProgressIndicator());
    } else if (_err != null) {
      body = Padding(
        padding: Gap.screen,
        child: DsEmptyState(icon: Icons.replay_rounded, title: teachError(tr, _err!)),
      );
    } else if (_items.isEmpty) {
      body = Padding(
        padding: Gap.screen,
        child: DsEmptyState(
          key: const Key('lt-review-empty'),
          icon: Icons.event_available_rounded,
          title: tr.ltReviewNothingDue,
          benefit: tr.ltReviewHow,
        ),
      );
    } else if (_at >= _items.length) {
      body = LpAdExit(
        child: ListView(
          padding: Gap.screen,
          children: [
            const SizedBox(height: Gap.xl),
            Icon(Icons.task_alt_rounded, size: 64, color: Brand.success),
            const SizedBox(height: Gap.md),
            Text(
              tr.ltReviewDone(ld(context, _items.length)),
              key: const Key('lt-review-done'),
              textAlign: TextAlign.center,
              style: AType.headlineSmall.copyWith(fontWeight: FontWeight.w800, color: t.text),
            ),
            const SizedBox(height: Gap.sm),
            Text(
              tr.ltReviewHow,
              textAlign: TextAlign.center,
              style: AType.bodyMedium.copyWith(color: t.muted),
            ),
            const SizedBox(height: Gap.lg),
            DsButton(label: tr.ltBackToPath, expand: true, onPressed: () => Navigator.of(context).maybePop()),
          ],
        ),
      );
    } else {
      final it = _items[_at];
      body = TeachCard(
        key: ValueKey('lt-review-${it['id']}-$_at'),
        lessonId: 'review',
        item: it,
        locale: ltTtsLocale(widget.lang),
        sttLocale: ltSttLocale(widget.lang),
        index: _at,
        count: _items.length,
        onProgress: (_) {},
        onNext: () => setState(() => _at++),
      );
    }
    return Scaffold(
      appBar: AppBar(
        // one source: the title counts the cards of THIS session (the same list
        // the card counter walks); more due cards come in the next session
        title: Text(widget.items != null ? tr.ltPracticeMistakes : tr.ltReviewTitle(ld(context, _items.length))),
        bottom: _items.isEmpty
            ? null
            : PreferredSize(
                preferredSize: const Size.fromHeight(6),
                child: LinearProgressIndicator(value: (_at.clamp(0, _items.length)) / _items.length, minHeight: 6),
              ),
      ),
      body: SafeArea(child: body),
    );
  }
}

class TeachMistakesScreen extends StatefulWidget {
  final String lang;
  const TeachMistakesScreen({super.key, this.lang = 'de'});

  @override
  State<TeachMistakesScreen> createState() => _TeachMistakesScreenState();
}

class _TeachMistakesScreenState extends State<TeachMistakesScreen> {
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
    } catch (e) {
      _err = e;
    }
    if (mounted) setState(() {});
  }

  String _mode(AppLocalizations tr, String m) => switch (m) {
    'write' => tr.ltMistakeWrite,
    'speak' => tr.ltMistakeSpeak,
    _ => tr.ltMistakeMeaning,
  };

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final items = _items;
    return Scaffold(
      appBar: AppBar(title: Text(tr.ltMistakesTitle)),
      body: items == null
          ? (_err == null
                ? const Center(child: CircularProgressIndicator())
                : Padding(
                    padding: Gap.screen,
                    child: DsEmptyState(icon: Icons.error_outline_rounded, title: teachError(tr, _err!)),
                  ))
          : items.isEmpty
          ? Padding(
              padding: Gap.screen,
              child: DsEmptyState(
                key: const Key('lt-mistakes-empty'),
                icon: Icons.verified_rounded,
                title: tr.ltMistakesEmpty,
                benefit: tr.ltMistakesHow,
              ),
            )
          : ListView(
              padding: Gap.screen,
              children: [
                Text(tr.ltMistakesHow, style: AType.bodyMedium.copyWith(color: t.muted)),
                const SizedBox(height: Gap.md),
                DsButton(
                  key: const Key('lt-mistakes-practice'),
                  label: tr.ltPracticeMistakesN(ld(context, items.length)),
                  icon: Icons.play_arrow_rounded,
                  expand: true,
                  onPressed: () async {
                    await Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => TeachReviewScreen(lang: widget.lang, items: items),
                      ),
                    );
                    if (mounted) _load();
                  },
                ),
                const SizedBox(height: Gap.md),
                for (final it in items)
                  Padding(
                    padding: const EdgeInsets.only(bottom: Gap.sm),
                    child: DsCard(
                      key: ValueKey('lt-mistake-${it['id']}'),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Expanded(
                                child: Text(
                                  '${it['target']}',
                                  style: AType.titleLarge.copyWith(fontWeight: FontWeight.w800, color: t.text),
                                ),
                              ),
                              IconButton(
                                tooltip: tr.ltListen,
                                constraints: const BoxConstraints(minWidth: kMinTap, minHeight: kMinTap),
                                icon: const Icon(Icons.volume_up_rounded),
                                onPressed: () => teachSpeak(context, '${it['target']}', ltTtsLocale(widget.lang)),
                              ),
                            ],
                          ),
                          Text(tr.ltSayBn('${it['pron_bn']}'), style: AType.bodyMedium.copyWith(color: t.primaryInk)),
                          Text('${it['bn']} · ${it['en']}', style: AType.bodyMedium.copyWith(color: t.text)),
                          const SizedBox(height: Gap.xs),
                          Row(
                            children: [
                              Icon(Icons.close_rounded, size: 18, color: Brand.onTint(context, Brand.danger)),
                              const SizedBox(width: Gap.xs),
                              Expanded(
                                child: Text(
                                  '${_mode(tr, '${it['wrong_mode']}')}${'${it['wrong'] ?? ''}'.isNotEmpty && it['wrong'] != 'choice' ? ': ${it['wrong']}' : ''}',
                                  style: AType.bodySmall.copyWith(color: Brand.onTint(context, Brand.danger)),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: Gap.xs),
                          Text(
                            tr.ltFixesLeft(ld(context, tInt(it['fixes'])), ld(context, tInt(it['fixes_needed'], 3))),
                            style: AType.bodySmall.copyWith(color: t.muted),
                          ),
                          const SizedBox(height: Gap.xxs),
                          LinearProgressIndicator(
                            value: tInt(it['fixes']) / tInt(it['fixes_needed'], 3).clamp(1, 99),
                            minHeight: 4,
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
    );
  }
}
