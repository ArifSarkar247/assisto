/// quranshikhi — BUILD IT (write practice for Quran words and ayat): the
/// server sends the pieces shuffled (letters with their marks for a word,
/// words for an ayah; a pause mark stays with its word). The learner taps
/// them in order, right to left; the server compares with the exact Tanzil
/// order. No typing of Quran text, nothing changed.
library;

import 'package:flutter/material.dart';

import '../../../../ds/ds.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme.dart';
import 'qs_trace.dart' show kQsArabicFont;

class QsTileBuilder extends StatefulWidget {
  final List<String> tiles;
  final bool busy;
  final bool? ok;
  final ValueChanged<List<String>> onSubmit;
  const QsTileBuilder({super.key, required this.tiles, required this.onSubmit, this.busy = false, this.ok});

  @override
  State<QsTileBuilder> createState() => _QsTileBuilderState();
}

class _QsTileBuilderState extends State<QsTileBuilder> {
  final List<int> _picked = [];

  @override
  void didUpdateWidget(covariant QsTileBuilder old) {
    super.didUpdateWidget(old);
    if (old.tiles.join('\u0001') != widget.tiles.join('\u0001')) _picked.clear();
  }

  Widget _chip(BuildContext context, int i, {required bool placed}) {
    final t = Theme.of(context).colorScheme.ds;
    final text = widget.tiles[i];
    return Semantics(
      button: true,
      label: text,
      child: InkWell(
        key: ValueKey(placed ? 'qs-tile-placed-$i' : 'qs-tile-$i'),
        borderRadius: BorderRadius.circular(12),
        onTap: widget.busy
            ? null
            : () => setState(() {
                if (placed) {
                  _picked.remove(i);
                } else {
                  _picked.add(i);
                }
              }),
        child: Container(
          constraints: const BoxConstraints(minHeight: kMinTap, minWidth: kMinTap),
          padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.xs),
          decoration: BoxDecoration(
            color: placed ? t.primarySoft : t.card,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: placed ? t.primary : t.border),
          ),
          child: Text(
            text,
            textDirection: TextDirection.rtl,
            style: AType.bodyLarge.copyWith(fontFamily: kQsArabicFont, fontSize: 26, height: 1.7, color: t.text),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final left = [
      for (var i = 0; i < widget.tiles.length; i++)
        if (!_picked.contains(i)) i,
    ];
    final ok = widget.ok;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(tr.qsTilesHint, style: AType.bodyMedium.copyWith(color: t.text)),
        const SizedBox(height: Gap.sm),
        Container(
          key: const Key('qs-tiles-answer'),
          constraints: const BoxConstraints(minHeight: 64),
          padding: const EdgeInsets.all(Gap.sm),
          decoration: BoxDecoration(
            color: t.cardAlt,
            borderRadius: BorderRadius.circular(14),
            border: Border.all(
              color: ok == null ? t.border : (ok ? Brand.success : Brand.danger),
              width: ok == null ? 1 : 2,
            ),
          ),
          child: Wrap(
            textDirection: TextDirection.rtl,
            spacing: Gap.xs,
            runSpacing: Gap.xs,
            children: [for (final i in _picked) _chip(context, i, placed: true)],
          ),
        ),
        const SizedBox(height: Gap.sm),
        Wrap(
          textDirection: TextDirection.rtl,
          spacing: Gap.xs,
          runSpacing: Gap.xs,
          children: [for (final i in left) _chip(context, i, placed: false)],
        ),
        const SizedBox(height: Gap.sm),
        Row(
          children: [
            Expanded(
              child: DsButton.secondary(
                key: const Key('qs-tiles-reset'),
                label: tr.qsTraceClear,
                icon: Icons.refresh_rounded,
                onPressed: _picked.isEmpty || widget.busy ? null : () => setState(_picked.clear),
              ),
            ),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: DsButton(
                key: const Key('qs-tiles-check'),
                label: tr.ltCheck,
                icon: Icons.check_rounded,
                busy: widget.busy,
                onPressed: left.isNotEmpty ? null : () => widget.onSubmit([for (final i in _picked) widget.tiles[i]]),
              ),
            ),
          ],
        ),
        if (ok != null) ...[
          const SizedBox(height: Gap.xs),
          Text(
            ok ? tr.qsTilesRight : tr.qsTilesWrong,
            key: const Key('qs-tiles-result'),
            style: AType.bodyMedium.copyWith(color: Brand.onTint(context, ok ? Brand.success : Brand.danger)),
          ),
        ],
      ],
    );
  }
}
