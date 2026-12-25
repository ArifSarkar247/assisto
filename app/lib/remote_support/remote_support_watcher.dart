import 'dart:async';

import 'package:flutter/material.dart';

import '../calls/call_log.dart';
import '../feature_flags.dart' show FeatureFlags;
import '../l10n/app_localizations.dart';
import '../realtime/realtime_transport.dart';
import '../state.dart';
import 'remote_ask_screen.dart';
import 'remote_support_api.dart';

/// remote support (mockup 04): while Assisto is open, a `support.state`
/// event that needs MY step opens it:
///   * she (helped) has a helper waiting for her yes -> 04_remote_ask;
///   * he (helper) was asked for help -> a short sheet "Mum asks for help on
///     her phone — Help / Not now" (Help = accept; she then says yes).
/// Each session opens at most once. Nothing happens with the feature off.
class RemoteSupportWatcher {
  RemoteSupportWatcher._();
  static final RemoteSupportWatcher instance = RemoteSupportWatcher._();

  final Set<String> _opened = {};

  Future<void> onState(
    RealtimeEvent e,
    AppState? app,
    GlobalKey<NavigatorState>? nav,
  ) async {
    if (app == null || !app.loggedIn) return;
    if (!FeatureFlags.instance.isOn('remote_support')) return;
    final sid = (e.payload['session_id'] as num?)?.toInt();
    final st = '${e.payload['state'] ?? ''}';
    if (sid == null || !(st == 'asking' || st == 'consent')) return;
    if (RemoteAskScreen.showing.contains(sid)) return; // already on screen
    final key = '$sid:$st';
    if (_opened.contains(key)) return;
    try {
      final api = RemoteSupportApi(app.api);
      final s = await api.get(sid);
      if ('${s['my_step']}' != 'accept') return;
      final navState = nav?.currentState;
      if (navState == null) return;
      _opened.add(key);
      if ('${s['my_side']}' == 'helped') {
        unawaited(
          navState.push(
            MaterialPageRoute(
              builder: (_) =>
                  RemoteAskScreen(sessionId: sid, api: api, initial: s),
            ),
          ),
        );
      } else {
        final ctx = navState.context;
        final other = (s['other'] as Map?) ?? const {};
        final name = '${other['name'] ?? ''}';
        final t = AppLocalizations.of(ctx);
        final yes = await showDialog<bool>(
          context: ctx,
          builder: (c) => AlertDialog(
            scrollable: true,
            title: Text(t.rsAskedYouTitle(name)),
            content: Text(t.rsAskedYouBody(name)),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(c, false),
                child: Text(t.rsNotNow),
              ),
              FilledButton(
                key: const Key('rs-help-yes'),
                onPressed: () => Navigator.pop(c, true),
                child: Text(t.rsHelp),
              ),
            ],
          ),
        );
        if (yes == true) {
          await api.accept(sid);
        } else if (yes == false) {
          await api.decline(sid);
        }
      }
    } catch (err) {
      callLog('remote_watch#1', err);
    }
  }
}
