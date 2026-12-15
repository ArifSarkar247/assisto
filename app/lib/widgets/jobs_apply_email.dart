import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';

import '../l10n/app_localizations.dart';
import '../theme.dart';
import 'app_sheet.dart';

/// e2e-27-34 (board row 27): "Apply by email" — the application goes from
/// the USER'S OWN email app (their address, their Sent folder; the employer
/// replies to them). Assisto never sends it and never auto-applies: the
/// sheet prepares To / Subject / Message (the employer address is read from
/// the job text; the tailored cover letter is used when there is one), opens
/// the email app, then asks whether it was sent. No email app -> the message
/// is copied and the user is told so. Zero Bangla literals.
class JobsApplyEmail {
  static final _email = RegExp(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)+');

  /// The first email address in a job text, or ''.
  static String emailIn(String text) => _email.firstMatch(text)?.group(0) ?? '';

  static bool validEmail(String s) {
    final m = _email.firstMatch(s.trim());
    return m != null && m.group(0) == s.trim();
  }

  /// `mailto:` with RFC 6068 percent-encoding (a space stays %20, never '+').
  static Uri mailto(String to, String subject, String body) => Uri.parse(
      'mailto:${to.trim()}?subject=${Uri.encodeComponent(subject)}&body=${Uri.encodeComponent(body)}');

  /// Shows the sheet; returns the address when the user says it was SENT.
  static Future<String?> show(BuildContext context,
      {required String title, required String company, required String jd, String coverLetter = ''}) async {
    final t = AppLocalizations.of(context);
    final to = await showAppSheet<String>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _ApplySheet(
        to: emailIn(jd),
        subject: t.jh27ApplySubjectText(title),
        body: coverLetter.trim().isNotEmpty
            ? coverLetter.trim()
            : t.jh27ApplyBodyText(title, company.trim().isEmpty ? t.jh27ApplyYourOrg : company.trim()),
      ),
    );
    if (to == null || !context.mounted) return null;
    final sent = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        scrollable: true,
        title: Text(t.jh27ApplySentAsk),
        content: Text(t.jh27ApplySentHelp),
        actions: [
          TextButton(
              key: const ValueKey('jh-apply-sent-no'),
              onPressed: () => Navigator.pop(c, false),
              child: Text(t.jh27ApplySentNo)),
          FilledButton(
              key: const ValueKey('jh-apply-sent-yes'),
              onPressed: () => Navigator.pop(c, true),
              child: Text(t.jh27ApplySentYes)),
        ],
      ),
    );
    return sent == true ? to : null;
  }
}

class _ApplySheet extends StatefulWidget {
  const _ApplySheet({required this.to, required this.subject, required this.body});
  final String to, subject, body;
  @override
  State<_ApplySheet> createState() => _ApplySheetState();
}

class _ApplySheetState extends State<_ApplySheet> {
  late final _to = TextEditingController(text: widget.to);
  late final _subject = TextEditingController(text: widget.subject);
  late final _body = TextEditingController(text: widget.body);
  bool _badTo = false;

  @override
  void dispose() {
    _to.dispose();
    _subject.dispose();
    _body.dispose();
    super.dispose();
  }

  Future<void> _open() async {
    final t = AppLocalizations.of(context);
    if (!JobsApplyEmail.validEmail(_to.text)) {
      setState(() => _badTo = true);
      return;
    }
    final to = _to.text.trim();
    var ok = false;
    try {
      ok = await launchUrl(JobsApplyEmail.mailto(to, _subject.text, _body.text),
          mode: LaunchMode.externalApplication);
    } catch (_) {
      ok = false; // reported below: the text is copied and the user is told
    }
    if (!ok) {
      await Clipboard.setData(ClipboardData(text: '$to\n${_subject.text}\n\n${_body.text}'));
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.jh27ApplyNoApp)));
    }
    if (mounted) Navigator.pop(context, to);
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: AppSheetBody(
        primary: FilledButton.icon(
          key: const ValueKey('jh-apply-open'),
          onPressed: _open,
          icon: const Icon(Icons.forward_to_inbox_rounded),
          label: Text(t.jh27ApplyOpen),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, mainAxisSize: MainAxisSize.min, children: [
          Text(t.jh27ApplyEmail, style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: Gap.md),
          TextField(
            key: const ValueKey('jh-apply-to'),
            controller: _to,
            keyboardType: TextInputType.emailAddress,
            onChanged: (_) {
              if (_badTo) setState(() => _badTo = false);
            },
            decoration: InputDecoration(
                labelText: t.jh27ApplyTo,
                errorText: _badTo ? t.jh27ApplyBadEmail : null,
                prefixIcon: const Icon(Icons.alternate_email_rounded)),
          ),
          const SizedBox(height: Gap.sm),
          TextField(
            key: const ValueKey('jh-apply-subject'),
            controller: _subject,
            decoration: InputDecoration(labelText: t.jh27ApplySubject),
          ),
          const SizedBox(height: Gap.sm),
          TextField(
            key: const ValueKey('jh-apply-body'),
            controller: _body,
            minLines: 4,
            maxLines: 10,
            decoration: InputDecoration(labelText: t.jh27ApplyBody, alignLabelWithHint: true),
          ),
          const SizedBox(height: Gap.sm),
          Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Icon(Icons.attach_file_rounded, size: 18, color: scheme.primary),
            const SizedBox(width: Gap.sm),
            Expanded(child: Text(t.jh27ApplyCvHint, style: AType.bodySmall.copyWith(color: scheme.onSurfaceVariant))),
          ]),
        ]),
      ),
    );
  }
}
