// imou-rt (owner 6 Dec): "Past clips" plays the camera's own SD-card
// recordings from the brand cloud (Imou) — list by time for one day, tap to
// play. Only a short-lived HLS link from OUR server ever reaches the phone
// (POST cctv/connect/cameras/<id>/stream kind=playback, ~10 min); no Imou
// token is ever on the phone, and the link lives only in this screen's
// memory. Low data by default (the camera's small stream); the size of each
// recording is shown before it plays, so 2G users choose.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api.dart';
import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import '../messaging/media/video_ctl.dart';
import '../screens/watchman/watchman_source.dart' show wmDigits, wmError, wmList;
import '../screens/watchman/watchman_widgets.dart' show wmLang;
import '../state.dart';
import '../theme.dart';
import '../widgets/app_sheet.dart' show withNavBarInset;
import '../widgets/cv_empty.dart';
import '../widgets/fade_chip_row.dart';
import '../widgets/skeleton.dart';

abstract class CctvRecordingsSource {
  Future<Map<String, dynamic>> recordings(int cameraId, String day);
  Future<Map<String, dynamic>> playback(int cameraId, double start, double end);
}

class ApiCctvRecordingsSource implements CctvRecordingsSource {
  final ApiClient api;
  ApiCctvRecordingsSource(this.api);
  @override
  Future<Map<String, dynamic>> recordings(int cameraId, String day) =>
      api.getJson('/cctv/connect/cameras/$cameraId/recordings?day=$day');
  @override
  Future<Map<String, dynamic>> playback(int cameraId, double start, double end) =>
      api.postJson('/cctv/connect/cameras/$cameraId/stream',
          {'kind': 'playback', 'start': start, 'end': end});
}

/// Dhaka date (YYYY-MM-DD) `daysBack` days ago — the server's day too.
String ircDhakaDay(int daysBack, {DateTime? now}) {
  final d = (now ?? DateTime.now()).toUtc().add(const Duration(hours: 6))
      .subtract(Duration(days: daysBack));
  return '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
}

/// "10:05" in Dhaka time for an epoch second.
String ircClock(String lang, num epoch) {
  final d = DateTime.fromMillisecondsSinceEpoch((epoch * 1000).round(), isUtc: true)
      .add(const Duration(hours: 6));
  return wmDigits(lang, '${d.hour.toString().padLeft(2, '0')}:${d.minute.toString().padLeft(2, '0')}');
}

/// Megabytes for [minutes] at [kbps] (rounded up, at least 1).
int ircMb(int minutes, int kbps) => ((minutes * 60 * kbps / 8 / 1024).ceil()).clamp(1, 99999);

class CctvRecordingsScreen extends StatefulWidget {
  final int cameraId;
  final String cameraName;
  final CctvRecordingsSource? source;
  const CctvRecordingsScreen(
      {super.key, required this.cameraId, this.cameraName = '', this.source});

  @override
  State<CctvRecordingsScreen> createState() => _CctvRecordingsScreenState();
}

class _CctvRecordingsScreenState extends State<CctvRecordingsScreen> {
  late final CctvRecordingsSource _src =
      widget.source ?? ApiCctvRecordingsSource(context.read<AppState>().api);
  int _back = 0;
  bool _loading = true;
  String? _error;
  Map<String, dynamic> _d = const {};

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  Future<void> _load() async {
    if (!mounted) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final d = await _src.recordings(widget.cameraId, ircDhakaDay(_back));
      if (!mounted) return;
      setState(() {
        _d = d;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = wmError(e) ?? '';
        _loading = false;
      });
    }
  }

  String _dayChip(AppLocalizations t, String lang, int back) {
    if (back == 0) return t.gcvReportToday;
    if (back == 1) return t.gcvReportYesterday;
    final p = ircDhakaDay(back).split('-');
    return wmDigits(lang, '${p[2]}/${p[1]}');
  }

  Widget _state(AppLocalizations t, String state) {
    switch (state) {
      case 'offline':
        return CvEmptyBlock(
            key: const ValueKey('irc-offline'),
            compact: true,
            icon: Icons.wifi_off_rounded,
            title: t.ircOfflineTitle,
            benefit: t.ircOfflineBody,
            primaryLabel: t.wmRetry,
            primaryIcon: Icons.refresh_rounded,
            onPrimary: _load);
      case 'relink':
        return CvEmptyBlock(
            key: const ValueKey('irc-relink'),
            compact: true,
            icon: Icons.link_off_rounded,
            title: t.ircRelinkTitle,
            benefit: t.ircRelinkBody,
            primaryLabel: t.wmRetry,
            primaryIcon: Icons.refresh_rounded,
            onPrimary: _load,
            steps: [t.ircRelinkStep1, t.ircRelinkStep2]);
      case 'unsupported':
        return CvEmptyBlock(
            key: const ValueKey('irc-unsupported'),
            compact: true,
            icon: Icons.videocam_off_outlined,
            title: t.ircUnsupportedTitle,
            benefit: t.ircUnsupportedBody);
      case 'none':
        return CvEmptyBlock(
            key: const ValueKey('irc-none'),
            compact: true,
            icon: Icons.sd_card_outlined,
            title: t.ircNoneTitle,
            benefit: t.ircNoneBody,
            steps: [t.ircNoneStep1, t.ircNoneStep2]);
      default:
        return CvEmptyBlock(
            key: const ValueKey('irc-error'),
            compact: true,
            icon: Icons.error_outline_rounded,
            title: t.ircErrorTitle,
            benefit: t.wmLoadErrorBody,
            primaryLabel: t.wmRetry,
            primaryIcon: Icons.refresh_rounded,
            onPrimary: _load);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final lang = wmLang(context);
    final segs = wmList(_d['segments']);
    final kbps = (_d['kbps'] as num?)?.toInt() ?? 512;
    final state = _error != null ? 'error' : (_d['state'] ?? '').toString();
    return Scaffold(
      appBar: AppBar(
          title: Text(widget.cameraName.isEmpty
              ? t.ircTitle
              : '${t.ircTitle} · ${widget.cameraName}')),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          key: const ValueKey('irc-list'),
          padding: withNavBarInset(context, const EdgeInsets.fromLTRB(16, 8, 16, 32)),
          children: [
            Text(t.ircIntro, style: Theme.of(context).textTheme.bodyMedium),
            const SizedBox(height: Gap.sm),
            FadeChipRow(padding: EdgeInsets.zero, children: [
              for (var b = 0; b < 7; b++)
                ChoiceChip(
                  key: ValueKey('irc-day-$b'),
                  label: Text(_dayChip(t, lang, b)),
                  selected: _back == b,
                  onSelected: (_) {
                    setState(() => _back = b);
                    _load();
                  },
                ),
            ]),
            const SizedBox(height: Gap.sm),
            if (_loading && _d.isEmpty && _error == null)
              const SkeletonList()
            else ...[
              if (_loading) const LinearProgressIndicator(),
              if (state != 'ok') _state(t, state),
              for (final s in segs)
                DsCard(
                  padding: EdgeInsets.zero,
                  child: ListTile(
                    key: ValueKey('irc-seg-${(s['start'] as num).toInt()}'),
                    minTileHeight: 56,
                    leading: const Icon(Icons.play_circle_outline_rounded),
                    title: Text(t.ircRange(ircClock(lang, s['start'] as num),
                        ircClock(lang, s['end'] as num))),
                    subtitle: Text(t.ircSegSub(
                        wmDigits(lang, (s['minutes'] as num?)?.toInt() ?? 1),
                        wmDigits(lang, ircMb((s['minutes'] as num?)?.toInt() ?? 1, kbps)))),
                    trailing: const Icon(Icons.chevron_right_rounded),
                    onTap: () => Navigator.of(context).push(MaterialPageRoute(
                        builder: (_) => CctvRecordingPlayerScreen(
                            source: _src,
                            cameraId: widget.cameraId,
                            cameraName: widget.cameraName,
                            start: (s['start'] as num).toDouble(),
                            end: (s['end'] as num).toDouble()))),
                  ),
                ),
              if (_d['more'] == true)
                Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(t.ircMore, style: Theme.of(context).textTheme.bodySmall),
                ),
            ],
          ],
        ),
      ),
    );
  }
}

enum _P { loading, playing, error, sdkOnly }

/// One recording: asks our server for a fresh HLS link (it expires in about
/// 10 minutes), plays it with the shared lazy player, shows "slow network"
/// after 15 s of buffering and fetches a NEW link when the old one expired.
class CctvRecordingPlayerScreen extends StatefulWidget {
  final CctvRecordingsSource source;
  final int cameraId;
  final String cameraName;
  final double start;
  final double end;
  const CctvRecordingPlayerScreen(
      {super.key,
      required this.source,
      required this.cameraId,
      this.cameraName = '',
      required this.start,
      required this.end});

  @override
  State<CctvRecordingPlayerScreen> createState() => _CctvRecordingPlayerScreenState();
}

class _CctvRecordingPlayerScreenState extends State<CctvRecordingPlayerScreen> {
  _P _phase = _P.loading;
  VideoCtl? _ctl;
  DateTime? _expires;
  Timer? _slowTimer;
  bool _slow = false;
  bool _expiredOnce = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _start());
  }

  @override
  void dispose() {
    _slowTimer?.cancel();
    final c = _ctl;
    _ctl = null;
    if (c != null) unawaited(c.dispose());
    super.dispose();
  }

  bool get _linkExpired => _expires != null && DateTime.now().isAfter(_expires!);

  Future<void> _start() async {
    _slowTimer?.cancel();
    final old = _ctl;
    _ctl = null;
    if (old != null) await old.dispose();
    if (!mounted) return;
    setState(() {
      _phase = _P.loading;
      _slow = false;
    });
    Map<String, dynamic> r;
    try {
      r = await widget.source.playback(widget.cameraId, widget.start, widget.end);
    } catch (_) {
      if (mounted) setState(() => _phase = _P.error);
      return;
    }
    final url = Uri.tryParse((r['url'] ?? '').toString());
    if ((r['proto'] ?? '') != 'hls' || url == null || !url.hasScheme) {
      if (mounted) setState(() => _phase = _P.sdkOnly);
      return;
    }
    final secs = (r['expires_s'] as num?)?.toInt() ?? 600;
    // a little before the server's expiry, so a paused video asks again in time
    _expires = DateTime.now().add(Duration(seconds: secs > 30 ? secs - 30 : secs - 1));
    try {
      final ctl = await VideoCtls.networkFactory(url);
      _ctl = ctl;
      await ctl.init();
      if (ctl.state.value.error.isNotEmpty) throw StateError(ctl.state.value.error);
      await ctl.play();
    } catch (_) {
      if (!mounted) return;
      // an old link is the usual reason: one fresh try, then say so
      if (_linkExpired && !_expiredOnce) {
        _expiredOnce = true;
        return _start();
      }
      setState(() => _phase = _P.error);
      return;
    }
    if (!mounted) return;
    _slowTimer = Timer(const Duration(seconds: 15), () {
      final st = _ctl?.state.value;
      if (mounted && st != null && (st.buffering || !st.playing)) setState(() => _slow = true);
    });
    setState(() => _phase = _P.playing);
  }

  Future<void> _togglePlay() async {
    final c = _ctl;
    if (c == null) return;
    if (_linkExpired) return _start(); // a paused, expired link: fetch a new one
    if (c.state.value.playing) {
      await c.pause();
    } else {
      await c.play();
    }
    if (mounted) setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final lang = wmLang(context);
    final title = t.ircRange(ircClock(lang, widget.start), ircClock(lang, widget.end));
    Widget body;
    switch (_phase) {
      case _P.loading:
        body = Center(
            child: Semantics(
                label: t.ircLoading, child: const CircularProgressIndicator()));
        break;
      case _P.sdkOnly:
        body = Padding(
            padding: const EdgeInsets.all(16),
            child: CvEmptyBlock(
                key: const ValueKey('irc-sdk-only'),
                icon: Icons.videocam_off_outlined,
                title: t.ircSdkOnlyTitle,
                benefit: t.ircSdkOnlyBody));
        break;
      case _P.error:
        body = Padding(
            padding: const EdgeInsets.all(16),
            child: CvEmptyBlock(
                key: const ValueKey('irc-play-error'),
                icon: Icons.error_outline_rounded,
                title: t.ircPlayErrorTitle,
                benefit: t.ircPlayErrorBody,
                primaryLabel: t.ircTryAgain,
                primaryIcon: Icons.refresh_rounded,
                onPrimary: _start));
        break;
      case _P.playing:
        final c = _ctl!;
        body = ListView(padding: withNavBarInset(context, const EdgeInsets.all(16)), children: [
          ValueListenableBuilder<VideoCtlState>(
            valueListenable: c.state,
            builder: (_, st, __) => AspectRatio(
              aspectRatio: st.aspect,
              child: Stack(alignment: Alignment.center, children: [
                Semantics(label: t.ircVideoLabel, child: c.view()),
                if (st.buffering) const CircularProgressIndicator(),
              ]),
            ),
          ),
          const SizedBox(height: Gap.sm),
          Row(children: [
            ValueListenableBuilder<VideoCtlState>(
              valueListenable: c.state,
              builder: (_, st, __) => IconButton.filled(
                key: const ValueKey('irc-play-pause'),
                tooltip: st.playing ? t.ircPause : t.ircPlay,
                constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
                icon: Icon(st.playing ? Icons.pause_rounded : Icons.play_arrow_rounded),
                onPressed: _togglePlay,
              ),
            ),
            const SizedBox(width: Gap.sm),
            Expanded(child: Text(t.ircLowData, style: Theme.of(context).textTheme.bodySmall)),
          ]),
          if (_slow)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text(t.ircSlow,
                  key: const ValueKey('irc-slow'),
                  style: Theme.of(context).textTheme.bodyMedium),
            ),
        ]);
        break;
    }
    return Scaffold(
      appBar: AppBar(
          title: Text(widget.cameraName.isEmpty ? title : '${widget.cameraName} · $title')),
      body: body,
    );
  }
}
