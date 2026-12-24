import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../l10n/app_localizations.dart';
import '../services/startup_guard.dart';

/// design-1-6-55 (row 55): what the app shows while the saved sign-in is read
/// (main.dart `_Root`, `app.loading`). It continues the native splash (the
/// same blue → green brand gradient and the same white logo), so opening
/// Assisto is one calm screen instead of splash → blank page with a spinner →
/// first screen.
///
/// Crash recovery made visible: when the previous start never reached the
/// home screen, [StartupGuard] opens this start in SAFE MODE (optional native
/// set-up is skipped). The user now sees one honest line about it instead of
/// a slower start with no explanation.
///
/// Launch path: no network, no plugin call, one small decoded image
/// (cacheWidth), one indeterminate bar — never slower than the old spinner.
class AppLoadingScreen extends StatefulWidget {
  const AppLoadingScreen({super.key, this.safeMode});

  /// null = ask [StartupGuard] (the app); true/false = fixed (gallery/tests).
  final bool? safeMode;

  /// The native splash's blue → green (assets/branding/splash_bg.png), one
  /// step deeper so the white name passes WCAG AA (≥ 4:1 behind it).
  static const gradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xFF0466D6), Color(0xFF0889B0), Color(0xFF0C9E68)],
  );

  @override
  State<AppLoadingScreen> createState() => _AppLoadingScreenState();
}

class _AppLoadingScreenState extends State<AppLoadingScreen> {
  late bool _safe = widget.safeMode ?? false;

  @override
  void initState() {
    super.initState();
    if (widget.safeMode == null) {
      StartupGuard.isSafeMode().then((v) {
        if (mounted && v != _safe) setState(() => _safe = v);
      }, onError: (_) {});
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final tx = Theme.of(context).textTheme;
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: SystemUiOverlayStyle.light,
      child: Scaffold(
        key: const ValueKey('app_loading'),
        backgroundColor: const Color(0xFF0889B0),
        body: DecoratedBox(
          decoration: const BoxDecoration(gradient: AppLoadingScreen.gradient),
          child: SizedBox.expand(
            child: SafeArea(
              child: Column(
                children: [
                  const Spacer(flex: 5),
                  Semantics(
                    label: 'Assisto',
                    image: true,
                    child: Image.asset(
                      'assets/branding/splash_logo.png',
                      width: 112,
                      height: 112,
                      cacheWidth: 336,
                      excludeFromSemantics: true,
                    ),
                  ),
                  const SizedBox(height: 20),
                  Text(
                    'Assisto',
                    style: tx.headlineMedium?.copyWith(
                      color: Colors.white,
                      fontWeight: FontWeight.w800,
                      letterSpacing: 0.4,
                    ),
                  ),
                  const SizedBox(height: 28),
                  Semantics(
                    label: t.startOpeningLabel,
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(4),
                      child: const SizedBox(
                        width: 132,
                        child: LinearProgressIndicator(
                          minHeight: 4,
                          color: Colors.white,
                          backgroundColor: Color(0x40FFFFFF),
                        ),
                      ),
                    ),
                  ),
                  const Spacer(flex: 6),
                  if (_safe)
                    Padding(
                      padding: const EdgeInsets.fromLTRB(24, 0, 24, 28),
                      child: Semantics(
                        liveRegion: true,
                        child: Container(
                          key: const ValueKey('app_loading_safe_note'),
                          padding: const EdgeInsets.symmetric(
                            horizontal: 16,
                            vertical: 12,
                          ),
                          decoration: BoxDecoration(
                            color: const Color(
                              0x8C03122E,
                            ), // navy @ 55 %: white text ≥ 4.5:1
                            borderRadius: BorderRadius.circular(16),
                          ),
                          child: Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Icon(
                                Icons.health_and_safety_rounded,
                                color: Colors.white,
                                size: 22,
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: Text(
                                  t.startSafeModeNote,
                                  style: tx.bodyMedium?.copyWith(
                                    color: Colors.white,
                                    height: 1.4,
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
