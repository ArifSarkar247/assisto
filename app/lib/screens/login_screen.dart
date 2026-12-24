import 'package:flutter/material.dart';
import '../ds/ds.dart';
import '../theme.dart' show AType;
import 'package:provider/provider.dart';
import '../state.dart';
import '../api.dart' show ApiException; // framebar
import '../l10n/app_localizations.dart';
import '../widgets/password_field.dart';
import 'password_reset_screen.dart';
import 'account_recovery_screens.dart'; // recovery
import '../otp_api.dart';
import '../services/phone_canon.dart';
import 'otp/otp_login_screen.dart';
import 'otp/otp_verify_screen.dart';
import 'link_phone_screen.dart'; // circle-extras
import 'account_standing_screen.dart'; // adminsafe
import '../widgets/robo_id.dart';

class LoginScreen extends StatefulWidget {
  /// o1-otp: injectable for widget tests; defaults to the real API.
  final OtpBackend? otpBackend;
  const LoginScreen({super.key, this.otpBackend});
  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  bool _register = false;
  bool _busy = false;
  String? _error;

  final _name = TextEditingController();
  final _identifier = TextEditingController(); // phone or email (login)
  final _phone = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();

  /// framebar: which one-time-code sign-in the server can do right now
  /// (SMS / email / none) — decides the honest button under the form.
  OtpStatus? _otp;

  @override
  void initState() {
    super.initState();
    _loadOtp();
  }

  Future<void> _loadOtp() async {
    try {
      final b = widget.otpBackend ?? ApiOtpBackend(context.read<AppState>().api);
      final st = await b.status();
      if (mounted) setState(() => _otp = st);
    } catch (_) {}
  }

  /// framebar: never show a raw Dart/HTTP error (English, even in Bangla
  /// mode). Server errors carry the server's localized text; anything else
  /// is a connection problem.
  String _errorText(Object e) {
    final t = AppLocalizations.of(context);
    if (e is String) return e;
    if (e is ApiException) {
      return e.message.trim().isEmpty ? t.qaActionFailed : e.message;
    }
    return t.otpErrNetwork;
  }

  @override
  void dispose() {
    _name.dispose();
    _identifier.dispose();
    _phone.dispose();
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    final app = context.read<AppState>();
    try {
      if (_register) {
        final t = AppLocalizations.of(context);
        final phone = _phone.text.trim();
        if (phone.isEmpty && _email.text.trim().isEmpty) {
          throw t.needPhoneOrEmail;
        }
        // o1-otp: verify the phone by SMS when a gateway is connected; when
        // the launch gate is closed (password-only sign-up OFF) it's required.
        final otpB = widget.otpBackend ?? ApiOtpBackend(app.api);
        final st = await otpB.status();
        if (!mounted) return;
        String? proof;
        // probashi-otp: SMS reaches Bangladeshi mobiles only. A valid number
        // abroad (+966, +44, ...) signs up with the password (the server
        // allows it while password-only sign-up is ON); it is never sent to
        // the BD SMS check, which would wrongly call it invalid.
        final abroad = phone.isNotEmpty &&
            !looksLikeBdMobile(phone) &&
            PhoneCanon.canonical(phone) != null;
        if (abroad && !st.passwordOnlySignup) throw t.otpPhoneInvalid;
        if (st.smsEnabled && phone.isNotEmpty && !abroad) {
          if (!looksLikeBdMobile(phone)) throw t.otpPhoneInvalid;
          proof = await OtpVerifyScreen.run(context,
              backend: otpB,
              purpose: 'signup',
              phone: phone,
              title: t.otpSignupVerifyTitle);
          if (proof == null) return; // backed out — no error
        } else if (!st.passwordOnlySignup) {
          throw st.smsEnabled ? t.otpSignupNeedPhone : t.otpSignupUnavailable;
        }
        await app.register(
          name: _name.text.trim(),
          phone: phone,
          email: _email.text.trim(),
          password: _password.text,
          otpProof: proof,
        );
      } else {
        await app.login(
          identifier: _identifier.text.trim(),
          password: _password.text,
        );
      }
    } catch (e) {
      if (mounted) setState(() => _error = _errorText(e));
      // adminsafe: suspended / banned -> show the reason + appeal (no session)
      if (mounted && e is ApiException && e.reason == 'account_blocked' &&
          e.body?['appeal_token'] is String) {
        Navigator.of(context).push(MaterialPageRoute(
            builder: (_) => AccountStandingScreen(blockedBody: e.body)));
      }
      // offline at first paint: the OTP button may have been hidden
      if (_otp == null || (!_otp!.smsEnabled && !_otp!.emailEnabled)) {
        _loadOtp();
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  /// signup-otp: the code sign-in can send a NEW person back here in
  /// sign-up mode ("New to Assisto? Create an account").
  Future<void> _openCodeSignIn(Route<String> route) async {
    final why = await Navigator.of(context).push<String>(route);
    if (!mounted || why != 'register') return;
    setState(() {
      _register = true;
      _error = null;
    });
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final smsCode = !_register && (_otp?.smsEnabled ?? false);
    final emailCode = !smsCode && !_register && (_otp?.emailEnabled ?? false);
    // design-1-6-55 (row 55): one clear path. The form sits in one card
    // (title, fields with icons, "Forgot password?" right under the password,
    // the error in a tinted box, ONE main button); the other ways in are
    // full-width outlined buttons under an "or" line (they were four
    // look-alike text links); "New here?" is its own line at the bottom.
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(20, 20, 20, 24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 420),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      ClipRRect(
                        borderRadius: BorderRadius.circular(16),
                        child: Image.asset('assets/branding/new_logo.png',
                            width: 56, height: 56, cacheWidth: 168, fit: BoxFit.cover),
                      ),
                      const SizedBox(width: 12),
                      Text('Assisto',
                          style: tx.headlineMedium?.copyWith(
                              fontWeight: FontWeight.w800, color: ds.text)),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text(t.loginMotto,
                      textAlign: TextAlign.center,
                      style: tx.bodyMedium?.copyWith(color: ds.muted)),
                  const SizedBox(height: 20),
                  DsCard(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(_register ? t.register : t.login,
                            style: tx.titleLarge?.copyWith(
                                fontWeight: FontWeight.w800, color: ds.text)),
                        const SizedBox(height: 16),
                        if (_register) ...[
                          TextField(
                            controller: _name,
                            decoration: InputDecoration(
                                labelText: t.name,
                                prefixIcon: const Icon(Icons.person_outline_rounded)),
                          ),
                          const SizedBox(height: 12),
                          TextField(
                            controller: _phone,
                            keyboardType: TextInputType.phone,
                            decoration: InputDecoration(
                                labelText: t.phoneOptional,
                                prefixIcon: const Icon(Icons.phone_android_rounded)),
                          ),
                          const SizedBox(height: 12),
                          TextField(
                            controller: _email,
                            keyboardType: TextInputType.emailAddress,
                            decoration: InputDecoration(
                                labelText: t.emailOptional,
                                prefixIcon: const Icon(Icons.alternate_email_rounded)),
                          ),
                        ] else
                          // tl1: identifiers = Android resource-ids for Test Lab Robo.
                          RoboId(id: 'tl_login_id',
                            child: TextField(
                              controller: _identifier,
                              decoration: InputDecoration(
                                  labelText: t.phoneOrEmail,
                                  prefixIcon: const Icon(Icons.person_outline_rounded)),
                            ),
                          ),
                        const SizedBox(height: 12),
                        RoboId(id: 'tl_login_password',
                          child: ObscureTextField(
                            controller: _password,
                            decoration: InputDecoration(
                                labelText: t.password,
                                prefixIcon: const Icon(Icons.lock_outline_rounded)),
                          ),
                        ),
                        if (!_register)
                          Align(
                            alignment: AlignmentDirectional.centerEnd,
                            child: TextButton(
                              onPressed: _busy
                                  ? null
                                  // recovery: choose SMS or verified email; lost
                                  // phone -> support recovery (email-link reset is
                                  // one tap further: "Use my email address")
                                  : () => Navigator.of(context).push(MaterialPageRoute(
                                      builder: (_) => const ForgotPasswordScreen())),
                              child: Text(t.resetForgotLink),
                            ),
                          )
                        else
                          const SizedBox(height: 12),
                        if (_error != null) ...[
                          Container(
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: scheme.error.withValues(alpha: ds.isDark ? 0.16 : 0.08),
                              borderRadius: BorderRadius.circular(DsRadius.card),
                              border: Border.all(color: scheme.error.withValues(alpha: 0.4)),
                            ),
                            child: Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Icon(Icons.error_outline_rounded, color: scheme.error, size: 20),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Semantics(
                                    liveRegion: true,
                                    child: Text(_error!,
                                        key: const Key('login-error'),
                                        style: AType.bodyMedium.copyWith(color: scheme.error)),
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(height: 12),
                        ],
                        RoboId(id: 'tl_login_submit',
                          child: FilledButton(
                            onPressed: _busy ? null : _submit,
                            style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52)),
                            child: _busy
                                ? const SizedBox(
                                    height: 20,
                                    width: 20,
                                    child: CircularProgressIndicator(strokeWidth: 2))
                                : Text(_register ? t.register : t.login),
                          ),
                        ),
                      ],
                    ),
                  ),
                  if (!_register) ...[
                    const SizedBox(height: 20),
                    Row(children: [
                      Expanded(child: Divider(color: ds.border)),
                      Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 12),
                        child: Text(t.loginOrDivider,
                            style: tx.labelLarge?.copyWith(color: ds.muted)),
                      ),
                      Expanded(child: Divider(color: ds.border)),
                    ]),
                    const SizedBox(height: 12),
                    // framebar: honest one-time-code sign-in — SMS only when
                    // the gateway is live; email codes when SMS is off; no
                    // button at all when neither can send (never a dead end).
                    if (smsCode)
                      _altButton(
                        key: const Key('login-with-sms'),
                        icon: Icons.sms_rounded,
                        label: t.otpLoginWithSms,
                        onTap: () => _openCodeSignIn(MaterialPageRoute<String>(
                            builder: (_) => OtpLoginScreen(backend: widget.otpBackend))),
                      )
                    else if (emailCode)
                      _altButton(
                        key: const Key('login-with-email-code'),
                        icon: Icons.email_rounded,
                        label: t.fbLoginWithEmailCode,
                        onTap: () => _openCodeSignIn(MaterialPageRoute<String>(
                            builder: (_) => OtpLoginScreen(
                                backend: widget.otpBackend, emailMode: true))),
                      ),
                    if (smsCode || emailCode) const SizedBox(height: 10),
                    // circle-extras (row 50): sign in by linking to the main
                    // phone (QR / 8-character code) — no password, no SMS.
                    _altButton(
                      key: const Key('login-link-phone'),
                      icon: Icons.qr_code_scanner_rounded,
                      label: t.dlkLoginEntry,
                      onTap: () => Navigator.of(context).push(MaterialPageRoute(
                          builder: (_) => const LinkPhoneScreen())),
                    ),
                  ],
                  const SizedBox(height: 16),
                  Center(
                    child: TextButton(
                      onPressed: _busy
                          ? null
                          : () => setState(() {
                                _register = !_register;
                                _error = null;
                              }),
                      style: TextButton.styleFrom(
                          textStyle: tx.titleSmall?.copyWith(fontWeight: FontWeight.w700)),
                      child: Text(_register ? t.haveAccount : t.noAccount,
                          textAlign: TextAlign.center),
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

  /// design-1-6-55: another way to sign in — full width, same height as the
  /// main button, clearly secondary (outlined).
  Widget _altButton({
    required Key key,
    required IconData icon,
    required String label,
    required VoidCallback onTap,
  }) =>
      OutlinedButton.icon(
        key: key,
        onPressed: _busy ? null : onTap,
        style: OutlinedButton.styleFrom(
          minimumSize: const Size.fromHeight(50),
          alignment: Alignment.center,
        ),
        icon: Icon(icon, size: 20),
        label: Text(label, textAlign: TextAlign.center),
      );
}
