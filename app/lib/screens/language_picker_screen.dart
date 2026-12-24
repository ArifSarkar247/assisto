import 'package:flutter/material.dart';
import '../l10n/app_localizations.dart';
import 'package:provider/provider.dart';
import '../state.dart';
import '../ds/ds.dart';
import '../theme.dart';
import '../widgets/robo_id.dart';

/// First-launch language choice. Intentionally bilingual — the user hasn't
/// picked a language yet, so every label shows both scripts. Default is Bangla.
class LanguagePickerScreen extends StatefulWidget {
  const LanguagePickerScreen({super.key});
  @override
  State<LanguagePickerScreen> createState() => _LanguagePickerScreenState();
}

class _LanguagePickerScreenState extends State<LanguagePickerScreen> {
  String _code = 'bn';

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    // the picker speaks the CHOSEN language (the app locale is not set yet)
    final bnT = lookupAppLocalizations(const Locale('bn'));
    final bn = _code == 'bn';
    // design-1-6-55 (row 55): the real Assisto logo + name (not a generic
    // icon), the question in BOTH scripts (the user has not chosen yet), two
    // large language cards, and the button + note at the bottom. Scrolls when
    // the screen is short (landscape, 200 % text) — nothing is cut.
    return Scaffold(
      body: SafeArea(
        child: CustomScrollView(slivers: [
          SliverFillRemaining(
            hasScrollBody: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(Gap.xl, Gap.lg, Gap.xl, Gap.lg),
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                const Spacer(flex: 2),
                Center(
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(22),
                    child: Image.asset('assets/branding/new_logo.png',
                        width: 80, height: 80, cacheWidth: 240, fit: BoxFit.cover),
                  ),
                ),
                const SizedBox(height: Gap.sm),
                Text('Assisto',
                    textAlign: TextAlign.center,
                    style: AType.titleLarge.copyWith(
                        fontWeight: FontWeight.w800, color: scheme.ds.text)),
                const SizedBox(height: Gap.xl),
                // the question in both scripts, the chosen one first
                Text(bn ? bnT.chooseLanguage : 'Choose your language',
                    textAlign: TextAlign.center,
                    style: Theme.of(context)
                        .textTheme
                        .headlineSmall
                        ?.copyWith(fontWeight: FontWeight.w700, color: scheme.ds.text)),
                const SizedBox(height: Gap.xs),
                Text(bn ? 'Choose your language' : bnT.chooseLanguage,
                    textAlign: TextAlign.center,
                    style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
                const SizedBox(height: Gap.xl),
                _option('bn', AppLocalizations.of(context).langPickBangla, 'Bangla', String.fromCharCode(0x0985)), // Bangla letter A
                const SizedBox(height: Gap.md),
                _option('en', 'English', AppLocalizations.of(context).langPickEnglishBangla, 'A'),
                const Spacer(flex: 3),
                const SizedBox(height: Gap.lg),
                // tl1: Semantics identifier = Android resource-id for Test Lab Robo.
                RoboId(id: 'tl_lang_continue',
                  child: DsButton(
                    expand: true,
                    onPressed: () =>
                        context.read<AppState>().setLocale(Locale(_code)),
                    label: bn ? bnT.continueWord : 'Continue',
                  ),
                ),
                const SizedBox(height: Gap.sm),
                Text(
                  bn
                      ? bnT.chooseLanguageSub
                      : 'You can change this later in Settings.',
                  textAlign: TextAlign.center,
                  style: AType.bodySmall.copyWith(color: scheme.ds.muted),
                ),
              ]),
            ),
          ),
        ]),
      ),
    );
  }

  Widget _option(String code, String title, String sub, String glyph) {
    final scheme = Theme.of(context).colorScheme;
    final ds = scheme.ds;
    final selected = _code == code;
    return RoboId(id: 'tl_lang_$code',
      child: Semantics(
        selected: selected,
        button: true,
        child: Material(
          color: selected ? ds.primarySoft : ds.card,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(DsRadius.card),
            side: BorderSide(
                color: selected ? ds.primaryInk : ds.border, width: selected ? 2 : 1),
          ),
          clipBehavior: Clip.antiAlias,
          child: InkWell(
            onTap: () => setState(() => _code = code),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.md),
              child: Row(children: [
                ExcludeSemantics(
                  child: Container(
                    width: 48,
                    height: 48,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      color: selected ? ds.primary : ds.cardAlt,
                      shape: BoxShape.circle,
                    ),
                    child: Text(glyph,
                        style: AType.titleLarge.copyWith(
                            fontWeight: FontWeight.w800,
                            color: selected ? ds.onPrimary : ds.text)),
                  ),
                ),
                const SizedBox(width: Gap.md),
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(title,
                        style: AType.titleLarge.copyWith(
                            fontWeight: FontWeight.w700, color: ds.text)),
                    Text(sub, style: AType.bodySmall.copyWith(color: ds.muted)),
                  ]),
                ),
                Icon(selected ? Icons.check_circle_rounded : Icons.circle_outlined,
                    size: 26, color: selected ? ds.primaryInk : ds.muted),
              ]),
            ),
          ),
        ),
      ),
    );
  }
}
