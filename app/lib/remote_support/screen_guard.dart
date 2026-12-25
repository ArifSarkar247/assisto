import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';

import '../calls/call_log.dart';
import 'sensitive_apps.dart';

/// remote support (mockup 04): the helped person's phone asks "which app is
/// in front?" — a fake in tests.
abstract class ForegroundSource {
  /// Usage access granted (null = cannot tell).
  Future<bool> hasAccess();

  /// Opens Android's Usage access page for Assisto (true = it opened).
  Future<bool> openAccessSettings();

  /// The package in front: '' unknown, null without Usage access.
  Future<String?> foreground();
}

/// "com.assisto/foreground_app" (ForegroundAppChannel.kt: UsageStatsManager,
/// never Accessibility).
class NativeForegroundSource implements ForegroundSource {
  const NativeForegroundSource();
  static const _ch = MethodChannel('com.assisto/foreground_app');

  @override
  Future<bool> hasAccess() async {
    try {
      return await _ch.invokeMethod<bool>('hasAccess') ?? false;
    } on MissingPluginException {
      return false;
    } catch (e) {
      callLog('screen_guard#1', e);
      return false;
    }
  }

  @override
  Future<bool> openAccessSettings() async {
    try {
      return await _ch.invokeMethod<bool>('openAccessSettings') ?? false;
    } on MissingPluginException {
      return false;
    } catch (e) {
      callLog('screen_guard#2', e);
      return false;
    }
  }

  @override
  Future<String?> foreground() async {
    try {
      return await _ch.invokeMethod<String>('foreground');
    } on MissingPluginException {
      return null;
    } catch (e) {
      callLog('screen_guard#3', e);
      return '';
    }
  }
}

/// While she SHARES her screen in a remote-support session: every [tick] it
/// decides (pure [coverDecision]) whether the shared picture must be black,
/// and on every CHANGE
///   * [setCovered] turns the outgoing screen track off / on (a disabled
///     WebRTC video track sends black frames — the helper sees nothing);
///   * [report] tells the server `support.screen {covered}` — ONLY the
///     yes/no, never which app (the package name never leaves the phone).
/// Starts covered until the first check says otherwise (safe first).
class ScreenGuard extends ChangeNotifier {
  ScreenGuard({
    required this.source,
    required this.setCovered,
    required this.report,
    this.ownPackage = 'com.assisto.assisto',
    this.tick = const Duration(milliseconds: 300),
  });

  final ForegroundSource source;
  final Future<void> Function(bool covered) setCovered;
  final Future<void> Function(bool covered) report;
  final String ownPackage;
  final Duration tick;

  /// Assisto's own window is visible (the app's lifecycle is resumed).
  bool assistoInFront = true;

  /// An Assisto private screen (vault, PIN, app lock) is open right now.
  bool assistoPrivate = false;

  bool? _covered;
  CoverReason reason = CoverReason.none;
  Timer? _timer;
  bool _busy = false;
  bool _running = false;

  /// Test / debug: every decision in order (never a package name).
  final List<String> log = [];

  bool get covered => _covered ?? true;
  bool get running => _running;

  Future<void> start() async {
    if (_running) return;
    _running = true;
    await _apply(true, CoverReason.unknownApp, force: true); // safe first
    await check();
    _timer = Timer.periodic(tick, (_) => unawaited(check()));
  }

  /// One decision now (the timer calls it; tests call it directly).
  Future<void> check() async {
    if (!_running || _busy) return;
    _busy = true;
    try {
      String? fg;
      if (!assistoInFront) {
        fg = await source.foreground();
      }
      final r = coverDecision(
        foreground: fg,
        ownPackage: ownPackage,
        assistoInFront: assistoInFront,
        assistoPrivate: assistoPrivate,
      );
      await _apply(r != CoverReason.none, r);
    } catch (e) {
      callLog('screen_guard#4', e);
      await _apply(true, CoverReason.unknownApp); // cannot tell: cover
    } finally {
      _busy = false;
    }
  }

  Future<void> _apply(bool cover, CoverReason why, {bool force = false}) async {
    reason = why;
    if (!force && _covered == cover) return;
    _covered = cover;
    log.add(cover ? 'cover:${why.name}' : 'show');
    try {
      await setCovered(cover);
    } catch (e) {
      callLog('screen_guard#5', e);
    }
    try {
      await report(cover);
    } catch (e) {
      callLog('screen_guard#6', e);
    }
    notifyListeners();
  }

  Future<void> stop() async {
    _running = false;
    _timer?.cancel();
    _timer = null;
  }

  @override
  void dispose() {
    _timer?.cancel();
    _running = false;
    super.dispose();
  }
}
