// Assisto Share — the admin "Edit" bottom sheet, built from the card's
// `form` (contract section 5): fields, rule and submit buttons all come from
// the server. The order check here is only a HINT (buy_levels: stop < entry <
// target; sell_levels: target < entry < stop; all > 0); the server is the
// judge and its 400 `errors` are shown under each field.
import 'package:flutter/material.dart';

import '../l10n/app_localizations.dart';
import '../theme.dart';
import '../widgets/app_sheet.dart';
import '../widgets/local_counter.dart';
import '../widgets/notif_models.dart' show notifLocalizeDigits;
import 'share_api.dart';
import 'share_card.dart';

/// Sends one submit (`save_approve` | `save` | ...) with the typed values.
typedef ShareFormSend = Future<ShareResult> Function(
    String submitId, Map<String, dynamic> values);

/// Plain ASCII text for a field's starting value ("" when unset).
String shareValueText(dynamic v) {
  if (v == null) return '';
  if (v is num) {
    final s = v.toStringAsFixed(6);
    return s.contains('.') ? s.replaceFirst(RegExp(r'\.?0+$'), '') : s;
  }
  return '$v';
}

/// Opens the sheet; returns the final server answer (200 / 409 / 403 ...),
/// or null when the admin closed it without a decision.
Future<ShareResult?> showShareEditSheet(BuildContext context,
        {required ShareForm form, required ShareFormSend send}) =>
    showAppSheet<ShareResult>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      useSafeArea: true,
      builder: (_) => ShareEditSheet(form: form, send: send),
    );

class ShareEditSheet extends StatefulWidget {
  final ShareForm form;
  final ShareFormSend send;
  const ShareEditSheet({super.key, required this.form, required this.send});

  @override
  State<ShareEditSheet> createState() => _ShareEditSheetState();
}

class _ShareEditSheetState extends State<ShareEditSheet> {
  // starting values in the UI's digits (Bangla digits in Bangla); the
  // parser reads both
  late final Map<String, TextEditingController> _c = {
    for (final f in widget.form.fields)
      f.key: TextEditingController(
          text: f.isNumber
              ? notifLocalizeDigits(context, shareValueText(f.value))
              : shareValueText(f.value)),
  };
  bool _touched = false;
  String? _busy; // submit id in flight
  String _sheetError = '';
  bool _offline = false;
  String? _lastSubmit;
  Map<String, String> _serverErrors = {};

  @override
  void dispose() {
    for (final c in _c.values) {
      c.dispose();
    }
    super.dispose();
  }

  bool get _bn => Localizations.localeOf(context).languageCode == 'bn';

  double? _num(String key) {
    final c = _c[key];
    return c == null ? null : parseLocalNumber(c.text);
  }

  bool get _hasLevels =>
      _c.containsKey('entry') && _c.containsKey('stop_loss') && _c.containsKey('target');

  /// The local error under [f], or null.
  String? _fieldError(AppLocalizations t, ShareFormField f) {
    final server = _serverErrors[f.key];
    if (server != null) return server;
    if (!_touched) return null;
    final txt = _c[f.key]!.text.trim();
    if (txt.isEmpty) return f.required ? t.shareFieldRequired : null;
    if (f.isNumber) {
      final n = parseLocalNumber(txt);
      if (n == null) return t.shareFieldNotNumber;
      if (n <= 0 && _hasLevels &&
          const {'entry', 'stop_loss', 'target'}.contains(f.key)) {
        return t.shareFieldPositive;
      }
    }
    return null;
  }

  /// The rule hint shown above the buttons, or null.
  String? _ruleError(AppLocalizations t) {
    if (!_touched || !_hasLevels) return null;
    return switch (checkLevels(
        widget.form.rule, _num('entry'), _num('stop_loss'), _num('target'))) {
      LevelProblem.buyOrder => t.shareRuleBuy,
      LevelProblem.sellOrder => t.shareRuleSell,
      _ => null,
    };
  }

  bool _valid(AppLocalizations t) =>
      widget.form.fields.every((f) => _fieldError(t, f) == null) &&
      _ruleError(t) == null;

  Future<void> _submit(String id) async {
    if (_busy != null) return; // double tap
    final t = AppLocalizations.of(context);
    setState(() {
      _touched = true;
      _serverErrors = {};
    });
    if (!_valid(t)) return;
    final values = <String, dynamic>{
      for (final f in widget.form.fields)
        f.key: f.isNumber
            ? _num(f.key)
            : _c[f.key]!.text.trim(),
    }..removeWhere((k, v) => v == null);
    setState(() {
      _busy = id;
      _lastSubmit = id;
      _sheetError = '';
      _offline = false;
    });
    final r = await widget.send(id, values);
    if (!mounted) return;
    if (r.status == 400) {
      final errs = <String, String>{};
      final e = r.body['errors'];
      if (e is Map) {
        e.forEach((k, v) {
          final m = v is Map ? v.map((a, b) => MapEntry('$a', b)) : <String, dynamic>{};
          final s = v is String ? v : '${m[_bn ? 'bn' : 'en'] ?? m['en'] ?? m['bn'] ?? ''}';
          if (s.trim().isNotEmpty) errs['$k'] = s.trim();
        });
      }
      setState(() {
        _busy = null;
        _serverErrors = errs;
        _sheetError = r.message(_bn).isNotEmpty ? r.message(_bn) : t.shareErrGeneric;
      });
      return;
    }
    if (r.offline) {
      setState(() {
        _busy = null;
        _offline = true;
        _sheetError = t.shareErrOffline;
      });
      return;
    }
    Navigator.of(context).pop(r);
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final bn = _bn;
    final title = widget.form.title(bn);
    final rule = _ruleError(t);
    final submits = widget.form.submit.isNotEmpty
        ? widget.form.submit
        : const [
            ShareAction(id: 'save_approve', type: 'post', style: 'primary'),
            ShareAction(id: 'save', type: 'post', style: 'secondary'),
          ];
    String submitLabel(ShareAction a) {
      final l = a.label(bn);
      if (l.isNotEmpty) return l;
      return a.id == 'save_approve' ? t.shareSaveApprove : t.shareSaveOnly;
    }

    return Padding(
      padding: EdgeInsets.only(
          left: Gap.lg,
          right: Gap.lg,
          bottom: MediaQuery.viewInsetsOf(context).bottom + Gap.lg),
      child: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(title.isEmpty ? t.shareEditTitle : title,
                style: Theme.of(context).textTheme.titleLarge),
            if (widget.form.rule == 'buy_levels' || widget.form.rule == 'sell_levels') ...[
              const SizedBox(height: Gap.xs),
              Text(widget.form.rule == 'sell_levels' ? t.shareRuleSell : t.shareRuleBuy,
                  style: _ts(context, color: scheme.onSurfaceVariant)),
            ],
            const SizedBox(height: Gap.md),
            for (final f in widget.form.fields)
              Padding(
                padding: const EdgeInsets.only(bottom: Gap.md),
                child: TextField(
                  key: ValueKey('share-edit-${f.key}'),
                  controller: _c[f.key],
                  enabled: _busy == null,
                  keyboardType: f.isNumber
                      ? const TextInputType.numberWithOptions(decimal: true)
                      : TextInputType.multiline,
                  maxLines: f.isNumber ? 1 : 3,
                  minLines: 1,
                  maxLength: f.maxLength,
                  buildCounter: localCounter, // Bangla digits in the counter
                  onChanged: (_) => setState(() => _serverErrors.remove(f.key)),
                  decoration: InputDecoration(
                    labelText: f.label(bn),
                    border: const OutlineInputBorder(),
                    errorText: _fieldError(t, f),
                    errorMaxLines: 3,
                  ),
                ),
              ),
            for (final msg in [if (rule != null) rule, if (_sheetError.isNotEmpty) _sheetError])
              Padding(
                padding: const EdgeInsets.only(bottom: Gap.sm),
                child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Icon(Icons.error_outline_rounded, size: 18, color: scheme.error),
                  const SizedBox(width: Gap.xs),
                  Expanded(
                    child: Text(msg,
                        key: ValueKey(msg == rule ? 'share-edit-hint' : 'share-edit-error'),
                        style: _ts(context, color: scheme.error)),
                  ),
                ]),
              ),
            if (_offline && _lastSubmit != null)
              Align(
                alignment: AlignmentDirectional.centerStart,
                child: TextButton.icon(
                  key: const ValueKey('share-edit-retry'),
                  onPressed: () => _submit(_lastSubmit!),
                  icon: const Icon(Icons.refresh_rounded),
                  label: Text(t.shareTryAgain),
                ),
              ),
            const SizedBox(height: Gap.xs),
            for (final a in submits) ...[
              _SubmitButton(
                key: ValueKey('share-edit-${a.id}'),
                primary: a.style == 'primary',
                busy: _busy == a.id,
                enabled: _busy == null && !a.disabled,
                label: submitLabel(a),
                onPressed: () => _submit(a.id),
              ),
              const SizedBox(height: Gap.sm),
            ],
          ],
        ),
      ),
    );
  }
}

class _SubmitButton extends StatelessWidget {
  final bool primary;
  final bool busy;
  final bool enabled;
  final String label;
  final VoidCallback onPressed;
  const _SubmitButton(
      {super.key,
      required this.primary,
      required this.busy,
      required this.enabled,
      required this.label,
      required this.onPressed});

  @override
  Widget build(BuildContext context) {
    final child = busy
        ? const SizedBox(
            width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
        : Text(label, textAlign: TextAlign.center);
    return primary
        ? FilledButton(onPressed: enabled ? onPressed : null, child: child)
        : OutlinedButton(onPressed: enabled ? onPressed : null, child: child);
  }
}

/// Text style from the theme's body text (design-system rule: no raw text
/// styles), with only the given overrides.
TextStyle _ts(BuildContext context, {double? fontSize, FontWeight? fontWeight, Color? color}) =>
    Theme.of(context).textTheme.bodyMedium!
        .copyWith(fontSize: fontSize, fontWeight: fontWeight, color: color);
