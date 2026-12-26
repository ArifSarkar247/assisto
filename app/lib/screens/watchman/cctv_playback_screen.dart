import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api.dart';
import '../../ds/ds.dart';
import '../../l10n/app_localizations.dart';
import '../../messaging/media/video_ctl.dart';
import '../../plans_v2/buy_inside.dart';
import '../../state.dart';
import '../../widgets/app_sheet.dart' show withNavBarInset;
import 'watchman_source.dart';
import 'watchman_widgets.dart';

/// gap-cctv3: the camera's OWN recordings (SD card, else Imou cloud storage)
/// through the brand cloud — server: POST cctv/connect/cameras/<id>/stream
/// {kind: playback, start, end} (epoch seconds, at most one hour).
abstract class CctvPlaybackSource {
  Future<Map<String, dynamic>> playback(int cameraId, int startEpoch, int endEpoch);
}

/// imou-rt: the day's recording list (GET cctv/connect/cameras/<id>/
/// recordings?day=YYYY-MM-DD) — marks which hours hold a recording BEFORE
/// any video link is made, and says when the camera is offline / its link
/// must be renewed. Optional: a source without it keeps the tap-an-hour flow.
abstract class CctvRecordingsListSource {
  Future<Map<String, dynamic>> recordings(int cameraId, String day);
}

/// imou-rt (7 Dec): a playback answer with an `id` is metered like cloud
/// live — touch while it plays, end with the seconds when it stops (the
/// owner's monthly data meter + cap). Optional; best effort, never blocks.
abstract class CctvPlaybackMeterSource {
  Future<void> meterTouch(int cameraId, String id);
  Future<void> meterEnd(int cameraId, String id, int seconds);
}

class ApiCctvPlaybackSource
    implements CctvPlaybackSource, CctvRecordingsListSource, CctvPlaybackMeterSource {
  final ApiClient api;
  ApiCctvPlaybackSource(this.api);
  @override
  Future<void> meterTouch(int cameraId, String id) async {
    await api.postJson('/watchman/cameras/$cameraId/vendor_live/$id/touch', const {});
  }

  @override
  Future<void> meterEnd(int cameraId, String id, int seconds) async {
    await api.postJson('/watchman/cameras/$cameraId/vendor_live/$id/end', {'seconds': seconds});
  }
  @override
  Future<Map<String, dynamic>> recordings(int cameraId, String day) =>
      api.getJson('/cctv/connect/cameras/$cameraId/recordings?day=$day');
  @override
  Future<Map<String, dynamic>> playback(int cameraId, int startEpoch, int endEpoch) =>
      api.postJson('/cctv/connect/cameras/$cameraId/stream',
          {'kind': 'playback', 'start': startEpoch, 'end': endEpoch});
}

/// cctv-a: the display name of a recordings brand other than Imou ("" for
/// Imou / unknown — the screen then keeps its Imou words).
String pbBrandName(String brand) => switch (brand) {
      'ezviz' => 'EZVIZ',
      'dahua' => 'Dahua',
      _ => '',
    };

/// cctv-a: the brand's own phone app (where recording is switched on).
String pbBrandApp(String brand) => switch (brand) {
      'ezviz' => 'EZVIZ',
      'dahua' => 'DMSS',
      _ => 'Imou Life',
    };

/// What one hour of the day turned out to hold (after the owner asked).
enum PbHour { unknown, recorded, empty }

/// The plain-language reason a playback could not start.
enum PbProblem { none, noRecording, sdkOnly, notConfigured, revoked, network, offline, cap }

PbProblem pbProblemOf(Object e) {
  if (e is ApiException) {
    // imou-rt: the stream endpoint names its reason in "error" (core
    // shop_views._err), not "reason"/"code" — read both
    final r = e.reason ?? (e.body?['error'] ?? '').toString();
    if (r == 'vendor_no_stream') return PbProblem.noRecording;
    if (r == 'vendor_not_configured') return PbProblem.notConfigured;
    if (r == 'vendor_revoked') return PbProblem.revoked;
    if (r == 'relay_cap') return PbProblem.cap; // imou-rt: monthly data limit
    // cctv-d: the camera is offline / the brand account needs relinking —
    // say so instead of "check the internet"
    if (r == 'vendor_offline' || r == 'device_offline') return PbProblem.offline;
    if (r == 'vendor_reauth' || r == 'vendor_token_expired') return PbProblem.revoked;
  }
  return PbProblem.network;
}

/// gap-cctv3: a day timeline (24 hours, Bangla digits in Bangla) — tap an
/// hour → the camera's recording list for it + a low-data HLS player.
/// Honest: no recording = "needs an SD card or an Imou cloud plan"; a camera
/// whose firmware can't stream to apps = "open it in Imou Life".
class CctvPlaybackScreen extends StatefulWidget {
  final int cameraId;
  final String cameraName;
  final CctvPlaybackSource? source;

  /// cctv-a: whose cloud plays the recording — "imou" (or "" from an older
  /// server: the Imou words), "ezviz" or "dahua" (the words name THAT brand
  /// and its own app, never Imou).
  final String brand;

  /// Tests: "now" (the timeline never offers the future).
  final DateTime Function()? clock;
  const CctvPlaybackScreen(
      {super.key,
      required this.cameraId,
      this.cameraName = '',
      this.source,
      this.clock,
      this.brand = ''});

  @override
  State<CctvPlaybackScreen> createState() => _CctvPlaybackScreenState();
}

class _CctvPlaybackScreenState extends State<CctvPlaybackScreen> {
  late final CctvPlaybackSource _src =
      widget.source ?? ApiCctvPlaybackSource(context.read<AppState>().api);
  int _daysBack = 0; // 0 today, 1 yesterday … 6
  int? _hour;
  final Map<String, PbHour> _hours = {}; // 'daysBack:hour' -> what it held
  bool _busy = false;
  PbProblem _problem = PbProblem.none;
  List<Map<String, dynamic>> _records = const [];
  String _source = '';
  VideoCtl? _ctl;
  bool _playErr = false;

  DateTime get _now => (widget.clock ?? DateTime.now)();

  /// imou-rt: the day list's verdict for the camera (offline / relink), shown
  /// above the timeline; PbProblem.none when fine or unknown.
  PbProblem _dayProblem = PbProblem.none;
  int _dayCount = -1; // recordings found that day (-1 = not asked)

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadDay());
  }

  String _dayKey(int back) {
    final d = _dayStart(back);
    return '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
  }

  Future<void> _loadDay() async {
    final Object src = _src;
    if (src is! CctvRecordingsListSource) return;
    final back = _daysBack;
    Map<String, dynamic> r;
    try {
      r = await src.recordings(widget.cameraId, _dayKey(back));
    } catch (_) {
      return; // the hour taps still work
    }
    if (!mounted || back != _daysBack) return;
    final state = (r['state'] ?? '').toString();
    setState(() {
      _dayProblem = state == 'offline'
          ? PbProblem.offline
          : state == 'relink'
              ? PbProblem.revoked
              : PbProblem.none;
      if (state != 'ok' && state != 'none') return;
      final segs = wmList(r['segments']);
      _dayCount = segs.length;
      final day0 = _dayStart(back);
      final rec = <int>{};
      for (final sg in segs) {
        final a = DateTime.fromMillisecondsSinceEpoch(((sg['start'] as num) * 1000).round());
        final b = DateTime.fromMillisecondsSinceEpoch(((sg['end'] as num) * 1000).round());
        for (var h = 0; h < 24; h++) {
          final hs = day0.add(Duration(hours: h));
          if (a.isBefore(hs.add(const Duration(hours: 1))) && b.isAfter(hs)) rec.add(h);
        }
      }
      for (var h = 0; h < 24; h++) {
        if (day0.add(Duration(hours: h)).isAfter(_now)) continue;
        _hours['$back:$h'] = rec.contains(h) ? PbHour.recorded : PbHour.empty;
      }
    });
  }

  DateTime _dayStart(int back) {
    final n = _now;
    return DateTime(n.year, n.month, n.day - back);
  }

  @override
  void dispose() {
    _closePlayer();
    super.dispose();
  }

  String _capText = '';

  /// imou-rt: the monthly data limit -> the in-place buy (same entry as
  /// cloud live: plans_v2 'cctv_relay'), then the same hour again.
  Future<void> _buyMore() async {
    final ok = await BuyInside.open(context, 'cctv_relay');
    if (ok && mounted && _hour != null) await _open(_hour!);
  }

  // imou-rt: the metered playback session (id from the server, start time)
  String? _meterId;
  DateTime? _meterSince;
  Timer? _meterTick;

  void _closePlayer() {
    final c = _ctl;
    _ctl = null;
    if (c != null) {
      c.dispose().then((_) {}, onError: (Object _) {});
    }
    _meterStop();
  }

  void _meterStart(Object? id) {
    _meterStop();
    final Object src = _src;
    final mid = (id ?? '').toString();
    if (mid.isEmpty || src is! CctvPlaybackMeterSource) return;
    _meterId = mid;
    _meterSince = _now;
    _meterTick = Timer.periodic(const Duration(seconds: 60), (_) {
      if (_ctl?.state.value.playing == true) {
        src.meterTouch(widget.cameraId, mid).then((_) {}, onError: (Object _) {});
      }
    });
  }

  void _meterStop() {
    _meterTick?.cancel();
    _meterTick = null;
    final Object src = _src;
    final mid = _meterId;
    final since = _meterSince;
    _meterId = null;
    _meterSince = null;
    if (mid == null || since == null || src is! CctvPlaybackMeterSource) return;
    final secs = _now.difference(since).inSeconds;
    src.meterEnd(widget.cameraId, mid, secs < 0 ? 0 : secs).then((_) {}, onError: (Object _) {});
  }

  Future<void> _open(int hour) async {
    final start = _dayStart(_daysBack).add(Duration(hours: hour));
    var end = start.add(const Duration(hours: 1));
    if (end.isAfter(_now)) end = _now;
    if (!end.isAfter(start)) return;
    _closePlayer();
    setState(() {
      _hour = hour;
      _busy = true;
      _problem = PbProblem.none;
      _records = const [];
      _playErr = false;
    });
    final key = '$_daysBack:$hour';
    Map<String, dynamic> r;
    try {
      r = await _src.playback(widget.cameraId, start.millisecondsSinceEpoch ~/ 1000,
          end.millisecondsSinceEpoch ~/ 1000);
    } catch (e) {
      if (!mounted) return;
      final p = pbProblemOf(e);
      setState(() {
        _busy = false;
        _problem = p;
        _capText = p == PbProblem.cap && e is ApiException ? e.message : '';
        if (p == PbProblem.noRecording) _hours[key] = PbHour.empty;
      });
      return;
    }
    if (!mounted) return;
    final recs = wmList(r['records']);
    final proto = (r['proto'] ?? '').toString();
    final url = Uri.tryParse((r['url'] ?? '').toString());
    setState(() {
      _records = recs;
      _source = (r['source'] ?? '').toString();
      _hours[key] = recs.isNotEmpty || proto == 'hls' ? PbHour.recorded : PbHour.empty;
    });
    if (proto != 'hls' || url == null || !url.hasScheme) {
      setState(() {
        _busy = false;
        _problem = recs.isEmpty ? PbProblem.noRecording : PbProblem.sdkOnly;
      });
      return;
    }
    try {
      final ctl = await VideoCtls.networkFactory(url);
      if (!mounted) {
        await ctl.dispose();
        return;
      }
      _ctl = ctl;
      await ctl.init();
      await ctl.setMuted(true);
      await ctl.play();
      if (ctl.state.value.error.isNotEmpty) throw StateError(ctl.state.value.error);
      _meterStart(r['id']);
    } catch (_) {
      _closePlayer();
      if (mounted) setState(() => _playErr = true);
    }
    if (mounted) setState(() => _busy = false);
  }

  String _hhmm(String lang, int h) => wmDigits(lang, '${h.toString().padLeft(2, '0')}:00');

  /// "HH:MM" of a record time ("2026-11-17 10:05:00" from the camera).
  String _recTime(String lang, Object? v) => wmDigits(lang, pbRecordLocalHhmm(v));

  String _dayLabel(AppLocalizations t, String lang, int back) {
    if (back == 0) return t.gcvReportToday;
    if (back == 1) return t.gcvReportYesterday;
    final d = _dayStart(back);
    return wmDigits(lang, '${d.day.toString().padLeft(2, '0')}/${d.month.toString().padLeft(2, '0')}');
  }

  /// cctv-a: a brand other than Imou (EZVIZ / Dahua) gets its own words.
  bool get _otherBrand => pbBrandName(widget.brand).isNotEmpty;
  String get _brand => pbBrandName(widget.brand);
  String get _brandApp => pbBrandApp(widget.brand);

  String _problemText(AppLocalizations t) => switch (_problem) {
        PbProblem.noRecording =>
          _otherBrand ? t.gcvPbNoRecordingBrand(_brandApp) : t.gcvPbNoRecording,
        PbProblem.sdkOnly => _otherBrand ? t.gcvPbSdkOnlyBrand(_brandApp) : t.gcvPbSdkOnly,
        PbProblem.notConfigured =>
          _otherBrand ? t.gcvPbNotConfiguredBrand(_brand) : t.gcvPbNotConfigured,
        PbProblem.revoked => t.gcvPbRevoked,
        PbProblem.network => _otherBrand ? t.gcvPbNetworkBrand(_brand) : t.gcvPbNetwork,
        PbProblem.offline => t.gcvPbOffline,
        // the server's own words (bn / en) about the monthly data limit
        PbProblem.cap => _capText.isEmpty ? t.gcvPbNetwork : _capText,
        PbProblem.none => '',
      };

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final lang = wmLang(context);
    final scheme = Theme.of(context).colorScheme;
    final now = _now;
    final ctl = _ctl;
    return Scaffold(
      appBar: AppBar(
          title: Text(widget.cameraName.isEmpty
              ? t.gcvPbTitle
              : '${t.gcvPbTitle} · ${widget.cameraName}')),
      body: ListView(
        padding: withNavBarInset(context, const EdgeInsets.fromLTRB(16, 8, 16, 32)),
        children: [
          Text(_otherBrand ? t.gcvPbIntroBrand(_brand) : t.gcvPbIntro),
          const SizedBox(height: 4),
          Text(t.gcvPbLowData, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 12),
          // the day: today, yesterday and the 5 days before (an SD card
          // usually holds about a week)
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(children: [
              for (var b = 0; b < 7; b++)
                Padding(
                  padding: const EdgeInsetsDirectional.only(end: 8),
                  child: ChoiceChip(
                    key: ValueKey('gcv-pb-day-$b'),
                    label: Text(_dayLabel(t, lang, b)),
                    selected: _daysBack == b,
                    onSelected: (_) {
                      _closePlayer();
                      setState(() {
                        _daysBack = b;
                        _hour = null;
                        _problem = PbProblem.none;
                        _records = const [];
                        _dayProblem = PbProblem.none;
                        _dayCount = -1;
                      });
                      _loadDay();
                    },
                  ),
                ),
            ]),
          ),
          const SizedBox(height: 12),
          if (_dayProblem != PbProblem.none)
            _ProblemCard(
                key: ValueKey('gcv-pb-day-${_dayProblem.name}'),
                text: _dayProblem == PbProblem.offline ? t.gcvPbOffline : t.gcvPbRevoked,
                retry: t.wmRetry,
                onRetry: _loadDay),
          if (_dayCount == 0)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Text(t.gcvPbDayNone, key: const ValueKey('gcv-pb-day-none')),
            ),
          Text(t.gcvPbPickHour, style: Theme.of(context).textTheme.titleSmall),
          const SizedBox(height: 8),
          // the day timeline: 24 hour cells, 6 per row; the future is off
          GridView.count(
            key: const ValueKey('gcv-pb-timeline'),
            crossAxisCount: 6,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            mainAxisSpacing: 6,
            crossAxisSpacing: 6,
            childAspectRatio: 1.0, // cells stay >= 48 dp at 360 dp
            children: [
              for (var h = 0; h < 24; h++)
                Builder(builder: (context) {
                  final future = _dayStart(_daysBack).add(Duration(hours: h)).isAfter(now);
                  final st = _hours['$_daysBack:$h'] ?? PbHour.unknown;
                  final sel = _hour == h;
                  final bg = sel
                      ? scheme.primary
                      : st == PbHour.recorded
                          ? scheme.ds.primarySoft
                          : scheme.surfaceContainerHighest;
                  final fg = sel ? scheme.onPrimary : scheme.onSurface;
                  return Semantics(
                    button: true,
                    enabled: !future,
                    label: '${_hhmm(lang, h)}'
                        '${st == PbHour.recorded ? ', ${t.gcvPbHasRec}' : st == PbHour.empty ? ', ${t.gcvPbNoRec}' : ''}',
                    child: Material(
                      color: future ? scheme.surface : bg,
                      borderRadius: BorderRadius.circular(10),
                      child: InkWell(
                        key: ValueKey('gcv-pb-hour-$h'),
                        borderRadius: BorderRadius.circular(10),
                        onTap: future || _busy ? null : () => _open(h),
                        child: Center(
                          child: Text(wmDigits(lang, h.toString().padLeft(2, '0')),
                              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                                  color: future ? scheme.outline : fg,
                                  decoration: st == PbHour.empty
                                      ? TextDecoration.lineThrough
                                      : null)),
                        ),
                      ),
                    ),
                  );
                }),
            ],
          ),
          const SizedBox(height: 16),
          if (_busy) const LinearProgressIndicator(key: ValueKey('gcv-pb-busy')),
          if (ctl != null)
            ValueListenableBuilder<VideoCtlState>(
              valueListenable: ctl.state,
              builder: (_, st, __) => ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: AspectRatio(
                    key: const ValueKey('gcv-pb-player'),
                    aspectRatio: st.aspect,
                    child: ctl.view()),
              ),
            ),
          if (ctl != null && _source.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(
                  _source == 'cloud'
                      ? (_otherBrand ? t.gcvPbFromCloudBrand(_brand) : t.gcvPbFromCloud)
                      : t.gcvPbFromSd,
                  style: Theme.of(context).textTheme.bodySmall),
            ),
          if (_playErr)
            _ProblemCard(
                key: const ValueKey('gcv-pb-play-error'),
                text: t.gcvPbPlayFailed,
                retry: t.wmRetry,
                onRetry: _hour == null ? null : () => _open(_hour!)),
          if (_problem != PbProblem.none)
            _ProblemCard(
                key: ValueKey('gcv-pb-problem-${_problem.name}'),
                text: _problemText(t),
                retry: _problem == PbProblem.network
                    ? t.wmRetry
                    : _problem == PbProblem.cap
                        ? t.biGetCctvPlan
                        : null,
                onRetry: _problem == PbProblem.network && _hour != null
                    ? () => _open(_hour!)
                    : _problem == PbProblem.cap
                        ? _buyMore
                        : null),
          if (_records.isNotEmpty) ...[
            const SizedBox(height: 12),
            Text(t.gcvPbRecordsTitle, style: Theme.of(context).textTheme.titleSmall),
            const SizedBox(height: 4),
            for (final r in _records)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 2),
                child: Text('${_recTime(lang, r['begin'])} – ${_recTime(lang, r['end'])}'),
              ),
          ],
          if (_hour == null && !_busy) ...[
            const SizedBox(height: 8),
            Text(t.gcvPbHint, style: Theme.of(context).textTheme.bodySmall),
          ],
        ],
      ),
    );
  }
}

class _ProblemCard extends StatelessWidget {
  final String text;
  final String? retry;
  final VoidCallback? onRetry;
  const _ProblemCard({super.key, required this.text, this.retry, this.onRetry});

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 8),
        child: DsCard(
          padding: const EdgeInsets.all(12),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(text),
            if (retry != null && onRetry != null) ...[
              const SizedBox(height: 8),
              FilledButton(
                  style: FilledButton.styleFrom(minimumSize: const Size(48, 48)),
                  onPressed: onRetry,
                  child: Text(retry!)),
            ],
          ]),
        ),
      );
}

/// gap-cctv3: a recording time from the camera ("2026-11-18 07:05:00") is
/// the camera's device time, Bangladesh time (UTC+6, no daylight saving —
/// backend logic/cctv_connect/imou.py BD). Shown in the PHONE's local time,
/// so it matches the hour the user tapped even when the phone is set to
/// another zone (emulator in UTC, a Probashi relative abroad). Text that is
/// not a time is shown as it came.
String pbRecordLocalHhmm(Object? v) {
  final s = (v ?? '').toString();
  final m = RegExp(r'(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})').firstMatch(s);
  if (m == null) {
    final hm = RegExp(r'(\d{2}):(\d{2})').firstMatch(s);
    return hm == null ? s : '${hm.group(1)}:${hm.group(2)}';
  }
  int g(int i) => int.parse(m.group(i)!);
  final local = DateTime.utc(g(1), g(2), g(3), g(4), g(5))
      .subtract(const Duration(hours: 6))
      .toLocal();
  String two(int x) => x.toString().padLeft(2, '0');
  return '${two(local.hour)}:${two(local.minute)}';
}
