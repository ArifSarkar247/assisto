// ps-suggest (mockup 82; owner yes with conditions, inbox 031): the consent
// page (shown BEFORE the system notification-access screen), the per-app
// choice, and the "Add a reminder?" confirm. Nothing is saved before the
// user taps "Yes, add". Strings: the bilingual table below (no Bangla glyphs).
import 'package:flutter/material.dart';
import 'package:intl/intl.dart' show DateFormat;

import '../ds/ds.dart';
import '../notiflisten/ai_reply_notif_rules.dart';
import '../theme.dart';
import '../widgets/bn_day_periods.dart' show appDateLocale;
import 'ps_suggest_service.dart';

bool _bn(BuildContext c) => Localizations.localeOf(c).languageCode == 'bn';

String psgStr(BuildContext c, String key) {
  final p = _psgStrings[key];
  if (p == null) return key;
  return _bn(c) ? p[0] : p[1];
}

const Map<String, List<String>> _psgStrings = {
  'psgTitle': ['\u099A\u09CD\u09AF\u09BE\u099F \u09A5\u09C7\u0995\u09C7 \u09AA\u09BF\u098F\u09B8 \u09AA\u09CD\u09B0\u09B8\u09CD\u09A4\u09BE\u09AC', 'PS suggestions from chats'],
  'psgConsentTitle': ['\u099A\u09BE\u09B2\u09C1\u09B0 \u0986\u0997\u09C7 \u099C\u09C7\u09A8\u09C7 \u09A8\u09BF\u09A8', 'Before you turn it on'],
  'psgC1': ['\u0986\u09AA\u09A8\u09BE\u09B0 \u09AC\u09BE\u099B\u09BE \u099A\u09CD\u09AF\u09BE\u099F \u0985\u09CD\u09AF\u09BE\u09AA\u09C7\u09B0 \u09A8\u09CB\u099F\u09BF\u09AB\u09BF\u0995\u09C7\u09B6\u09A8\u09C7 \u09A4\u09BE\u09B0\u09BF\u0996 \u09AC\u09BE \u09B8\u09AE\u09AF\u09BC \u09AA\u09C7\u09B2\u09C7 Assisto \u098F\u0987 \u09AB\u09CB\u09A8\u09C7\u0987 \u098F\u0995\u099F\u09BF \u09AA\u09CD\u09B0\u09B8\u09CD\u09A4\u09BE\u09AC \u09A6\u09C7\u0996\u09BE\u09AC\u09C7: "\u09B0\u09BF\u09AE\u09BE\u0987\u09A8\u09CD\u09A1\u09BE\u09B0 \u09A6\u09C7\u09AC?"', 'When a notification from a chat app you pick mentions a date or time, Assisto shows a proposal on this phone: "Add a reminder?"'],
  'psgC2': ['\u09AE\u09C7\u09B8\u09C7\u099C\u09C7\u09B0 \u09B2\u09C7\u0996\u09BE \u098F\u0987 \u09AB\u09CB\u09A8\u09C7\u0987 \u09AA\u09A1\u09BC\u09BE \u09B9\u09AF\u09BC — \u0995\u0996\u09A8\u09CB \u09B8\u09BE\u09B0\u09CD\u09AD\u09BE\u09B0\u09C7 \u09AF\u09BE\u09AF\u09BC \u09A8\u09BE, \u0995\u09CB\u09A5\u09BE\u0993 \u09B2\u09C7\u0996\u09BE \u09AC\u09BE \u09B8\u0982\u09B0\u0995\u09CD\u09B7\u09A3 \u09B9\u09AF\u09BC \u09A8\u09BE।', 'Messages are read on this phone only — never sent to a server, never logged or stored.'],
  'psgC3': ['\u09AC\u09CD\u09AF\u09BE\u0982\u0995, \u09AC\u09BF\u0995\u09BE\u09B6/\u09A8\u0997\u09A6, OTP, \u099F\u09BE\u0995\u09BE-\u09AA\u09BE\u09A0\u09BE\u09A8\u09CB, SOS \u0993 \u0995\u09B2\u09C7\u09B0 \u09A8\u09CB\u099F\u09BF\u09AB\u09BF\u0995\u09C7\u09B6\u09A8 \u0995\u0996\u09A8\u09CB \u09AA\u09A1\u09BC\u09BE \u09B9\u09AF\u09BC \u09A8\u09BE।', 'Bank, bKash/Nagad, OTP, money-transfer, SOS and call notifications are never read.'],
  'psgC4': ['\u0986\u09AA\u09A8\u09BF "\u09B9\u09CD\u09AF\u09BE\u0981, \u09AF\u09CB\u0997 \u0995\u09B0\u09C1\u09A8" \u09A8\u09BE \u099A\u09BE\u09AA\u09B2\u09C7 \u0995\u09BF\u099B\u09C1\u0987 \u09B8\u09C7\u09AD \u09B9\u09AF\u09BC \u09A8\u09BE। \u0985\u09A8\u09CD\u09AF\u09C7\u09B0 \u09AE\u09C7\u09B8\u09C7\u099C\u09C7\u09B0 \u09B2\u09C7\u0996\u09BE \u09B0\u09BE\u0996\u09BE \u09B9\u09AF\u09BC \u09A8\u09BE।', 'Nothing is saved until you tap "Yes, add". The other person\'s message text is never kept.'],
  'psgC5': ['\u098F\u09B0\u09AA\u09B0 \u09AB\u09CB\u09A8 "\u09A8\u09CB\u099F\u09BF\u09AB\u09BF\u0995\u09C7\u09B6\u09A8 \u0985\u09CD\u09AF\u09BE\u0995\u09CD\u09B8\u09C7\u09B8" \u0985\u09A8\u09C1\u09AE\u09A4\u09BF \u099A\u09BE\u0987\u09AC\u09C7। \u09AF\u09C7\u0995\u09CB\u09A8\u09CB \u09B8\u09AE\u09AF\u09BC \u098F\u0996\u09BE\u09A8 \u09A5\u09C7\u0995\u09C7 \u09AC\u09A8\u09CD\u09A7 \u0995\u09B0\u09A4\u09C7 \u09AA\u09BE\u09B0\u09AC\u09C7\u09A8।', 'Next, your phone will ask for "notification access". You can turn this off here any time.'],
  'psgAgree': ['\u09AC\u09C1\u099D\u09C7\u099B\u09BF, \u099A\u09BE\u09B2\u09C1 \u0995\u09B0\u09A4\u09C7 \u099A\u09BE\u0987', 'I understand, turn it on'],
  'psgNotNow': ['\u098F\u0996\u09A8 \u09A8\u09BE', 'Not now'],
  'psgApps': ['\u0995\u09CB\u09A8 \u0985\u09CD\u09AF\u09BE\u09AA \u09A5\u09C7\u0995\u09C7', 'From which apps'],
  'psgMyCircle': ['\u0986\u09AE\u09BE\u09B0 \u09B8\u09BE\u09B0\u09CD\u0995\u09C7\u09B2', 'My Circle'],
  'psgAccess': ['\u09A8\u09CB\u099F\u09BF\u09AB\u09BF\u0995\u09C7\u09B6\u09A8 \u0985\u09CD\u09AF\u09BE\u0995\u09CD\u09B8\u09C7\u09B8 \u09A6\u09BF\u09A8', 'Allow notification access'],
  'psgOff': ['\u09AC\u09A8\u09CD\u09A7 \u0995\u09B0\u09C1\u09A8 \u0993 \u09B8\u09AE\u09CD\u09AE\u09A4\u09BF \u09AE\u09C1\u099B\u09C1\u09A8', 'Turn off and remove consent'],
  'psgPickOne': ['\u0995\u09AE\u09AA\u0995\u09CD\u09B7\u09C7 \u098F\u0995\u099F\u09BF \u0985\u09CD\u09AF\u09BE\u09AA \u09AC\u09C7\u099B\u09C7 \u09A8\u09BF\u09A8।', 'Pick at least one app.'],
  'psgConfirmTitle': ['\u09B0\u09BF\u09AE\u09BE\u0987\u09A8\u09CD\u09A1\u09BE\u09B0 \u09A6\u09C7\u09AC?', 'Add a reminder?'],
  'psgYes': ['\u09B9\u09CD\u09AF\u09BE\u0981, \u09AF\u09CB\u0997 \u0995\u09B0\u09C1\u09A8', 'Yes, add'],
  'psgNo': ['\u09A8\u09BE', 'No'],
  'psgAdded': ['\u09B0\u09BF\u09AE\u09BE\u0987\u09A8\u09CD\u09A1\u09BE\u09B0 \u09AF\u09CB\u0997 \u09B9\u09AF\u09BC\u09C7\u099B\u09C7।', 'Reminder added.'],
  'psgOpenNote': ['Assisto \u099A\u09BE\u09B2\u09C1 \u09A5\u09BE\u0995\u09B2\u09C7\u0987 \u09AA\u09CD\u09B0\u09B8\u09CD\u09A4\u09BE\u09AC \u0986\u09B8\u09C7।', 'Suggestions come while Assisto is running.'],
};

/// Notification title in the app language (no BuildContext in the service).
String psgConfirmTitleFor(String lang) => (_psgStrings['psgConfirmTitle']!)[lang == 'en' ? 1 : 0];

class PsSuggestSettingsScreen extends StatefulWidget {
  const PsSuggestSettingsScreen({super.key});

  @override
  State<PsSuggestSettingsScreen> createState() => _PsSuggestSettingsScreenState();
}

class _PsSuggestSettingsScreenState extends State<PsSuggestSettingsScreen> {
  bool _loading = true;
  String _consent = '';
  Set<String> _apps = {};

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final s = await PsSuggestService.load();
    _consent = s.consent;
    _apps = s.apps.toSet();
    if (mounted) setState(() => _loading = false);
  }

  Future<void> _agree() async {
    await PsSuggestService.saveConsent(DateTime.now());
    await _load();
  }

  Future<void> _toggle(String slug, bool on) async {
    setState(() => on ? _apps.add(slug) : _apps.remove(slug));
    await PsSuggestService.saveApps([for (final s in AiReplyRules.slugs) if (_apps.contains(s)) s]);
  }

  Future<void> _off() async {
    await PsSuggestService.turnOff();
    if (mounted) Navigator.of(context).maybePop();
  }

  Widget _bullet(IconData icon, String text) => Padding(
        padding: const EdgeInsets.only(bottom: Gap.md),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(icon, size: 22, color: Theme.of(context).colorScheme.primary),
          const SizedBox(width: Gap.md),
          Expanded(child: Text(text, style: AType.bodyLarge)),
        ]),
      );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(psgStr(context, 'psgTitle'))),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _consent.isEmpty
              ? _consentPage(context)
              : _appsPage(context),
    );
  }

  Widget _consentPage(BuildContext context) => ListView(
        key: const ValueKey('psg-consent'),
        padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 120),
        children: [
          Text(psgStr(context, 'psgConsentTitle'), style: AType.titleLarge.copyWith(fontWeight: FontWeight.w700)),
          const SizedBox(height: Gap.md),
          _bullet(Icons.notifications_active_rounded, psgStr(context, 'psgC1')),
          _bullet(Icons.phone_android_rounded, psgStr(context, 'psgC2')),
          _bullet(Icons.block_rounded, psgStr(context, 'psgC3')),
          _bullet(Icons.check_circle_outline_rounded, psgStr(context, 'psgC4')),
          _bullet(Icons.settings_rounded, psgStr(context, 'psgC5')),
          const SizedBox(height: Gap.md),
          DsButton(
              key: const ValueKey('psg-agree'),
              label: psgStr(context, 'psgAgree'),
              expand: true,
              onPressed: _agree),
          TextButton(
              key: const ValueKey('psg-not-now'),
              onPressed: () => Navigator.of(context).maybePop(),
              child: Text(psgStr(context, 'psgNotNow'))),
        ],
      );

  Widget _appsPage(BuildContext context) => ListView(
        key: const ValueKey('psg-apps'),
        padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 120),
        children: [
          Text(psgStr(context, 'psgApps'), style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700)),
          const SizedBox(height: Gap.sm),
          for (final s in AiReplyRules.slugs)
            SwitchListTile(
              key: ValueKey('psg-app-$s'),
              value: _apps.contains(s),
              onChanged: (v) => _toggle(s, v),
              title: Text(s == AiReplyRules.myCircle ? psgStr(context, 'psgMyCircle') : (AiReplyRules.brand[s] ?? s)),
            ),
          const SizedBox(height: Gap.sm),
          if (_apps.isEmpty)
            Text(psgStr(context, 'psgPickOne'), style: AType.bodySmall)
          else
            DsButton.secondary(
                key: const ValueKey('psg-access'),
                label: psgStr(context, 'psgAccess'),
                icon: Icons.settings_rounded,
                onPressed: () => PsSuggestService.bridge.openAccessSettings()),
          const SizedBox(height: Gap.sm),
          Text(psgStr(context, 'psgOpenNote'), style: AType.bodySmall),
          const SizedBox(height: Gap.lg),
          TextButton(key: const ValueKey('psg-off'), onPressed: _off, child: Text(psgStr(context, 'psgOff'))),
        ],
      );
}

/// The confirm: nothing is saved unless "Yes, add" is tapped.
class PsSuggestConfirmSheet extends StatelessWidget {
  final PsProposal proposal;
  final Future<void> Function(PsProposal p) onSave;
  const PsSuggestConfirmSheet({super.key, required this.proposal, required this.onSave});

  @override
  Widget build(BuildContext context) {
    final loc = appDateLocale(context);
    final when = proposal.dateOnly
        ? DateFormat.yMMMEd(loc).format(proposal.when)
        : DateFormat.yMMMEd(loc).add_jm().format(proposal.when);
    return Padding(
      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.lg),
      child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(psgStr(context, 'psgConfirmTitle'), style: AType.titleLarge.copyWith(fontWeight: FontWeight.w700)),
        const SizedBox(height: Gap.sm),
        Text(proposal.title, key: const ValueKey('psg-confirm-title'), style: AType.titleMedium),
        Text(when, key: const ValueKey('psg-confirm-when'), style: AType.bodyMedium),
        const SizedBox(height: Gap.md),
        Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
          DsButton(
              key: const ValueKey('psg-yes'),
              label: psgStr(context, 'psgYes'),
              onPressed: () async {
                await onSave(proposal);
                if (context.mounted) Navigator.of(context).pop(true);
              }),
          TextButton(
              key: const ValueKey('psg-no'),
              onPressed: () => Navigator.of(context).pop(false),
              child: Text(psgStr(context, 'psgNo'))),
        ]),
      ]),
    );
  }
}
