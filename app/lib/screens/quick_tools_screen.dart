import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:share_plus/share_plus.dart';

import '../ads/ad_placements.dart' show AdExit, AdExitPlacement;
import '../ads/ad_banner_slot.dart' show AdBannerSlot;
import '../l10n/app_localizations.dart';
import '../theme.dart';
import '../widgets/skeleton.dart';
import '../widgets/quick_tools_engine.dart';
import '../feature_gates.dart' show kShowKeySeams; // lifebar
import '../widgets/confirm_delete.dart'; // lifebar
import '../widgets/local_digits.dart'; // lifebar
import 'package:assisto/widgets/app_sheet.dart';
import '../ds/ds.dart';
import '../feature_flags.dart' show FeatureFlags; // p2tools
import 'daily_tools_screen.dart'; // p2tools

/// QUICK TOOLS (#17, SPEC v2.1 §6, built to ADVANCED §21).
///
/// A small toolbox over entered text: SUMMARISE / FIX GRAMMAR / TRANSLATE /
/// CHANGE TONE / MAKE SHAREABLE. Each is a DETERMINISTIC MOCK transform
/// (`quick_tools_engine.dart`, mirroring `backend/core/logic/quick_tools.py`)
/// labelled honestly "AI-generated — review". Translate is honest: it renders a
/// few known common phrases offline and otherwise shows a "connect an AI key for
/// a real translation" state — it never fabricates a sentence translation. A
/// real provider is key-gated server-side (`core.ai.generate`, Integrations
/// `anthropic`); see up_quickbrief_integration.md.
///
/// Works with NO key. Output can be copied / shared (the user shares it
/// themselves — nothing is auto-sent). Results are mostly stateless; an optional
/// local save keeps a short history.
class QuickToolsScreen extends StatefulWidget {
  const QuickToolsScreen({super.key});
  @override
  State<QuickToolsScreen> createState() => _QuickToolsScreenState();
}

class _QuickToolsScreenState extends State<QuickToolsScreen> {
  final TextEditingController _input = TextEditingController();
  String _action = 'summarise';
  String _tone = 'polite';
  String _direction = 'auto';

  QuickResult? _result;
  bool _translateNeedsKey = false;

  AppLocalizations get t => AppLocalizations.of(context);

  @override
  void dispose() {
    // OWNER ADS FINAL: leaving after a finished task -> exit placement
    AdExit.maybeShow(AdExitPlacement.quickToolExit);
    _input.dispose();
    super.dispose();
  }

  String _actionLabel(String a) {
    switch (a) {
      case 'summarise':
        return t.qtActionSummarise;
      case 'fix_grammar':
        return t.qtActionGrammar;
      case 'translate':
        return t.qtActionTranslate;
      case 'change_tone':
        return t.qtActionTone;
      default:
        return t.qtActionShareable;
    }
  }

  IconData _actionIcon(String a) {
    switch (a) {
      case 'summarise':
        return Icons.short_text_rounded;
      case 'fix_grammar':
        return Icons.spellcheck_rounded;
      case 'translate':
        return Icons.translate_rounded;
      case 'change_tone':
        return Icons.tune_rounded;
      default:
        return Icons.ios_share_rounded;
    }
  }

  String _toneLabel(String v) {
    switch (v) {
      case 'polite':
        return t.qtTonePolite;
      case 'shorter':
        return t.qtToneShorter;
      case 'warmer':
        return t.qtToneWarmer;
      case 'firmer':
        return t.qtToneFirmer;
      default:
        return t.qtToneFormal;
    }
  }

  String _dirLabel(String v) {
    switch (v) {
      case 'bn2en':
        return t.qtDirBnEn;
      case 'en2bn':
        return t.qtDirEnBn;
      default:
        return t.qtDirAuto;
    }
  }

  String _problemLabel(String key) {
    switch (key) {
      case 'empty_text':
        return t.qtErrEmpty;
      case 'bad_tone':
        return t.qtErrTone;
      case 'bad_direction':
        return t.qtErrDirection;
      default:
        return t.qtErrEmpty;
    }
  }

  /// The common-phrase lookup (English key → localised bn rendering) the offline
  /// translate fallback uses. Sourced from the ARB so no Bangla lives in .dart.
  Map<String, String> _phraseTable() => {
        'hello': t.qtPhraseHello,
        'thank you': t.qtPhraseThankYou,
        'thanks': t.qtPhraseThankYou,
        'good morning': t.qtPhraseGoodMorning,
        'good night': t.qtPhraseGoodNight,
        'how are you': t.qtPhraseHowAreYou,
        'yes': t.qtPhraseYes,
        'no': t.qtPhraseNo,
        'sorry': t.qtPhraseSorry,
        'welcome': t.qtPhraseWelcome,
      };

  /// lifebar: Bangla wrappers for Bangla input (`@@` = the user's text).
  Map<String, String> _bnToneTemplates() => {
        'polite': t.lbWQtTonePoliteBn,
        'warmer': t.lbWQtToneWarmerBn,
        'firmer': t.lbWQtToneFirmerBn,
        'formal': t.lbWQtToneFormalBn,
      };

  /// lifebar: saved results used to be write-only — now listed here with
  /// copy + delete.
  Future<void> _openSaved() async {
    var items = <SavedQuick>[];
    try {
      items = await QuickStore.load();
    } catch (_) {} // best-effort: on-phone convenience copy; the screen already shows the change
    if (!mounted) return;
    await showAppSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (ctx) => StatefulBuilder(builder: (ctx, setSheet) {
        final tt = AppLocalizations.of(ctx);
        if (items.isEmpty) {
          return Padding(
            padding: const EdgeInsets.all(Gap.lg),
            child: StateMessage(
              icon: Icons.bookmark_outline_rounded,
              title: tt.lbWQtSavedEmptyTitle,
              message: tt.lbWQtSavedEmptyBody,
            ),
          );
        }
        return ConstrainedBox(
          constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(ctx).height * 0.8),
          child: ListView(
            shrinkWrap: true,
            padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
            children: [
              Text(tt.lbWQtSavedTitle, style: AType.titleMedium),
              const SizedBox(height: Gap.sm),
              for (final it in items)
                DsCard(padding: const EdgeInsets.all(Gap.md), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text(_actionLabel(it.action),
                          style: AType.labelLarge.copyWith(fontWeight: FontWeight.w700)),
                      if (DateTime.tryParse(it.savedAt) != null)
                        Text(ld(ctx, it.savedAt.substring(0, 10)), style: AType.bodySmall),
                      const SizedBox(height: Gap.xs),
                      SelectableText(it.result),
                      Wrap(spacing: Gap.sm, children: [
                        TextButton.icon(
                          icon: const Icon(Icons.copy_rounded, size: 18),
                          label: Text(tt.copy),
                          onPressed: () async {
                            await Clipboard.setData(ClipboardData(text: it.result));
                            if (ctx.mounted) {
                              ScaffoldMessenger.of(context)
                                  .showSnackBar(SnackBar(content: Text(tt.copied)));
                            }
                          },
                        ),
                        TextButton.icon(
                          icon: const Icon(Icons.delete_outline_rounded, size: 18),
                          label: Text(tt.delete),
                          onPressed: () async {
                            if (!await confirmDelete(ctx, what: it.result)) return;
                            final next = items.where((e) => e.id != it.id).toList();
                            try {
                              await QuickStore.save(next);
                            } catch (_) {} // best-effort: on-phone convenience copy; the screen already shows the change
                            setSheet(() => items = next);
                          },
                        ),
                      ]),
                    ])),
            ],
          ),
        );
      }),
    );
  }

  void _run() {
    FocusScope.of(context).unfocus();
    final problems = validateQuick(_action, _input.text,
        tone: _tone, direction: _direction);
    if (problems.isNotEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(_problemLabel(problems.first))));
      return;
    }
    final r = runQuick(_action, _input.text,
        tone: _tone,
        direction: _direction,
        phraseTable: _phraseTable(),
        toneTemplates: quickHasBangla(_input.text) ? _bnToneTemplates() : const {});
    setState(() {
      _result = r;
      _translateNeedsKey = r.action == 'translate' && r.aiRequired;
    });
    if (r.result.isNotEmpty) AdExit.taskDone(AdExitPlacement.quickToolExit);
  }

  Future<void> _copy() async {
    final text = _result?.result ?? '';
    if (text.isEmpty) return;
    await Clipboard.setData(ClipboardData(text: text));
    if (!mounted) return;
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(t.copied)));
  }

  Future<void> _share() async {
    final text = _result?.result ?? '';
    if (text.isEmpty) return;
    await Clipboard.setData(ClipboardData(text: text));
    await Share.share(text);
  }

  Future<void> _save() async {
    final r = _result;
    if (r == null || r.result.isEmpty) return;
    final now = DateTime.now();
    final list = await QuickStore.load();
    final entry = SavedQuick(
      id: now.microsecondsSinceEpoch.toString(),
      action: r.action,
      source: r.source,
      result: r.result,
      savedAt: now.toIso8601String(),
    );
    await QuickStore.save([entry, ...list]);
    if (!mounted) return;
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(t.saved)));
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      // banners-everywhere (owner 26 Oct): one bottom banner, Free only
      bottomNavigationBar: const AdBannerSlot(screen: 'quick_tools'),
      appBar: AppBar(title: Text(t.qtTitle), actions: [
        // p2tools: the offline calculators live next door (flag daily_tools).
        if (FeatureFlags.instance.isOn('daily_tools'))
          IconButton(
            tooltip: t.dtTitle,
            icon: const Icon(Icons.calculate_rounded),
            onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(
                builder: (_) => const DailyToolsScreen())),
          ),
        IconButton(
          tooltip: t.lbWQtSavedTitle,
          icon: const Icon(Icons.bookmarks_outlined),
          onPressed: _openSaved,
        ),
      ]),
      body: ListView(
        padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.lg, Gap.lg, Gap.lg, Gap.xxl)),
        children: [
          _AiMarker(text: t.f6QtRuleMarker, note: t.qtNeverSends) /* f6: rule-based, not AI */,
          const SizedBox(height: Gap.lg),

          // the text the toolbox works over
          // design-1-batch-c: pick the tool first (big tiles with a symbol,
          // two per row), then the text — before, the tools were uneven
          // chips under the text box and the choice was easy to miss.
          Text(t.dbcQtStepTool,
              style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w800)),
          const SizedBox(height: Gap.sm),
          LayoutBuilder(builder: (context, c) {
            final w = (c.maxWidth - Gap.sm) / 2;
            return Wrap(
              spacing: Gap.sm,
              runSpacing: Gap.sm,
              children: [
                for (final a in kQuickActions)
                  SizedBox(
                    width: w,
                    child: _ToolTile(
                      icon: _actionIcon(a),
                      label: _actionLabel(a),
                      selected: _action == a,
                      onTap: () => setState(() {
                        _action = a;
                        _result = null;
                      }),
                    ),
                  ),
              ],
            );
          }),
          const SizedBox(height: Gap.lg),
          Text(t.dbcQtStepText,
              style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w800)),
          const SizedBox(height: Gap.sm),
          TextField(
            controller: _input,
            maxLines: null,
            minLines: 4,
            decoration: InputDecoration(
              labelText: t.qtInputLabel,
              hintText: t.qtInputHint,
              border: const OutlineInputBorder(),
            ),
          ),

          if (_action == 'change_tone') ...[
            const SizedBox(height: Gap.lg),
            Text(t.qtToneLabel,
                style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w800)),
            const SizedBox(height: Gap.sm),
            Wrap(
              spacing: Gap.sm,
              runSpacing: Gap.sm,
              children: [
                for (final v in kQuickTones)
                  ChoiceChip(
                    label: Text(_toneLabel(v)),
                    selected: _tone == v,
                    onSelected: (_) => setState(() => _tone = v),
                  ),
              ],
            ),
          ],

          if (_action == 'translate') ...[
            const SizedBox(height: Gap.lg),
            Text(t.qtDirLabel,
                style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w800)),
            const SizedBox(height: Gap.sm),
            Wrap(
              spacing: Gap.sm,
              runSpacing: Gap.sm,
              children: [
                for (final v in kQuickDirections)
                  ChoiceChip(
                    label: Text(_dirLabel(v)),
                    selected: _direction == v,
                    onSelected: (_) => setState(() => _direction = v),
                  ),
              ],
            ),
          ],

          const SizedBox(height: Gap.xl),
          FilledButton.icon(
            onPressed: _run,
            // lifebar: rule-based, so no AI sparkle
            icon: const Icon(Icons.play_arrow_rounded, size: 18),
            label: Text(t.qtRun),
          ),

          if (_result != null) ...[
            const SizedBox(height: Gap.xl),
            if (_translateNeedsKey)
              // lifebar: the "add a key in Integrations" text only for staff
              // (kShowKeySeams); users get an honest, doable next step.
              _NeedsKeyCard(
                title: kShowKeySeams ? t.qtTranslateNeedsKeyTitle : t.lbWQtTranslateLimitTitle,
                body: kShowKeySeams ? t.qtTranslateNeedsKeyBody : t.lbWQtTranslateLimitBody,
              )
            else ...[
              Text(t.qtResultLabel,
                  style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w800)),
              const SizedBox(height: Gap.sm),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(Gap.lg),
                decoration: BoxDecoration(
                  color: scheme.ds.cardHighest,
                  borderRadius: BorderRadius.circular(Radii.md),
                ),
                child: SelectableText(
                  _result!.result.isEmpty ? t.qtResultEmpty : _result!.result,
                  style: AType.bodyMedium.copyWith(height: 1.5),
                ),
              ),
              if (_result!.action == 'translate' && _result!.phraseHit) ...[
                const SizedBox(height: Gap.sm),
                Text(t.qtPhraseFallbackNote,
                    style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
              ],
              const SizedBox(height: Gap.lg),
              Row(children: [
                Expanded(
                  child: FilledButton.icon(
                    onPressed: _result!.result.isEmpty ? null : _share,
                    icon: const Icon(Icons.ios_share_rounded, size: 18),
                    label: Text(t.share),
                  ),
                ),
                const SizedBox(width: Gap.sm),
                OutlinedButton.icon(
                  onPressed: _result!.result.isEmpty ? null : _copy,
                  icon: const Icon(Icons.copy_rounded, size: 18),
                  label: Text(t.copy),
                ),
              ]),
              const SizedBox(height: Gap.sm),
              OutlinedButton.icon(
                onPressed: _result!.result.isEmpty ? null : _save,
                icon: const Icon(Icons.bookmark_outline_rounded, size: 18),
                label: Text(t.save),
              ),
            ],
          ],
        ],
      ),
    );
  }
}

/// Honest "AI-generated — review" marker + "Assisto never sends for you" note.
class _AiMarker extends StatelessWidget {
  final String text;
  final String note;
  const _AiMarker({required this.text, required this.note});
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(
        color: scheme.ds.successBg,
        borderRadius: BorderRadius.circular(Radii.sm),
      ),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(Icons.rule_rounded, size: 18, color: scheme.ds.successInk),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(text,
                style: AType.bodySmall.copyWith(color: scheme.ds.successInk, fontWeight: FontWeight.w700, height: 1.4)),
            const SizedBox(height: Gap.xxs),
            Text(note,
                style: AType.bodySmall.copyWith(color: scheme.ds.successInk, height: 1.4)),
          ]),
        ),
      ]),
    );
  }
}

/// Honest key-gated state for a real translation.
class _NeedsKeyCard extends StatelessWidget {
  final String title;
  final String body;
  const _NeedsKeyCard({required this.title, required this.body});
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return StateMessage(
      icon: kShowKeySeams ? Icons.key_rounded : Icons.translate_rounded,
      tint: Brand.warning,
      title: title,
      message: body,
    );
  }
}

/// design-1-batch-c: one tool as a tile (symbol + name), selected = tinted.
class _ToolTile extends StatelessWidget {
  const _ToolTile({required this.icon, required this.label, required this.selected, required this.onTap});
  final IconData icon;
  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final ds = Theme.of(context).colorScheme.ds;
    return Semantics(
      selected: selected,
      button: true,
      child: Material(
        color: selected ? ds.primarySoft : ds.card,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(DsRadius.card),
          side: BorderSide(color: selected ? ds.primaryInk : ds.border, width: selected ? 1.5 : 1),
        ),
        child: InkWell(
          borderRadius: BorderRadius.circular(DsRadius.card),
          onTap: onTap,
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 56),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.sm),
              child: Row(children: [
                Icon(selected ? Icons.check_circle_rounded : icon, size: 20, color: selected ? ds.primaryInk : ds.muted),
                const SizedBox(width: Gap.sm),
                Expanded(
                  child: Text(label,
                      style: AType.bodyMedium.copyWith(
                          color: selected ? ds.primaryInk : ds.text, fontWeight: FontWeight.w700)),
                ),
              ]),
            ),
          ),
        ),
      ),
    );
  }
}
