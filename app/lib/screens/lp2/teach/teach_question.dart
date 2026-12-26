/// lpteach — one question (lesson exercise or unit test): choice, listen and
/// choose, true/false, fill the gap, word order, type the sentence. The
/// widget only collects the answer; the server grades it.
library;

import 'package:flutter/material.dart';

import '../../../ds/ds.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme.dart';
import 'teach_api.dart';

class TeachQuestion extends StatefulWidget {
  final Map<String, dynamic> q;
  final String locale; // tts locale, e.g. de-DE
  final Object? answer;
  final ValueChanged<Object?> onAnswer;

  /// After grading: right/wrong colouring (lesson exercises show it at once).
  final bool? correct;
  final bool enabled;
  const TeachQuestion({
    super.key,
    required this.q,
    required this.locale,
    required this.answer,
    required this.onAnswer,
    this.correct,
    this.enabled = true,
  });

  @override
  State<TeachQuestion> createState() => _TeachQuestionState();
}

class _TeachQuestionState extends State<TeachQuestion> {
  late final TextEditingController _text = TextEditingController(
    text: widget.answer is String ? widget.answer as String : '',
  );
  List<String> _built = [];

  @override
  void initState() {
    super.initState();
    if (widget.answer is List) _built = [for (final x in widget.answer as List) '$x'];
  }

  @override
  void dispose() {
    _text.dispose();
    super.dispose();
  }

  String get _id => '${widget.q['id']}';

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final q = widget.q;
    final type = '${q['type']}';
    final tts = '${q['tts'] ?? ''}'.trim();
    final target = '${q['target'] ?? ''}'.trim();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          tl(context, q['prompt']),
          style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700, color: t.text),
        ),
        if (tts.isNotEmpty) ...[
          const SizedBox(height: Gap.sm),
          Wrap(
            spacing: Gap.sm,
            runSpacing: Gap.sm,
            children: [
              DsButton.secondary(
                key: ValueKey('lt-q-play-$_id'),
                label: tr.ltListen,
                icon: Icons.volume_up_rounded,
                onPressed: () =>
                    teachSpeak(context, tts.replaceAll(RegExp(r'^[AB]: ', multiLine: true), ''), widget.locale),
              ),
              DsButton.secondary(
                key: ValueKey('lt-q-slow-$_id'),
                label: tr.ltSlow,
                icon: Icons.slow_motion_video_rounded,
                onPressed: () => teachSpeak(
                  context,
                  tts.replaceAll(RegExp(r'^[AB]: ', multiLine: true), ''),
                  widget.locale,
                  slow: true,
                ),
              ),
            ],
          ),
        ],
        if (target.isNotEmpty && type != 'gap') ...[
          const SizedBox(height: Gap.sm),
          Text(
            target,
            style: AType.titleLarge.copyWith(fontWeight: FontWeight.w700, color: t.text),
          ),
        ],
        const SizedBox(height: Gap.md),
        ..._answerArea(context, type, target),
      ],
    );
  }

  List<Widget> _answerArea(BuildContext context, String type, String target) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    switch (type) {
      case 'mcq':
      case 'listen_mcq':
        final opts = (widget.q['options'] as List?) ?? const [];
        return [
          for (var i = 0; i < opts.length; i++)
            Padding(
              padding: const EdgeInsets.only(bottom: Gap.sm),
              child: _Choice(
                key: ValueKey('lt-q-$_id-opt-$i'),
                text: '${opts[i]}',
                selected: widget.answer == i,
                correct: widget.answer == i ? widget.correct : null,
                onTap: widget.enabled ? () => widget.onAnswer(i) : null,
              ),
            ),
        ];
      case 'tf':
        return [
          Row(
            children: [
              Expanded(
                child: _Choice(
                  key: ValueKey('lt-q-$_id-true'),
                  text: tr.ltTrue,
                  selected: widget.answer == true,
                  correct: widget.answer == true ? widget.correct : null,
                  onTap: widget.enabled ? () => widget.onAnswer(true) : null,
                ),
              ),
              const SizedBox(width: Gap.sm),
              Expanded(
                child: _Choice(
                  key: ValueKey('lt-q-$_id-false'),
                  text: tr.ltFalse,
                  selected: widget.answer == false,
                  correct: widget.answer == false ? widget.correct : null,
                  onTap: widget.enabled ? () => widget.onAnswer(false) : null,
                ),
              ),
            ],
          ),
        ];
      case 'order':
        final tokens = [for (final x in (widget.q['tokens'] as List?) ?? const []) '$x'];
        final left = [...tokens];
        for (final b in _built) {
          left.remove(b);
        }
        return [
          Container(
            key: ValueKey('lt-q-$_id-built'),
            constraints: const BoxConstraints(minHeight: 56),
            padding: const EdgeInsets.all(Gap.sm),
            decoration: BoxDecoration(
              color: t.inputFill,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(
                color: widget.correct == null
                    ? t.border
                    : widget.correct!
                    ? Brand.success
                    : Brand.danger,
                width: 1.5,
              ),
            ),
            child: Wrap(
              spacing: Gap.xs,
              runSpacing: Gap.xs,
              children: [
                if (_built.isEmpty) Text(tr.ltOrderHint, style: AType.bodyMedium.copyWith(color: t.muted)),
                for (var i = 0; i < _built.length; i++)
                  InputChip(
                    label: Text(_built[i]),
                    onPressed: widget.enabled
                        ? () {
                            setState(() => _built.removeAt(i));
                            widget.onAnswer(_built.isEmpty ? null : [..._built]);
                          }
                        : null,
                  ),
              ],
            ),
          ),
          const SizedBox(height: Gap.sm),
          Wrap(
            spacing: Gap.xs,
            runSpacing: Gap.xs,
            children: [
              for (var i = 0; i < left.length; i++)
                ActionChip(
                  key: ValueKey('lt-q-$_id-tok-${left[i]}'),
                  label: Text(left[i]),
                  onPressed: widget.enabled
                      ? () {
                          setState(() => _built.add(left[i]));
                          widget.onAnswer([..._built]);
                        }
                      : null,
                ),
            ],
          ),
        ];
      default: // gap | type
        return [
          if (type == 'gap')
            Padding(
              padding: const EdgeInsets.only(bottom: Gap.sm),
              child: Text(
                target.replaceAll('___', ' ______ '),
                style: AType.titleLarge.copyWith(fontWeight: FontWeight.w700, color: t.text),
              ),
            ),
          TextField(
            key: ValueKey('lt-q-$_id-text'),
            controller: _text,
            enabled: widget.enabled,
            autocorrect: false,
            enableSuggestions: false,
            textCapitalization: TextCapitalization.sentences,
            decoration: InputDecoration(
              hintText: type == 'gap' ? tr.ltGapHint : tr.ltTypeHint(ltInLang(tr, ltLangOf(widget.locale))),
              suffixIcon: widget.correct == null
                  ? null
                  : Icon(
                      widget.correct! ? Icons.check_circle_rounded : Icons.cancel_rounded,
                      color: widget.correct! ? Brand.success : Brand.danger,
                    ),
            ),
            onChanged: (v) => widget.onAnswer(v.trim().isEmpty ? null : v),
          ),
          const SizedBox(height: Gap.xs),
          Text(tr.ltUmlautHint, style: AType.bodySmall.copyWith(color: t.muted)),
        ];
    }
  }
}

class _Choice extends StatelessWidget {
  final String text;
  final bool selected;
  final bool? correct;
  final VoidCallback? onTap;
  const _Choice({super.key, required this.text, required this.selected, required this.correct, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context).colorScheme.ds;
    final c = correct == null
        ? (selected ? t.primary : t.border)
        : correct!
        ? Brand.success
        : Brand.danger;
    return Semantics(
      selected: selected,
      button: true,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Container(
          constraints: const BoxConstraints(minHeight: kMinTap),
          padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.sm),
          decoration: BoxDecoration(
            color: selected ? c.withValues(alpha: 0.12) : t.card,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: c, width: selected ? 2 : 1),
          ),
          child: Row(
            children: [
              Expanded(
                child: Text(
                  text,
                  style: AType.bodyLarge.copyWith(color: t.text, fontWeight: selected ? FontWeight.w700 : null),
                ),
              ),
              if (correct != null && selected)
                Icon(correct! ? Icons.check_circle_rounded : Icons.cancel_rounded, color: c),
            ],
          ),
        ),
      ),
    );
  }
}
