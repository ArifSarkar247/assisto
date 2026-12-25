/// quranshikhi — entry to the step-by-step Quran Shikhi course on the teaching
/// engine (Qaida -> harakat -> tajweed -> short surahs + full recitation),
/// from the Quran Shikhi home. Opens the course path only for LIVE levels
/// (complete + validated on the server); otherwise an honest line — never an
/// empty screen. Free, no ads.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../../ds/ds.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../safety/ad_block_context.dart' show AdBlockedState;
import '../../../../state.dart';
import '../../../../theme.dart';
import '../teach_api.dart';
import '../teach_path_screen.dart' show TeachPathScreen;

const String kQsLang = 'qur';

/// The card on the Quran Shikhi home.
class QsCourseEntryCard extends StatelessWidget {
  const QsCourseEntryCard({super.key});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    return DsCard(
      key: const Key('qs-entry-card'),
      onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const QsEntryScreen())),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.route_rounded, color: t.primary),
              const SizedBox(width: Gap.sm),
              Expanded(
                child: Text(
                  tr.qsEntryTitle,
                  style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800, color: t.text),
                ),
              ),
            ],
          ),
          const SizedBox(height: Gap.xs),
          Text(tr.qsEntrySteps, style: AType.bodyMedium.copyWith(color: t.text)),
          const SizedBox(height: Gap.xs),
          Text(tr.qsEntryPractice, style: AType.bodySmall.copyWith(color: t.muted)),
          const SizedBox(height: Gap.sm),
          DsButton(
            key: const Key('qs-entry-open'),
            label: tr.qsEntryOpen,
            icon: Icons.play_arrow_rounded,
            onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const QsEntryScreen())),
          ),
        ],
      ),
    );
  }
}

class QsEntryScreen extends StatefulWidget {
  const QsEntryScreen({super.key});
  @override
  State<QsEntryScreen> createState() => _QsEntryScreenState();
}

/// Holds the app-wide "no ad" switch for as long as the course is open (the
/// path and every lesson / test pushed from it): no ads on Quran screens.
class _QsEntryScreenState extends State<QsEntryScreen> with AdBlockedState<QsEntryScreen> {
  List<String>? _levels;
  Object? _err;
  bool _done = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _done = false;
      _err = null;
    });
    try {
      final c = await TeachApi(context.read<AppState>().api).catalog();
      _levels = [];
      for (final course in tList(c['courses'])) {
        if (course['lang'] == kQsLang) {
          _levels = [for (final l in tList(course['levels'])) '${l['id']}'];
        }
      }
    } catch (e) {
      _err = e;
    }
    if (mounted) setState(() => _done = true);
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    if (!_done) return const Scaffold(body: Center(child: CircularProgressIndicator()));
    final lv = _levels;
    if (lv != null && lv.isNotEmpty) return TeachPathScreen(lang: kQsLang, level: lv.first, levels: lv);
    return Scaffold(
      appBar: AppBar(title: Text(tr.qsEntryTitle)),
      body: Padding(
        padding: Gap.screen,
        child: DsEmptyState(
          key: const Key('qs-entry-empty'),
          icon: Icons.menu_book_outlined,
          title: _err != null ? teachError(tr, _err!) : tr.qsNotLiveYet,
          actionKey: const Key('qs-entry-retry'),
          actionLabel: tr.ltRetry,
          onAction: _load,
        ),
      ),
    );
  }
}
