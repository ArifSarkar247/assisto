// cctvdirect (row 60) — the three screens the owner approved on 24 Dec
// (owner_actions/mockups/03_cctv_direct_scan / _channels / _result):
//   1. scan: find Hikvision / Dahua recorders on this Wi-Fi (no cloud account)
//   2. channels: the DVR password (kept ONLY in this phone's secure storage)
//      and which cameras to watch, with the plan's real camera prices
//   3. result: what really works — pictures, light stream, DVR alerts,
//      playback, watching from outside (the honest gateway-phone line).
//
// Owner conditions: current prices (the plan's included cameras and the extra
// camera price come from the server's watchman limits — the server also
// enforces and charges them on POST shop/sites/<id>/cameras); keep the honest
// gateway-phone line. The DVR password never goes to the Assisto server: the
// server row carries host / channel / user name only (clean_source drops any
// secret), the password stays in DirectVault.
import 'dart:typed_data';

import 'package:flutter/material.dart';

import '../config.dart';
import '../ds/ds.dart';
import '../ipcam/lan_grid_logic.dart' show LanCam;
import '../ipcam/lan_grid_screen.dart';
import '../l10n/app_localizations.dart';
import '../screens/watchman/watchman_source.dart';
import '../theme.dart' show AssistoTokens;
import '../widgets/local_digits.dart';
import 'direct_discovery.dart';
import 'direct_engine.dart';
import 'direct_vault.dart';

typedef DirectScanFn = Future<ScanResult> Function({bool sweep});
typedef DirectConnectFn = Future<DirectSession> Function(String host, String user, String pass, String brand);

/// Everything the screens reach outside the phone, injectable for tests and
/// the screenshot gallery.
class DirectDeps {
  final DirectScanFn scan;
  final DirectConnectFn connect;
  final DirectVault vault;
  final Future<List<String>> Function() localIps;

  /// Opens the Wi-Fi live grid with these cameras (default: LanGridScreen).
  final void Function(BuildContext context, List<LanCam> cams)? openGrid;
  DirectDeps({DirectScanFn? scan, DirectConnectFn? connect, DirectVault? vault,
      Future<List<String>> Function()? localIps, this.openGrid})
      : scan = scan ?? (({bool sweep = false}) => scanLan(sweep: sweep)),
        connect = connect ?? ((h, u, p, b) => DirectSession.connect(h, u, p, brand: b)),
        vault = vault ?? DirectVault(),
        localIps = localIps ?? localIpv4s;

  void open(BuildContext context, List<LanCam> cams) {
    final o = openGrid;
    if (o != null) {
      o(context, cams);
      return;
    }
    Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => LanGridScreen(cams: cams)));
  }
}

String _brandName(String b) => switch (b) { 'hikvision' => 'Hikvision', 'dahua' => 'Dahua', _ => '' };

/// 'NVR' | 'DVR' | '' from a model / device type string.
String directKindOf(String model) {
  final m = model.toUpperCase();
  if (m.contains('NVR')) return 'NVR';
  if (m.contains('DVR') || m.contains('XVR') || m.contains('HQHI') || m.contains('HUHI') || m.startsWith('DS-7')) {
    return 'DVR';
  }
  return '';
}

String directTitle(String brand, String kindOrModel) {
  final k = kindOrModel == 'NVR' || kindOrModel == 'DVR' ? kindOrModel : directKindOf(kindOrModel);
  final b = _brandName(brand);
  return [b, k].where((e) => e.isNotEmpty).join(' ');
}

String directErrorText(AppLocalizations t, Object e, BuildContext context) {
  if (e is! DirectFailure) return t.cdrErrGeneric;
  return switch (e.code) {
    DirectError.wrongPassword =>
      e.attemptsLeft == null ? t.cdrErrWrongPass : t.cdrErrWrongPassLeft(ld(context, e.attemptsLeft)),
    DirectError.accountLocked =>
      e.retryAfter == null ? t.cdrErrLocked : t.cdrErrLockedFor(ld(context, ((e.retryAfter! + 59) ~/ 60))),
    DirectError.unsupportedFirmware => t.cdrErrFirmware,
    DirectError.apiDisabled => t.cdrErrApiOff,
    DirectError.notOnThisWifi => t.cdrErrNotOnWifi,
    DirectError.deviceOffline => t.cdrErrOffline,
    DirectError.notHikDahua => t.cdrErrNotHikDahua,
    DirectError.notActivated => t.cdrErrNotActivated,
    DirectError.noChannels => t.cdrErrNoChannels,
    _ => t.cdrErrGeneric,
  };
}

enum DirectNoteKind { info, warn, ok, danger }

/// A tinted note box (the mockups' blue / amber / green boxes).
class DirectNote extends StatelessWidget {
  final IconData icon;
  final String text;
  final DirectNoteKind kind;
  const DirectNote(this.icon, this.text, {super.key, this.kind = DirectNoteKind.info});

  @override
  Widget build(BuildContext context) {
    final a = AssistoTokens.of(context);
    final ds = DsTokens.of(context);
    final (bg, ink) = switch (kind) {
      DirectNoteKind.info => (a.infoContainer, a.onInfoContainer),
      DirectNoteKind.warn => (a.warningContainer, a.onWarningContainer),
      DirectNoteKind.ok => (a.successContainer, a.onSuccessContainer),
      DirectNoteKind.danger => (ds.dangerBg, ds.dangerInk),
    };
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(Gap.lg),
      decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(DsRadius.card)),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(icon, color: ink, size: 22),
        const SizedBox(width: Gap.md),
        Expanded(child: Text(text, style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: ink))),
      ]),
    );
  }
}

class _IconBox extends StatelessWidget {
  final IconData icon;
  final bool muted;
  const _IconBox(this.icon, {this.muted = false});
  @override
  Widget build(BuildContext context) {
    final t = DsTokens.of(context);
    return Container(
      width: 44,
      height: 44,
      decoration: BoxDecoration(
          color: muted ? t.cardAlt : t.primarySoft, borderRadius: BorderRadius.circular(DsRadius.card)),
      child: Icon(icon, color: muted ? t.muted : t.primaryInk),
    );
  }
}

Widget _bottomBar(Widget child) => SafeArea(
      top: false,
      child: Padding(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.lg), child: child),
    );

// =================================================================== 1 scan
class DirectScanScreen extends StatefulWidget {
  final WatchmanSource source;
  final Map<String, dynamic> site;
  final Map<String, dynamic> limits;
  final DirectDeps? deps;
  const DirectScanScreen({super.key, required this.source, required this.site, required this.limits, this.deps});

  @override
  State<DirectScanScreen> createState() => _DirectScanScreenState();
}

class _DirectScanScreenState extends State<DirectScanScreen> {
  late final DirectDeps _d = widget.deps ?? DirectDeps();
  bool _scanning = true;
  bool _deep = false;
  ScanResult? _res;
  String _net = '';
  List<DirectLogin> _saved = const [];

  @override
  void initState() {
    super.initState();
    _loadSaved();
    _scan();
  }

  Future<void> _loadSaved() async {
    final s = await _d.vault.all();
    if (mounted) setState(() => _saved = s);
  }

  Future<void> _scan({bool sweep = false}) async {
    setState(() {
      _scanning = true;
      _deep = _deep || sweep;
    });
    try {
      final ips = await _d.localIps();
      final p = ips.where(isPrivateIpv4).toList();
      if (p.isNotEmpty) _net = '${p.first.substring(0, p.first.lastIndexOf('.'))}.x';
    } catch (_) {} // best-effort: the Wi-Fi range is only a hint in the searching line
    ScanResult r;
    try {
      r = await _d.scan(sweep: sweep);
    } catch (_) {
      r = const ScanResult([]);
    }
    if (!mounted) return;
    setState(() {
      _res = r;
      _scanning = false;
    });
  }

  Future<void> _typeIp() async {
    final host = await showDialog<String>(context: context, builder: (_) => const _IpDialog());
    if (host == null || !mounted) return;
    _open(FoundDevice(host));
  }

  void _open(FoundDevice f) {
    Navigator.of(context).push(MaterialPageRoute<void>(
        builder: (_) => DirectChannelsScreen(
              source: widget.source,
              site: widget.site,
              limits: widget.limits,
              host: f.host,
              brand: f.brand,
              model: f.model,
              deps: _d,
            )));
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final found = _res?.devices ?? const <FoundDevice>[];
    final noWifi = _res?.error == DirectError.notOnThisWifi;
    return Scaffold(
      appBar: AppBar(title: Text(t.cdrScanTitle)),
      bottomNavigationBar: _bottomBar(DsButton.secondary(
        key: const ValueKey('cdr-type-ip'),
        label: t.cdrTypeIp,
        icon: Icons.edit_rounded,
        expand: true,
        onPressed: _typeIp,
      )),
      body: ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xl), children: [
        if (_scanning)
          Row(children: [
            const SizedBox(width: 24, height: 24, child: CircularProgressIndicator(strokeWidth: 3)),
            const SizedBox(width: Gap.md),
            Expanded(
                child: Text(_net.isEmpty ? t.cdrSearching : t.cdrSearchingOn(ld(context, _net)),
                    style: tx.bodyLarge?.copyWith(color: ds.text))),
          ]),
        if (noWifi) ...[
          DirectNote(Icons.wifi_off_rounded, t.cdrNotOnWifi, kind: DirectNoteKind.warn),
          const SizedBox(height: Gap.sm),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: DsButton(label: t.cdrSearchAgain, kind: DsButtonKind.ghost, onPressed: () => _scan()),
          ),
        ],
        if (_saved.isNotEmpty) ...[
          DsSectionHeader(t.cdrOnPhone),
          DsGroup(margin: EdgeInsets.zero, children: [
            for (final l in _saved)
              DsListRow(
                key: ValueKey('cdr-saved-${l.id}'),
                leading: const _IconBox(Icons.live_tv_rounded),
                title: directTitle(l.info.brand, l.info.kind.isNotEmpty ? l.info.kind : l.info.model),
                subtitle: t.cdrOnPhoneSub(ld(context, l.chosen.length)),
                trailing: const Icon(Icons.chevron_right_rounded),
                onTap: () => _d.open(context, [
                  for (final (i, s) in l.streams().indexed)
                    LanCam(t.cdrChNoName(ld(context, l.chosen[i].no)), s.sub, s.main),
                ]),
              ),
          ]),
        ],
        if (!_scanning && !noWifi) ...[
          DsSectionHeader(t.cdrFound(ld(context, found.length))),
          if (found.isEmpty) ...[
            Text(t.cdrNothingFound, style: tx.bodyLarge?.copyWith(color: ds.muted)),
            if (!_deep)
              Align(
                alignment: AlignmentDirectional.centerStart,
                child: DsButton(
                    key: const ValueKey('cdr-deeper'),
                    label: t.cdrSearchDeeper,
                    kind: DsButtonKind.ghost,
                    onPressed: () => _scan(sweep: true)),
              ),
          ] else
            DsGroup(margin: EdgeInsets.zero, children: [
              for (final f in found)
                DsListRow(
                  key: ValueKey('cdr-found-${f.ip}'),
                  leading: _IconBox(f.brand.isEmpty ? Icons.videocam_rounded : Icons.dns_rounded,
                      muted: f.brand.isEmpty),
                  title: f.brand.isEmpty ? t.cdrUnknownCamera : directTitle(f.brand, f.model),
                  subtitle: [
                    if (f.model.isNotEmpty && f.brand.isNotEmpty) f.model,
                    ld(context, f.ip),
                    if (f.brand.isEmpty) t.cdrBrandUnknown,
                    if (f.activated == false) t.cdrNotActivatedShort,
                  ].join(' · '),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: () => _open(f),
                ),
            ]),
        ],
        const SizedBox(height: Gap.lg),
        DirectNote(Icons.cloud_off_rounded, t.cdrNoCloud),
        const SizedBox(height: Gap.lg),
        DirectNote(Icons.info_outline_rounded, t.cdrGatewayLine, kind: DirectNoteKind.warn),
      ]),
    );
  }
}

/// "Type the IP": owns its text controller, so it is disposed only after
/// the dialog's closing animation.
class _IpDialog extends StatefulWidget {
  const _IpDialog();
  @override
  State<_IpDialog> createState() => _IpDialogState();
}

class _IpDialogState extends State<_IpDialog> {
  final _c = TextEditingController();
  String? _err;

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return AlertDialog(
      title: Text(t.cdrTypeIp),
      content: TextField(
        key: const ValueKey('cdr-ip'),
        controller: _c,
        autofocus: true,
        keyboardType: const TextInputType.numberWithOptions(decimal: true),
        decoration: InputDecoration(labelText: t.cdrIpLabel, hintText: t.cdrIpHint, errorText: _err),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.of(context).pop(), child: Text(t.cdrCancel)),
        FilledButton(
          key: const ValueKey('cdr-ip-next'),
          onPressed: () {
            final v = _c.text.trim();
            final ok = RegExp(r'^(\d{1,3}\.){3}\d{1,3}(:\d{1,5})?$').hasMatch(v) &&
                isPrivateIpv4(v.split(':').first);
            if (!ok) {
              setState(() => _err = t.cdrIpBad);
              return;
            }
            Navigator.of(context).pop(v);
          },
          child: Text(t.cdrNext),
        ),
      ],
    );
  }
}

// =============================================================== 2 channels
class DirectChannelsScreen extends StatefulWidget {
  final WatchmanSource source;
  final Map<String, dynamic> site;
  final Map<String, dynamic> limits;
  final String host;
  final String brand;
  final String model;
  final DirectDeps deps;

  /// Gallery / tests: start with this session already open.
  final DirectSession? initialSession;
  final List<DirectChannel>? initialChannels;
  const DirectChannelsScreen({
    super.key,
    required this.source,
    required this.site,
    required this.limits,
    required this.host,
    this.brand = '',
    this.model = '',
    required this.deps,
    this.initialSession,
    this.initialChannels,
  });

  @override
  State<DirectChannelsScreen> createState() => _DirectChannelsScreenState();
}

class _DirectChannelsScreenState extends State<DirectChannelsScreen> {
  final _user = TextEditingController(text: 'admin');
  final _pass = TextEditingController();
  bool _hide = true;
  bool _busy = false;
  String? _error;
  String _progress = '';
  DirectSession? _s;
  List<DirectChannel> _chs = const [];
  final Set<int> _picked = {};
  final Map<int, Future<Uint8List?>> _thumbs = {};

  int get _included => (widget.limits['included_cameras'] as num?)?.toInt() ?? 0;
  int get _cost => (widget.limits['credits_per_extra_camera'] as num?)?.toInt() ?? 0;
  int get _days => (widget.limits['period_days'] as num?)?.toInt() ?? 30;

  @override
  void initState() {
    super.initState();
    if (widget.initialSession != null) {
      _s = widget.initialSession;
      _setChannels(widget.initialChannels ?? const []);
    }
  }

  @override
  void dispose() {
    _user.dispose();
    _pass.dispose();
    _s?.close();
    super.dispose();
  }

  void _setChannels(List<DirectChannel> chs) {
    _chs = chs;
    _picked.clear();
    final want = _included > 0 ? _included : 1;
    for (final c in chs) {
      if (_picked.length >= want) break;
      if (c.online != false) _picked.add(c.no);
    }
  }

  String get _title {
    final s = _s;
    if (s != null) return directTitle(s.info.brand, s.info.kind.isNotEmpty ? s.info.kind : s.info.model);
    final t = directTitle(widget.brand, widget.model);
    return t.isEmpty ? widget.host : t;
  }

  Future<void> _connect() async {
    final t = AppLocalizations.of(context);
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      _s?.close();
      final s = await widget.deps.connect(widget.host, _user.text.trim(), _pass.text, widget.brand);
      final chs = await s.channels();
      if (!mounted) {
        s.close();
        return;
      }
      setState(() {
        _s = s;
        _setChannels(chs);
        _thumbs.clear();
        _busy = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = directErrorText(t, e, context);
      });
    }
  }

  Future<void> _add() async {
    final t = AppLocalizations.of(context);
    final s = _s;
    if (s == null) return;
    final chosen = [for (final c in _chs) if (_picked.contains(c.no)) c];
    if (chosen.isEmpty) {
      setState(() => _error = t.cdrPickOne);
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    final siteId = (widget.site['id'] as num?)?.toInt() ?? 0;
    final info = s.info;
    final rows = <Map<String, dynamic>>[];
    try {
      for (final c in chosen) {
        setState(() => _progress = t.cdrAdding(ld(context, rows.length + 1), ld(context, chosen.length)));
        // the password is NOT in this body (the server drops secrets anyway)
        rows.add(await widget.source.addCamera(siteId, {
          'name': c.name.isEmpty ? t.cdrChNoName('${c.no}') : t.cdrCh('${c.no}', c.name),
          'kind': 'shopbox',
          'vendor': info.brand,
          'source': {
            'host': info.host.split(':').first,
            'port': info.rtspPort,
            'channel': c.no,
            'stream': c.hasSub ? 'sub' : 'main',
            if (_user.text.trim().isNotEmpty) 'username': _user.text.trim(),
          },
        }));
      }
    } catch (e) {
      // e.g. the plan's camera limit (the server's honest 402 text): keep
      // what was added, say why the rest was not, add nothing twice
      final done = [for (final c in chosen.take(rows.length)) c];
      if (done.isNotEmpty) {
        final prev = await widget.deps.vault.all();
        final old = prev.where((l) => l.id == DirectLogin(info, '', '', const []).id).toList();
        await widget.deps.vault.save(DirectLogin(
            info, _user.text.trim(), _pass.text, [...?old.firstOrNull?.chosen, ...done]));
      }
      if (!mounted) return;
      setState(() {
        _busy = false;
        _progress = '';
        _error = wmError(e) ?? t.cdrErrGeneric;
        _chs = [for (final c in _chs) if (!done.contains(c)) c];
        _picked.removeAll(done.map((c) => c.no));
      });
      return;
    }
    final added = [for (final c in chosen.take(rows.length)) c];
    final prev = await widget.deps.vault.all();
    final old = prev.where((l) => l.id == DirectLogin(info, '', '', const []).id).firstOrNull;
    final login = DirectLogin(info, _user.text.trim(), _pass.text, added);
    // one saved login per recorder: channels added earlier stay on the phone
    await widget.deps.vault.save(DirectLogin(info, login.user, login.pass, [
      ...?old?.chosen.where((c) => !added.any((a) => a.no == c.no)),
      ...added,
    ]));
    // the honest checks
    var pics = 0;
    for (final c in added) {
      try {
        await s.snapshot(c.no);
        pics++;
      } catch (_) {} // best-effort: the result page counts the cameras that sent a picture
    }
    var alerts = false;
    final token = rows.isEmpty ? '' : (rows.first['camera_token'] ?? '').toString();
    if (token.isNotEmpty) {
      try {
        await s.setAlarmPush(
            Uri.parse('${AppConfig.apiBase}${AppConfig.apiPrefix}/shop/hook/${info.brand}/$token'));
        alerts = true;
      } catch (_) {} // best-effort: the result page shows alerts as not set
    }
    final gw = widget.site['gateway_state'];
    final outside = widget.site['gateway'] == 'phone' && gw is Map && gw['online'] == true;
    final streams = login.streams();
    final report = DirectReport(
      title: directTitle(info.brand, info.kind.isNotEmpty ? info.kind : info.model),
      host: info.host.split(':').first,
      total: added.length,
      pictures: pics,
      lightAll: added.every((c) => c.hasSub),
      alerts: alerts,
      outside: outside,
      cams: [
        for (final (i, st) in streams.indexed)
          LanCam(added[i].name.isEmpty ? t.cdrChNoName('${added[i].no}') : added[i].name, st.sub, st.main),
      ],
    );
    if (!mounted) return;
    setState(() {
      _busy = false;
      _progress = '';
    });
    await Navigator.of(context).pushReplacement(MaterialPageRoute<void>(
        builder: (_) => DirectResultScreen(report: report, deps: widget.deps)));
  }

  Widget _tile(DirectChannel c) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final a = AssistoTokens.of(context);
    final on = _picked.contains(c.no);
    final dead = c.online == false;
    final name = dead ? t.cdrNoSignal : c.name;
    final label = name.isEmpty ? t.cdrChNoName(ld(context, c.no)) : t.cdrCh(ld(context, c.no), name);
    // a still that fails (no signal, busy DVR) just keeps the camera icon
    final thumb = dead || _s == null
        ? null
        : _thumbs.putIfAbsent(
            c.no, () => _s!.snapshot(c.no, sub: true).then<Uint8List?>((b) => b, onError: (Object _) => null));
    return Semantics(
      selected: on,
      button: true,
      label: label,
      child: InkWell(
        key: ValueKey('cdr-ch-${c.no}'),
        borderRadius: BorderRadius.circular(DsRadius.card),
        onTap: _busy
            ? null
            : () => setState(() {
                  if (!_picked.remove(c.no)) _picked.add(c.no);
                  _error = null;
                }),
        child: Container(
          clipBehavior: Clip.antiAlias,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(DsRadius.card),
            border: Border.all(color: on ? ds.primary : ds.border, width: on ? 3 : 1),
            // a camera tile is dark in both themes (like a video frame)
            gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: dead
                    ? [a.callSurface, a.callSurface]
                    : [Color.lerp(a.callSurface, Colors.blueGrey, 0.35)!, a.callSurface]),
          ),
          child: Stack(fit: StackFit.expand, children: [
            Center(child: Icon(dead ? Icons.videocam_off_rounded : Icons.videocam_rounded, color: Colors.white54, size: 34)),
            if (thumb != null)
              FutureBuilder<Uint8List?>(
                future: thumb,
                builder: (_, snap) => snap.data != null
                    ? Image.memory(snap.data!, fit: BoxFit.cover, gaplessPlayback: true)
                    : const SizedBox.shrink(),
              ),
            PositionedDirectional(
              start: 0,
              end: 0,
              bottom: 0,
              child: Container(
                color: Colors.black.withValues(alpha: 0.85),
                padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: 6),
                child: Text(label,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context)
                        .textTheme
                        .labelLarge
                        ?.copyWith(color: Colors.white, fontWeight: FontWeight.w700)),
              ),
            ),
            PositionedDirectional(
              top: 6,
              end: 6,
              child: on
                  ? Container(
                      decoration: BoxDecoration(color: ds.primary, shape: BoxShape.circle),
                      padding: const EdgeInsets.all(2),
                      child: Icon(Icons.check_rounded, size: 20, color: ds.onPrimary))
                  : const Icon(Icons.radio_button_unchecked_rounded, size: 26, color: Colors.white),
            ),
          ]),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final connected = _s != null;
    return Scaffold(
      appBar: AppBar(title: Text(_title)),
      bottomNavigationBar: _bottomBar(Column(mainAxisSize: MainAxisSize.min, children: [
        if (_progress.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(bottom: Gap.sm),
            child: Text(_progress, style: tx.bodyMedium?.copyWith(color: ds.muted)),
          ),
        connected
            ? DsButton(
                key: const ValueKey('cdr-add'),
                label: t.cdrAddN(ld(context, _picked.length)),
                icon: Icons.add_rounded,
                expand: true,
                busy: _busy,
                onPressed: _picked.isEmpty ? null : _add)
            : DsButton(
                key: const ValueKey('cdr-connect'),
                label: t.cdrConnect,
                icon: Icons.login_rounded,
                expand: true,
                busy: _busy,
                onPressed: _connect),
      ])),
      body: ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xl), children: [
        Text(t.cdrUser, style: tx.titleSmall?.copyWith(color: ds.text, fontWeight: FontWeight.w600)),
        const SizedBox(height: Gap.xs),
        TextField(
          key: const ValueKey('cdr-user'),
          controller: _user,
          enabled: !_busy,
          autocorrect: false,
          decoration: const InputDecoration(prefixIcon: Icon(Icons.person_outline_rounded)),
        ),
        const SizedBox(height: Gap.md),
        Text(t.cdrPass, style: tx.titleSmall?.copyWith(color: ds.text, fontWeight: FontWeight.w600)),
        const SizedBox(height: Gap.xs),
        TextField(
          key: const ValueKey('cdr-pass'),
          controller: _pass,
          enabled: !_busy,
          obscureText: _hide,
          autocorrect: false,
          enableSuggestions: false,
          decoration: InputDecoration(
            prefixIcon: const Icon(Icons.key_rounded),
            suffixIcon: IconButton(
              tooltip: t.cdrShowPass,
              icon: Icon(_hide ? Icons.visibility_rounded : Icons.visibility_off_rounded),
              onPressed: () => setState(() => _hide = !_hide),
            ),
          ),
          onSubmitted: (_) => connected ? null : _connect(),
        ),
        const SizedBox(height: Gap.md),
        DirectNote(Icons.lock_rounded, t.cdrPassLocal, kind: DirectNoteKind.ok),
        if (_error != null) ...[
          const SizedBox(height: Gap.md),
          DirectNote(Icons.error_outline_rounded, _error!, kind: DirectNoteKind.danger),
        ],
        if (connected) ...[
          DsSectionHeader(t.cdrWhich(ld(context, _picked.length))),
          GridView.count(
            crossAxisCount: 2,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            mainAxisSpacing: Gap.md,
            crossAxisSpacing: Gap.md,
            childAspectRatio: 1.55,
            children: [for (final c in _chs) _tile(c)],
          ),
          const SizedBox(height: Gap.md),
          Text(t.cdrCostLine(ld(context, _included), ld(context, _cost), ld(context, _days)),
              style: tx.bodyMedium?.copyWith(color: ds.muted)),
        ],
      ]),
    );
  }
}

// ================================================================= 3 result
/// What the add + check really found (no password inside; the stream URLs
/// in [cams] carry it only for the on-phone player).
class DirectReport {
  final String title;
  final String host;
  final int total;
  final int pictures;
  final bool lightAll;
  final bool alerts;
  final bool outside;
  final List<LanCam> cams;
  const DirectReport({
    required this.title,
    required this.host,
    required this.total,
    required this.pictures,
    required this.lightAll,
    required this.alerts,
    required this.outside,
    required this.cams,
  });
}

class DirectResultScreen extends StatelessWidget {
  final DirectReport report;
  final DirectDeps deps;
  const DirectResultScreen({super.key, required this.report, required this.deps});

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final a = AssistoTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final r = report;
    Widget mark(bool? ok) => ok == null
        ? Icon(Icons.info_outline_rounded, color: ds.muted, size: 28)
        : ok
            ? Icon(Icons.check_circle_rounded, color: a.success, size: 28)
            : Icon(Icons.error_outline_rounded, color: AssistoTokens.of(context).warning, size: 28);
    Widget row(String key, bool? ok, String title, String sub, {VoidCallback? onTap}) => DsListRow(
          key: ValueKey('cdr-chk-$key'),
          leading: mark(ok),
          title: title,
          subtitle: sub,
          trailing: onTap == null ? null : const Icon(Icons.chevron_right_rounded),
          onTap: onTap,
        );
    return Scaffold(
      appBar: AppBar(title: Text(t.cdrResultTitle)),
      bottomNavigationBar: _bottomBar(DsButton(
        key: const ValueKey('cdr-open'),
        label: t.cdrOpenCameras,
        expand: true,
        onPressed: r.cams.isEmpty ? null : () => deps.open(context, r.cams),
      )),
      body: ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xl), children: [
        DsHeroCard(
          child: Row(children: [
            Container(
              width: 52,
              height: 52,
              decoration: BoxDecoration(
                  color: r.pictures > 0 ? a.successContainer : a.warningContainer,
                  borderRadius: BorderRadius.circular(DsRadius.card)),
              child: Icon(r.pictures > 0 ? Icons.verified_rounded : Icons.error_outline_rounded,
                  color: r.pictures > 0 ? a.success : a.warning, size: 30),
            ),
            const SizedBox(width: Gap.lg),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(r.pictures > 0 ? t.cdrLiveN(ld(context, r.pictures)) : t.cdrLiveNone,
                    style: tx.titleLarge?.copyWith(color: ds.text, fontWeight: FontWeight.w700)),
                Text('${r.title} · ${ld(context, r.host)}', style: tx.bodyLarge?.copyWith(color: ds.muted)),
              ]),
            ),
          ]),
        ),
        const SizedBox(height: Gap.md),
        DsGroup(margin: EdgeInsets.zero, children: [
          row('video', r.pictures == r.total && r.total > 0, t.cdrChkVideo,
              t.cdrChkVideoSub(ld(context, r.pictures), ld(context, r.total))),
          row('light', r.lightAll, t.cdrChkLight,
              r.lightAll ? t.cdrChkLightOk(ld(context, r.total)) : t.cdrChkLightNo),
          row('alerts', r.alerts, t.cdrChkAlerts, r.alerts ? t.cdrChkAlertsOn : t.cdrChkAlertsNo),
          row('playback', null, t.cdrChkPlayback, t.cdrChkPlaybackSub),
          row('outside', r.outside, t.cdrChkOutside, r.outside ? t.cdrChkOutsideOk : t.cdrChkOutsideNo,
              onTap: r.outside
                  ? null
                  : () => showAppSheet<void>(
                        context: context,
                        builder: (ctx) => SafeArea(
                          child: Padding(
                            padding: const EdgeInsets.all(Gap.lg),
                            child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
                              Text(t.cdrOutsideHowTitle, style: tx.titleLarge),
                              const SizedBox(height: Gap.sm),
                              Text(t.cdrOutsideHowBody, style: tx.bodyLarge),
                              const SizedBox(height: Gap.lg),
                              DsButton.secondary(
                                  key: const ValueKey('cdr-outside-close'),
                                  label: t.cdrClose,
                                  expand: true,
                                  onPressed: () => Navigator.of(ctx).pop()),
                            ]),
                          ),
                        ),
                      )),
        ]),
      ]),
    );
  }
}
