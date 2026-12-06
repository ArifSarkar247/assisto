import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api.dart';
import '../feature_flags.dart';
import '../l10n/app_localizations.dart';
import '../services/action_feedback.dart';
import '../state.dart';
import '../ds/ds.dart';
import '../theme.dart';
import '../widgets/app_sheet.dart' show withNavBarInset;
import '../widgets/chatnav.dart';
import '../widgets/emergency_sos_panel.dart';
import '../widgets/fam_card_section.dart' show FamCardScreen, FamCardStore;
import '../family_sos/sos_setup_card.dart'; // fcsos
import '../family_sos/sos_sms.dart'; // gap-sos
import '../family_sos/sos_numbers_sync.dart'; // sos-numbers
import 'emergency_screen.dart';
import 'fall_detect_screen.dart'; // svcclean
import '../services/sos_trigger_settings.dart'; // svcclean
import 'journey_fake_call_screen.dart';
import 'nearby_screen.dart';
import 'package:assisto/safety/ad_block_context.dart' show AdBlockedState;

/// emhub (owner order 2 Nov 17:40) — ONE Emergency hub (Bangla title from the ARB), like Safe
/// Journey is a hub. Route `emergency_hub` (flag `emergency`).
///
/// Order = urgency: SOS send (the same sosat hold-to-send panel, biggest, at
/// the top) -> 999 (dialer only, never auto-dial) -> nearest hospital / police
/// station -> family card (offline) -> blood needed -> missing person ->
/// crisis help (owner-verified numbers only) -> lost / stolen phone -> fake
/// call. Every feature also stays on its own in All services.
///
/// HARD rules kept here:
/// * the SOS button is on the FIRST frame — nothing awaits the network or the
///   phone store before it is shown (the old Emergency screen showed a
///   spinner until GET /emergency answered); contacts / countdown fill in
///   when the phone store answers and the panel reads them only when it fires;
/// * no ads: `emergency_hub` is in AdPlacements.neverScreens and carries the
///   blocked token "emergency"; this screen places no ad widget;
/// * a flag-off feature is not shown at all (never a dead tile);
/// * no image assets (2 GB phones) — icons only.
class EmergencyHubScreen extends StatefulWidget {
  const EmergencyHubScreen({
    super.key,
    this.dial,
    this.sendSos,
    this.locate,
    this.ladderLoad,
    this.famCard,
    this.open,
    this.fallOn,
    this.smsPeople,
  });

  /// gap-sos test seam: the 2 "SMS people" chosen in Get SOS ready
  /// (default: SosSmsStore on this phone).
  final Future<List<SosSmsContact>> Function()? smsPeople;

  /// svcclean: an OLD route that now lives inside Emergency ('fall_detect')
  /// lands here and opens that section on top (Back returns here).
  final String? open;

  /// svcclean test seam: is accident & fall detection on (default: the
  /// phone setting [SosTriggerSettings]).
  final Future<bool> Function()? fallOn;

  /// Route name (ChatNav / feature_registry / ad never-list).
  static const route = 'emergency_hub';

  /// Test seam: open the dialer for [number] (default: tel: via the system
  /// dialer — the user presses call; Assisto never calls by itself).
  final Future<void> Function(BuildContext context, String number)? dial;

  /// Test seams passed straight to the SOS panel.
  final Future<Map<String, dynamic>> Function(double? lat, double? lng)? sendSos;
  final Future<(double, double)?> Function()? locate;
  final Future<Map<String, dynamic>> Function()? ladderLoad;

  /// Test seam: the family card as saved on this phone.
  final Future<Map<String, dynamic>> Function()? famCard;

  /// The offline copy of the owner-verified crisis numbers (per language).
  static String crisisCacheKey(String lang) => 'emh_crisis_v1_$lang';

  /// The same cache the Emergency card screen keeps (contacts for SOS steps).
  static const emergencyCardCacheKey = 'emergency_card_cache';

  @override
  State<EmergencyHubScreen> createState() => _EmergencyHubScreenState();
}

/// A dialable number: digits only, optional leading +, 3–15 long.
final _numRx = RegExp(r'^\+?[0-9]{3,15}$');

class _EmergencyHubScreenState extends State<EmergencyHubScreen>
    with AdBlockedState<EmergencyHubScreen> {
  List<Map<String, dynamic>> _contacts = const [];
  int _countdown = 5;
  Map<String, dynamic> _fam = const {};
  List<Map<String, String>> _crisis = const [];
  bool _crisisLoaded = false;
  String? _lang;
  bool? _fallOn; // svcclean: null = not read yet

  // sos-numbers (P0): the family's saved numbers come from the server at app
  // start / sign-in; this page reloads when they land and says honestly when
  // they could not be fetched (999 still works).
  SosNumbersState _numbers = SosNumbersSync.state.value;
  bool _numbersKicked = false;

  void _onNumbers() {
    if (!mounted) return;
    setState(() => _numbers = SosNumbersSync.state.value);
    if (_numbers == SosNumbersState.ok) _loadLocal();
  }

  /// Opening the page retries only after a failed fetch (app start / sign-in
  /// already fetched otherwise) and only when this phone has no copy yet.
  Future<void> _kickNumbers() async {
    if (_numbersKicked || SosNumbersSync.state.value != SosNumbersState.failed) return;
    _numbersKicked = true;
    try {
      if ((await SosNumbersSync.cachedContacts()).isNotEmpty || !mounted) return;
      await SosNumbersSync.sync(context.read<AppState>().api);
    } catch (_) {/* preview without AppState: nothing to fetch */}
  }

  /// "Try again" — sync never throws; the line itself shows the result.
  Future<void> _retryNumbers() => SosNumbersSync.sync(context.read<AppState>().api);

  @override
  void dispose() {
    SosNumbersSync.state.removeListener(_onNumbers);
    super.dispose();
  }

  @override
  void initState() {
    super.initState();
    SosNumbersSync.state.addListener(_onNumbers);
    _readFall();
    if (widget.open == 'fall_detect') {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _openFall();
      });
    }
  }

  Future<void> _readFall() async {
    bool on = false;
    try {
      on = await (widget.fallOn ??
          () async => (await SosTriggerSettings.load()).fallOn)();
    } catch (_) {/* best-effort: the row just says Off */}
    if (mounted) setState(() => _fallOn = on);
  }

  Future<void> _openFall() async {
    await _push(const FallDetectScreen(), 'fall_detect');
    if (mounted) await _readFall();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final lang = AppLocalizations.of(context).localeName.startsWith('bn') ? 'bn' : 'en';
    if (lang != _lang) {
      _lang = lang;
      // Fire and forget: the SOS panel is already on screen.
      _loadLocal();
      _refreshCrisis();
      _kickNumbers(); // sos-numbers
    }
  }

  // ---------------------------------------------------------------- local
  Future<void> _loadLocal() async {
    final cd = int.tryParse(await Settings.getString('safety_sos_cd') ?? '');
    final contacts = <Map<String, dynamic>>[];
    final seen = <String>{};
    void add(Object? name, Object? phone, [Object? relation]) {
      final p = '${phone ?? ''}'.trim();
      if (p.isEmpty || !seen.add(cleanPhone(p).isEmpty ? p : cleanPhone(p))) return;
      contacts.add({'name': '${name ?? ''}', 'phone': p, 'relation': '${relation ?? ''}'});
    }

    // gap-sos (P1): the 2 people chosen in "Get SOS ready" come FIRST in
    // the SMS / call steps (before, this screen ignored them — with no
    // emergency card numbers the offline SMS went to nobody).
    try {
      for (final c in await (widget.smsPeople ?? SosSmsStore.load)()) {
        add(c.name, c.phone);
      }
    } catch (_) {/* best-effort: the card numbers below still count */}

    try {
      final raw = await Settings.getString(EmergencyHubScreen.emergencyCardCacheKey);
      if (raw != null && raw.isNotEmpty) {
        final d = jsonDecode(raw);
        if (d is Map) {
          for (final c in (d['contacts'] as List? ?? const [])) {
            if (c is Map) add(c['name'], c['phone'], c['relation']);
          }
        }
      }
    } catch (_) {/* best-effort: a broken cache never blocks SOS */}
    Map<String, dynamic> fam = const {};
    try {
      fam = await (widget.famCard ?? FamCardStore.load)();
      for (final c in (fam['contacts'] as List? ?? const [])) {
        if (c is Map) add(c['name'], c['phone']);
      }
    } catch (_) {/* best-effort: the card tile just shows its empty line */}
    if (!mounted) return;
    setState(() {
      if (cd != null && cd >= 0) _countdown = cd;
      _contacts = contacts;
      _fam = fam;
    });
  }

  // --------------------------------------------------------------- crisis
  List<Map<String, String>> _parseCrisis(Object? list) {
    final out = <Map<String, String>>[];
    if (list is! List) return out;
    for (final e in list) {
      if (e is! Map) continue;
      final n = '${e['number'] ?? ''}'.trim();
      // Only a real dialable number the SERVER returned (the server sends
      // owner-verified entries only). Nothing is ever invented here.
      if (!_numRx.hasMatch(n)) continue;
      out.add({
        'key': '${e['key'] ?? ''}',
        'number': n,
        'label': '${e['label'] ?? ''}',
      });
    }
    return out;
  }

  Future<void> _refreshCrisis() async {
    final lang = _lang ?? 'en';
    final key = EmergencyHubScreen.crisisCacheKey(lang);
    try {
      final raw = await Settings.getString(key);
      if (raw != null && raw.isNotEmpty) {
        final cached = _parseCrisis(jsonDecode(raw));
        if (mounted && cached.isNotEmpty) {
          setState(() {
            _crisis = cached;
            _crisisLoaded = true;
          });
        }
      }
    } catch (_) {/* best-effort: corrupt cache ignored, the server copy comes next */}
    if (!mounted) return;
    final ApiClient api;
    try {
      api = context.read<AppState>().api;
    } catch (_) {
      setState(() => _crisisLoaded = true); // no app state (preview): 999 alone
      return;
    }
    try {
      final r = await api.getJson('/crisis/helplines');
      final fresh = _parseCrisis(r['helplines']);
      if (fresh.isNotEmpty) {
        await Settings.setString(key, jsonEncode(fresh));
      }
      if (!mounted) return;
      setState(() {
        if (fresh.isNotEmpty) _crisis = fresh;
        _crisisLoaded = true;
      });
    } catch (_) {
      // best-effort: offline keeps the phone copy (or the 999-only fallback)
      if (mounted) setState(() => _crisisLoaded = true);
    }
  }

  // ---------------------------------------------------------------- actions
  Future<void> _dial(String number) async {
    if (widget.dial != null) return widget.dial!(context, number);
    // tel: opens the DIALER with the number filled in — the user presses call.
    await openForUser(context, Uri(scheme: 'tel', path: number), where: 'emergency_hub.dial');
  }

  Future<void> _push(Widget w, String name) => Navigator.of(context)
      .push(MaterialPageRoute(builder: (_) => w, settings: RouteSettings(name: name)));

  Future<void> _addNumbers() async {
    await Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => const EmergencyScreen(startAddContact: true),
        settings: const RouteSettings(name: 'emergency')));
    if (mounted) await _loadLocal();
  }

  Future<void> _fakeCall() async {
    final t = AppLocalizations.of(context);
    final ctrl = TextEditingController(text: t.fakeCallDefaultName);
    final go = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // 200% text / keyboard
        title: Text(t.fakeCallSetup),
        content: TextField(
            controller: ctrl,
            decoration: InputDecoration(labelText: t.fakeCallCaller)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t.cancel)),
          FilledButton(
              key: const ValueKey('emh-fake-go'),
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(t.fakeCallStart)),
        ],
      ),
    );
    // (not disposed here: the dialog's closing animation still reads it)
    final name = ctrl.text.trim();
    if (go == true && mounted) {
      await _push(
          JourneyFakeCallScreen(
              caller: name.isEmpty ? t.fakeCallDefaultName : name, delaySeconds: 15),
          'fake_call');
    }
  }

  // ---------------------------------------------------------------- helpers
  String _digits(String latin) {
    if (_lang != 'bn') return latin;
    final b = StringBuffer();
    for (final ch in latin.runes) {
      b.writeCharCode(ch >= 0x30 && ch <= 0x39 ? 0x09E6 + (ch - 0x30) : ch);
    }
    return b.toString();
  }

  String _famSubtitle(AppLocalizations t) {
    final blood = '${_fam['blood'] ?? ''}'.trim();
    final n = (_fam['contacts'] as List? ?? const [])
        .whereType<Map>()
        .where((c) => '${c['phone'] ?? ''}'.trim().isNotEmpty)
        .length;
    if (blood.isEmpty && n == 0) return t.emhFamCardEmpty;
    return [
      if (blood.isNotEmpty) t.emhFamBlood(blood),
      if (n > 0) t.emhFamNumbers(_digits('$n')),
      t.emhOfflineOk,
    ].join(' · ');
  }

  // ------------------------------------------------------------------- build
  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ff = FeatureFlags.instance;
    final nearbyOn = ff.isOn('nearby');
    // designv2 page rule: nearby help as three one-tap tiles (no
    // explanation lines); the offline note at the bottom covers "no internet".
    final ds = DsTokens.of(context);
    Widget near(String id, IconData icon, String label, String type) => Expanded(
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: Gap.xs),
            child: DsTile(
              key: ValueKey('emh-$id'),
              icon: icon,
              label: label,
              accent: ds.dangerInk,
              onTap: () => _push(NearbyScreen(placeType: type), 'nearby'),
            ),
          ),
        );
    final tiles = <Widget>[
      _HubTile(
        id: 'famcard',
        icon: Icons.badge_rounded,
        title: t.emhFamCard,
        subtitle: _famSubtitle(t),
        onTap: () async {
          await _push(const FamCardScreen(), 'fam_card');
          if (mounted) await _loadLocal(); // show the card's new blood group / numbers
        },
      ),
      // svcclean: the old "Emergency" tile (contacts + emergency card) is a
      // section of this one Emergency screen now.
      _HubTile(
        id: 'contacts',
        icon: Icons.contact_phone_rounded,
        title: t.svcEmContacts,
        subtitle: null,
        onTap: () async {
          await _push(const EmergencyScreen(), 'emergency');
          if (mounted) await _loadLocal();
        },
      ),
      // svcclean: the old "Accident / fall detection" tile, with its state
      if (FallDetectScreen.engineShipped && ff.isOn('fall_detect'))
        _HubTile(
          id: 'fall',
          icon: Icons.monitor_heart_rounded,
          title: t.fallDetectTitle,
          subtitle: _fallOn == true ? t.svcEmFallOn : t.svcEmFallOff,
          onTap: _openFall,
        ),
      if (ff.routeAllowed('blood_panel'))
        _HubTile(
          id: 'blood',
          icon: Icons.bloodtype_rounded,
          title: t.emhBlood,
          subtitle: null,
          onTap: () => ChatNav.push(context, 'blood_panel'),
        ),
      if (ff.routeAllowed('missing_alert'))
        _HubTile(
          id: 'missing',
          icon: Icons.person_search_rounded,
          title: t.emhMissing,
          subtitle: null,
          onTap: () => ChatNav.push(context, 'missing_alert'),
        ),
    ];
    final later = <Widget>[
      if (ff.routeAllowed('lost_stolen'))
        _HubTile(
          id: 'lost',
          icon: Icons.phonelink_lock_rounded,
          title: t.emhLost,
          subtitle: null,
          // svcclean: straight to "act now" inside the one Lost phone tile
          onTap: () => ChatNav.push(context, 'my_lost_phone'),
        ),
      if (ff.isOn('safe_journey'))
        _HubTile(
          id: 'fake',
          icon: Icons.phone_callback_rounded,
          title: t.emhFake,
          subtitle: null,
          onTap: _fakeCall,
        ),
    ];

    return Scaffold(
      appBar: AppBar(title: Text(t.svcEmergency)),
      body: ListView(
        key: const ValueKey('emh-list'),
        padding: withNavBarInset(context, const EdgeInsets.all(Gap.lg)),
        children: [
          // 1. SOS — biggest, first, on the first frame.
          EmergencySosPanel(
            contacts: _contacts,
            countdownSeconds: _countdown,
            onNoContact: _addNumbers,
            sendSos: widget.sendSos,
            locate: widget.locate,
            ladderLoad: widget.ladderLoad,
          ),
          // sos-numbers: no saved numbers on this phone and the server could
          // not be reached — say so; 999 right below always works.
          if (_contacts.isEmpty && _numbers == SosNumbersState.failed) ...[
            const SizedBox(height: Gap.sm),
            Semantics(
              liveRegion: true,
              child: Container(
                key: const ValueKey('sos-numbers-unavailable'),
                padding: const EdgeInsets.all(Gap.md),
                decoration: BoxDecoration(
                    color: ds.dangerBg, borderRadius: BorderRadius.circular(Radii.md)),
                child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Icon(Icons.cloud_off_rounded, color: ds.dangerInk),
                  const SizedBox(width: Gap.sm),
                  Expanded(
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text(t.sosNumbersUnavailable,
                          style: AType.bodyMedium.copyWith(color: ds.dangerInk)),
                      TextButton(
                        key: const ValueKey('sos-numbers-retry'),
                        style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
                        onPressed: _retryNumbers,
                        child: Text(t.sosNumbersRetry),
                      ),
                    ]),
                  ),
                ]),
              ),
            ),
          ],
          const SizedBox(height: Gap.md),
          // 2. 999 — one tap opens the dialer; the user presses call.
          _Call999(
            label: t.emh999Button(_digits('999')),
            sub: t.emh999Sub,
            onTap: () => _dial('999'),
          ),
          if (nearbyOn) ...[
            const SizedBox(height: Gap.md),
            // equal-height tiles (a 2-line label must not make one taller)
            IntrinsicHeight(child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              near('hospital', Icons.local_hospital_rounded, t.emhHospital, 'hospital'),
              near('police', Icons.local_police_rounded, t.emhPolice, 'police'),
              // svcclean: fire station from the same Nearby list
              near('fire', Icons.local_fire_department_rounded, t.svcEmFire, 'fire'),
            ])),
          ],
          const SizedBox(height: Gap.lg),
          Semantics(
            header: true,
            child: Text(t.emhMoreHelp,
                style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700, color: ds.text)),
          ),
          const SizedBox(height: Gap.sm),
          ...tiles,
          // 7. Crisis help — owner-verified numbers only.
          _CrisisCard(
            items: _crisis,
            loaded: _crisisLoaded,
            digits: _digits,
            onCall: _dial,
          ),
          ...later,
          // fcsos: get SOS ready (SMS people, info share, DND, full screen)
          Padding(
            padding: const EdgeInsets.only(top: Gap.md),
            child: SosSetupCard(onSmsChanged: _loadLocal), // gap-sos
          ),
          const SizedBox(height: Gap.md),
          Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Icon(Icons.offline_bolt_rounded, size: 18, color: ds.muted),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: Text(t.emhOfflineNote,
                  key: const ValueKey('emh-offline-note'),
                  style: AType.bodySmall.copyWith(color: ds.muted)),
            ),
          ]),
        ],
      ),
    );
  }
}

/// The 999 row: a full-width button (Brand.dangerFill, white text 5.6:1 in
/// both themes) that only OPENS the dialer.
class _Call999 extends StatelessWidget {
  const _Call999({required this.label, required this.sub, required this.onTap});
  final String label;
  final String sub;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final lite = DsPerf.liteOf(context);
    final ds = DsTokens.of(context);
    // designv2: the 999 button with the danger glow; its explanation line is
    // read by TalkBack (hint), not printed under it (page rule).
    return Semantics(
      hint: sub,
      child: DecoratedBox(
      decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(DsRadius.button),
          boxShadow: lite ? null : ds.dangerGlow),
      child: FilledButton.icon(
        key: const ValueKey('emh-999'),
        style: FilledButton.styleFrom(
          backgroundColor: Brand.dangerFill,
          foregroundColor: Colors.white,
          minimumSize: const Size.fromHeight(56),
          padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.md),
        ),
        onPressed: onTap,
        icon: const Icon(Icons.call_rounded),
        // The style goes on the Text (a ButtonStyle textStyle would drop the
        // theme's font family — the gallery showed tofu boxes).
        label: Text(label,
            textAlign: TextAlign.center,
            style: Theme.of(context)
                .textTheme
                .titleLarge
                ?.copyWith(fontWeight: FontWeight.w800, color: Colors.white)),
      ),
      ),
    );
  }
}

/// One hub entry: icon, title, one-line benefit, whole row tappable (≥ 48 dp).
class _HubTile extends StatelessWidget {
  const _HubTile({
    required this.id,
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });
  final String id;
  final IconData icon;
  final String title;
  final String? subtitle; // only a live state (card filled, fall on/off)
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final ds = DsTokens.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: Gap.sm),
      child: DsCard(
        padding: EdgeInsets.zero,
        child: DsListRow(
          key: ValueKey('emh-$id'),
          // svcclean: red accent — this is the ONE Emergency screen
          leading: DsAvatar(
              color: ds.dangerInk, child: Icon(icon, color: ds.dangerInk, size: 22)),
          title: title,
          subtitle: subtitle,
          trailing: Icon(Icons.chevron_right_rounded, color: ds.muted),
          onTap: onTap,
        ),
      ),
    );
  }
}

/// Crisis help: ONLY what the server returned as owner-verified (cached on
/// the phone per language for offline). Never seen the server yet -> 999
/// alone, labelled from the app's own strings.
class _CrisisCard extends StatelessWidget {
  const _CrisisCard({
    required this.items,
    required this.loaded,
    required this.digits,
    required this.onCall,
  });
  final List<Map<String, String>> items;
  final bool loaded;
  final String Function(String) digits;
  final Future<void> Function(String number) onCall;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final rows = items.isNotEmpty
        ? items
        : [
            {'key': 'emergency', 'number': '999', 'label': t.emhCrisis999Label}
          ];
    final onlyEmergency = rows.every((r) => r['number'] == '999');
    return Padding(
      padding: const EdgeInsets.only(bottom: Gap.sm),
      child: DsCard(
        key: const ValueKey('emh-crisis'),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            CircleAvatar(
              backgroundColor: scheme.secondaryContainer,
              foregroundColor: scheme.onSecondaryContainer,
              child: const Icon(Icons.support_agent_rounded),
            ),
            const SizedBox(width: Gap.md),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(t.emhCrisis, style: const TextStyle(fontWeight: FontWeight.w700)),
                Text(t.emhCrisisSub,
                    style: AType.bodySmall.copyWith(color: scheme.onSurfaceVariant)),
              ]),
            ),
          ]),
          const SizedBox(height: Gap.sm),
          for (final r in rows)
            Padding(
              padding: const EdgeInsets.only(top: Gap.xs),
              child: Row(children: [
                Expanded(child: Text(r['label']!.isEmpty ? r['number']! : r['label']!)),
                const SizedBox(width: Gap.sm),
                FilledButton.tonalIcon(
                  key: ValueKey('emh-crisis-${r['number']}'),
                  style: FilledButton.styleFrom(minimumSize: const Size(48, 48)),
                  onPressed: () => onCall(r['number']!),
                  icon: const Icon(Icons.call_rounded, size: 18),
                  label: Text(digits(r['number']!),
                      semanticsLabel: t.crisisCallNumber(digits(r['number']!))),
                ),
              ]),
            ),
          if (loaded && onlyEmergency) ...[
            const SizedBox(height: Gap.sm),
            Text(t.emhCrisisOnly999,
                key: const ValueKey('emh-crisis-only999'),
                style: AType.bodySmall.copyWith(color: scheme.onSurfaceVariant)),
          ],
        ]),
      ),
    );
  }
}
