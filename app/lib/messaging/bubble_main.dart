import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:provider/provider.dart';

import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../widgets/a11y_prefs.dart';
import '../widgets/bn_day_periods.dart';
import 'bubble_open_mark.dart'; // circlebub
import 'chat_opener.dart';
import 'msg_native.dart';

/// bubbles (owner 2 Nov, part B) — the LIGHTWEIGHT app that runs inside the
/// expanded chat bubble (messaging/BubbleActivity.kt → Dart entrypoint
/// `bubbleMain` in lib/main.dart). One chat, read + reply. Deliberately NOT
/// started here: home, FCM/push, the call runtime, sync, pollers, ads,
/// widgets — the main app owns those, so a bubble can never double-ring a
/// call or double-draw a notification. Everything is guarded: a failure
/// shows an honest "couldn't open" state with Retry + "Open in Assisto".
void runBubbleApp() {
  runZonedGuarded(() {
    WidgetsFlutterBinding.ensureInitialized();
    final a11y = A11yPrefs();
    unawaited(a11y.load());
    final app = AppState();
    unawaited(app.initLite());
    runApp(ChangeNotifierProvider<AppState>.value(
      value: app,
      child: BubbleChatApp(a11y: a11y),
    ));
  }, (e, s) {
    debugPrint('bubble: $e');
  });
}

class BubbleChatApp extends StatelessWidget {
  final A11yPrefs a11y;

  /// Tests inject these; the real app asks the native side.
  final Future<String?> Function()? takeChat;
  final Future<Widget> Function(AppState app, String kind, int id)? buildChat;
  const BubbleChatApp(
      {super.key, required this.a11y, this.takeChat, this.buildChat});

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    return A11yScope(
      prefs: a11y,
      child: Builder(builder: (context) {
        final a = A11yScope.of(context);
        final light = a.highContrast
            ? applyHighContrast(AssistoTheme.light)
            : AssistoTheme.light;
        final dark = a.highContrast
            ? applyHighContrast(AssistoTheme.dark)
            : AssistoTheme.dark;
        return MaterialApp(
          title: 'Assisto',
          debugShowCheckedModeBanner: false,
          theme: light,
          darkTheme: dark,
          themeMode: app.themeMode,
          locale: app.locale ?? const Locale('bn'),
          supportedLocales: AppLocalizations.supportedLocales,
          localizationsDelegates: const [
            AppLocalizations.delegate,
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
            BnDayPeriods.delegate,
          ],
          builder: (context, child) {
            final mq = MediaQuery.of(context);
            return MediaQuery(
              data: mq.copyWith(
                textScaler: TextScaler.linear(a.textScale),
                highContrast: mq.highContrast || a.highContrast,
                disableAnimations: mq.disableAnimations || a.reduceMotion,
              ),
              child: child ?? const SizedBox.shrink(),
            );
          },
          home: BubbleChatHost(
              app: app, takeChat: takeChat, buildChat: buildChat),
        );
      }),
    );
  }
}

enum BubbleStage { loading, signedOut, failed, ready }

/// Resolves which chat this bubble is for, then shows exactly that chat.
class BubbleChatHost extends StatefulWidget {
  final AppState app;
  final Future<String?> Function()? takeChat;
  final Future<Widget> Function(AppState app, String kind, int id)? buildChat;
  const BubbleChatHost(
      {super.key, required this.app, this.takeChat, this.buildChat});

  @override
  State<BubbleChatHost> createState() => _BubbleChatHostState();
}

class _BubbleChatHostState extends State<BubbleChatHost> {
  BubbleStage _stage = BubbleStage.loading;
  ({String kind, int id})? _chat;
  Widget? _screen;
  int _gen = 0;
  // circlebub: "this chat is open in its bubble" for the other engines
  Timer? _markTimer;
  AppLifecycleListener? _life;
  bool _visible = true;

  String? get _key => _chat == null ? null : '${_chat!.kind}:${_chat!.id}';

  void _mark() {
    final k = _key;
    if (k == null || !_visible || _stage != BubbleStage.ready) return;
    // cxbubble: only while the expanded bubble is in front — a collapsed
    // bubble is paused (BubbleActivity.onPause clears the mark natively); the
    // 20 s timer must not put it back, or that chat's notifications stay off
    final life = WidgetsBinding.instance.lifecycleState;
    if (life != null && life != AppLifecycleState.resumed) return;
    unawaited(BubbleOpenMark.mark(k));
  }

  void _unmark() {
    final k = _key;
    if (k != null) unawaited(BubbleOpenMark.clear(k));
  }

  @override
  void initState() {
    super.initState();
    _markTimer = Timer.periodic(BubbleOpenMark.refresh, (_) => _mark());
    _life = AppLifecycleListener(
      onShow: () {
        _visible = true;
        _mark();
      },
      onResume: () {
        _visible = true; // cxbubble: expanded again -> mark again
        _mark();
      },
      onInactive: () {
        _visible = false; // cxbubble: collapsing -> notifications come back
        _unmark();
      },
      onHide: () {
        _visible = false; // collapsed: notifications for it come back
        _unmark();
      },
    );
    widget.app.addListener(_onApp);
    // a second message for the same bubble window (rare: documentLaunchMode
    // gives each chat its own window) → switch to that chat.
    MsgNative.onOpenChat((key) {
      final c = ChatOpener.parse(key);
      if (c != null && mounted) {
        _unmark(); // circlebub: the previous chat is no longer open
        _chat = c;
        unawaited(_load());
      }
    });
    unawaited(_start());
  }

  @override
  void dispose() {
    _markTimer?.cancel();
    _life?.dispose();
    _unmark();
    widget.app.removeListener(_onApp);
    super.dispose();
  }

  void _onApp() {
    if (!widget.app.loading && _stage == BubbleStage.loading && _chat != null) {
      unawaited(_load());
    }
  }

  Future<void> _start() async {
    String? key;
    try {
      key = await (widget.takeChat ?? MsgNative.takeLaunchChat)();
    } catch (_) {}
    _chat = ChatOpener.parse(key);
    if (_chat == null) {
      if (mounted) setState(() => _stage = BubbleStage.failed);
      return;
    }
    if (!widget.app.loading) {
      await _load();
    } else {
      unawaited(_startEarly(_chat!));
    }
  }

  Future<Widget> _build(({String kind, int id}) c) => (widget.buildChat ??
      (AppState app, String kind, int id) =>
          ChatOpener.buildScreen(app.api, kind, id, bubble: true))(widget.app, c.kind, c.id);

  /// speed359: the chat (identity + its Circle row) built while the light
  /// engine still waits for GET /me — started once the session token is
  /// read. Used by the first [_load] only when the chat is still the same and
  /// the person is signed in; otherwise dropped (nothing shown from it).
  Future<Widget>? _early;
  ({String kind, int id})? _earlyFor;

  Future<void> _startEarly(({String kind, int id}) c) async {
    try {
      await widget.app.liteTokenRead;
    } catch (_) {
      return;
    }
    if (!mounted || _gen != 0 || _chat != c || !widget.app.loading) return;
    final tok = widget.app.api.token;
    if (tok == null || tok.isEmpty) return;
    final f = _build(c);
    unawaited(f.then((_) {}, onError: (Object _) {}));
    _early = f;
    _earlyFor = c;
  }

  Future<void> _load() async {
    final c = _chat;
    if (c == null) return;
    final gen = ++_gen;
    if (widget.app.loading) return; // _onApp resumes
    final early = _earlyFor == c ? _early : null;
    _early = null;
    _earlyFor = null;
    if (!widget.app.loggedIn) {
      if (mounted) setState(() => _stage = BubbleStage.signedOut);
      return;
    }
    if (mounted) setState(() => _stage = BubbleStage.loading);
    try {
      final screen = await (early ?? _build(c))
          .timeout(const Duration(seconds: 20));
      if (!mounted || gen != _gen) return;
      setState(() {
        _screen = screen;
        _stage = BubbleStage.ready;
      });
      _mark(); // circlebub
    } catch (_) {
      if (!mounted || gen != _gen) return;
      setState(() => _stage = BubbleStage.failed);
    }
  }

  Future<void> _openInApp() async {
    final c = _chat;
    await MsgNative.openInApp(c?.kind ?? 'member', c?.id ?? 0);
  }

  @override
  Widget build(BuildContext context) {
    if (_stage == BubbleStage.ready && _screen != null) {
      return KeyedSubtree(
          key: ValueKey('bbl-chat-${_chat?.kind}-${_chat?.id}'),
          child: _screen!);
    }
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    if (_stage == BubbleStage.loading) {
      return Scaffold(
        body: Center(
          child: Semantics(
            label: t.bblOpening,
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              const CircularProgressIndicator(),
              const SizedBox(height: 16),
              Text(t.bblOpening, textAlign: TextAlign.center),
            ]),
          ),
        ),
      );
    }
    final signedOut = _stage == BubbleStage.signedOut;
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                // design-1-batch-d: the icon sits in a soft round badge, the
                // title is bold and the hint muted (all three looked alike)
                Center(
                  child: Container(
                    width: 88,
                    height: 88,
                    decoration: BoxDecoration(
                        color: scheme.primaryContainer, shape: BoxShape.circle),
                    child: Icon(
                        signedOut
                            ? Icons.login_rounded
                            : Icons.chat_bubble_outline_rounded,
                        size: 40,
                        color: scheme.onPrimaryContainer),
                  ),
                ),
                const SizedBox(height: 16),
                Text(signedOut ? t.bblSignedOut : t.bblCantOpen,
                    key: const Key('bbl-state-title'),
                    textAlign: TextAlign.center,
                    style: Theme.of(context)
                        .textTheme
                        .titleMedium
                        ?.copyWith(fontWeight: FontWeight.w700)),
                if (!signedOut) ...[
                  const SizedBox(height: 8),
                  Text(t.bblCantOpenHow,
                      textAlign: TextAlign.center,
                      style: Theme.of(context)
                          .textTheme
                          .bodyMedium
                          ?.copyWith(color: scheme.onSurfaceVariant)),
                  const SizedBox(height: 16),
                  if (_chat != null)
                    OutlinedButton.icon(
                      key: const Key('bbl-retry'),
                      style: OutlinedButton.styleFrom(
                          minimumSize: const Size.fromHeight(48)),
                      onPressed: _load,
                      icon: const Icon(Icons.refresh_rounded),
                      label: Text(t.retry),
                    ),
                ],
                const SizedBox(height: 12),
                FilledButton.icon(
                  key: const Key('bbl-open-app'),
                  style: FilledButton.styleFrom(
                      minimumSize: const Size.fromHeight(48)),
                  onPressed: _openInApp,
                  icon: const Icon(Icons.open_in_full_rounded),
                  label: Text(t.bblOpenInApp),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
