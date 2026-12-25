import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:geolocator/geolocator.dart';
import '../state.dart';
import '../theme.dart';
import '../ds/ds.dart';
import '../widgets/skeleton.dart' show SkeletonList;
import '../l10n/app_localizations.dart';
import '../widgets/life_eid_card.dart';
import '../widgets/ramadan_countdown.dart';
import '../widgets/ramadan_calendar.dart';
import '../widgets/ramadan_zakat.dart';
import '../widgets/ramadan_fasting_tracker.dart';
import '../widgets/ramadan_salami_tracker.dart';
import '../widgets/ramadan_duas.dart';
import '../widgets/ramadan_alarms.dart'; // f6
import '../widgets/permission_reason.dart';
import '../widgets/local_digits.dart'; // lifebar
import '../widgets/app_sheet.dart' show withNavBarInset; // lifebar
import '../widgets/ramadan_district.dart'; // p3faith
import '../widgets/ramadan_daily_tracker.dart'; // p3faith
import '../feature_flags.dart'; // p3faith
import 'money_tax_screen.dart'; // p3faith: zakat link
import 'quran_screen.dart'; // p3faith

/// Ramadan mode (module-5 "Life"). Benchmarked vs a SAFE subset of Muslim Pro.
///
///   - Sehri (suhoor) & Iftar times computed FROM LOCATION by the backend
///     using a standard astronomical calc (NOAA solar position; Karachi 18/18
///     angle set by default). The UI notes local committee times may differ.
///   - Sehri wake-alarm + iftar heads-up offsets (the native alarm is a
///     platform hook; wake-for-sehri IVR CALL is key-gated and shown as such).
///   - Zakat -> reuses Finance zakat (single source of truth).
///   - Eid greeting + salami card DRAFTS (editable, never auto-sent).
///
/// Mirrors core.logic.ramadan.
class RamadanScreen extends StatefulWidget {
  const RamadanScreen({super.key});
  @override
  State<RamadanScreen> createState() => _RamadanScreenState();
}

class _RamadanScreenState extends State<RamadanScreen> {
  bool _loading = false;
  Map<String, dynamic>? _times;
  String? _error;
  // p3faith: district mode (no GPS), offline cache, month table.
  Map<String, dynamic>? _month;
  DateTime? _offlineSince; // set when showing saved times (no internet)
  List<RamadanDistrict> _districts = const [];

  int _sehriPrewake = 60;
  int _iftarPrealert = 10;
  // f6: the alarms are REAL now (saved + scheduled local notifications).
  bool _sehriOn = false;
  bool _iftarOn = false;

  // Wake-for-sehri IVR is key-gated (telephony/partner).
  static const bool _wakeIvrAvailable = false;

  @override
  void initState() {
    super.initState();
    _loadAlarmPrefs();
    _loadTimes();
  }

  Future<void> _loadAlarmPrefs() async {
    final p = await RamadanAlarms.load();
    if (!mounted) return;
    setState(() {
      _sehriOn = p.sehriOn;
      _sehriPrewake = p.sehriMin;
      _iftarOn = p.iftarOn;
      _iftarPrealert = p.iftarMin;
    });
    _syncAlarms(save: false);
  }

  RamadanAlarmPrefs get _alarmPrefs => RamadanAlarmPrefs(
      sehriOn: _sehriOn,
      sehriMin: _sehriPrewake,
      iftarOn: _iftarOn,
      iftarMin: _iftarPrealert);

  /// Save the choice and (re)schedule today's + tomorrow's alarms.
  Future<void> _syncAlarms({bool save = true}) async {
    final prefs = _alarmPrefs;
    if (save) await RamadanAlarms.save(prefs);
    final tm = _times;
    if (tm == null || !mounted) return;
    final t = AppLocalizations.of(context);
    await RamadanAlarms.sync(
      sehriEnd: '${tm['sehri_end'] ?? ''}',
      iftar: '${tm['iftar'] ?? ''}',
      // new-5: the saved month table gives each coming day its own time, so
      // the alarms keep ringing for a week even if the app is not opened
      days: (_month?['days'] as List?)?.whereType<Map>().toList(),
      prefs: prefs,
      sehriTitle: t.ramadanSehriWake,
      iftarTitle: t.ramadanIftarAlert,
    );
  }

  Future<Position?> _position() async {
    try {
      if (!await Geolocator.isLocationServiceEnabled()) return null;
      final perm = await askLocationWithReason(context);
      if (perm == LocationPermission.denied ||
          perm == LocationPermission.deniedForever) {
        return null;
      }
      return await Geolocator.getCurrentPosition();
    } catch (_) {
      return null;
    }
  }

  /// p3faith: a saved district wins (no GPS prompt); otherwise GPS once, and
  /// the nearest district it resolves to is remembered. No location and no
  /// district -> the district chooser (never a dead end). No internet -> the
  /// saved month table / last answer, labelled with its date.
  Future<void> _loadTimes({bool gps = false}) async {
    setState(() {
      _loading = true;
      _error = null;
    });
    final api = context.read<AppState>().api;
    if (gps) await RamadanCache.setDistrict(null);
    final district = await RamadanCache.district();
    String path;
    if (district != null) {
      path = '/ramadan/times?district=$district';
    } else {
      if (!mounted) return;
      final pos = await _position();
      if (pos == null) {
        if (mounted) {
          setState(() {
            _loading = false;
            _error = 'location';
          });
        }
        return;
      }
      path = '/ramadan/times?lat=${pos.latitude}&lon=${pos.longitude}';
    }
    try {
      final r = await api.getJson(path);
      final code = '${r['district'] ?? ''}';
      if (code.isNotEmpty) await RamadanCache.setDistrict(code);
      await RamadanCache.saveTimes(r);
      if (mounted) {
        setState(() {
          _times = r;
          _offlineSince = null;
        });
      }
      _syncAlarms(save: false); // f6: follow the day's new times
      if (code.isNotEmpty) _loadMonth(code);
    } catch (_) {
      // h1-nightly: the server dates rows by the Dhaka day, not the phone's zone
      final cached = await RamadanCache.offlineTimes(ramadanDhakaToday());
      final at = await RamadanCache.savedAt();
      final month = await RamadanCache.month();
      if (mounted) {
        setState(() {
          if (cached != null) {
            _times = cached;
            _offlineSince = at ?? DateTime.now();
            _month = month;
          } else {
            _error = 'fetch';
          }
        });
      }
      if (cached != null) _syncAlarms(save: false);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _loadMonth(String code) async {
    final saved = await RamadanCache.month();
    if (!mounted) return;
    if (saved != null && saved['district'] == code) {
      setState(() => _month = saved);
    }
    try {
      final m = await context
          .read<AppState>()
          .api
          .getJson('/ramadan/month?district=$code');
      await RamadanCache.saveMonth(m);
      if (mounted) setState(() => _month = m);
      _syncAlarms(save: false); // new-5: a week of per-day alarm times
    } catch (_) {/* keep the saved table */}
  }

  Future<List<RamadanDistrict>> _districtList() async {
    if (_districts.isNotEmpty) return _districts;
    var list = await RamadanCache.districts();
    if (list.isEmpty && mounted) {
      try {
        final r =
            await context.read<AppState>().api.getJson('/ramadan/districts');
        list = parseDistricts((r['districts'] as List?) ?? const []);
        if (list.isNotEmpty) await RamadanCache.saveDistricts(list);
      } catch (_) {}
    }
    if (mounted) setState(() => _districts = list);
    return list;
  }

  Future<void> _chooseDistrict() async {
    final list = await _districtList();
    if (!mounted) return;
    if (list.isEmpty) {
      setState(() => _error = 'fetch');
      return;
    }
    final code = await pickRamadanDistrict(context, list);
    if (code == null || !mounted) return;
    await RamadanCache.setDistrict(code);
    _loadTimes();
  }

  // Mirror ramadan._shift_hhmm for the offset previews.
  String _shift(String hhmm, int deltaMin) => ramadanShiftHhmm(hhmm, deltaMin);

  /// vision-5: the official 1 Ramadan (owner-set, moon-sighting committee)
  /// from /ramadan/times — null while only the estimate exists.
  DateTime? _officialStart() {
    final a = _times?['approx_ramadan'];
    if (a is! Map || a['official'] != true || a['approximate'] != false) return null;
    return DateTime.tryParse('${a['start'] ?? ''}');
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Scaffold(
      // banners-everywhere (owner 26 Oct): one bottom banner, Free only
      appBar: AppBar(title: Text(t.ramadanTitle), actions: [
        IconButton(
          key: const Key('ramadan-change-district'),
          tooltip: t.rmd2ChooseDistrict,
          icon: const Icon(Icons.place_rounded),
          onPressed: _chooseDistrict,
        ),
        IconButton(
          tooltip: t.ramadanRefresh,
          icon: const Icon(Icons.my_location_rounded),
          onPressed: () => _loadTimes(gps: true),
        ),
      ]),
      body: _loading
          ? const SkeletonList(count: 5)
          : ListView(
              padding: withNavBarInset(context, const EdgeInsets.all(Gap.md)),
              children: [
                if (_error == 'location')
                  RamadanDistrictPrompt(
                      onPick: _chooseDistrict,
                      onGps: () => _loadTimes(gps: true)),
                if (_error == 'fetch') _errorBox(t.ramadanFetchFailed),
                if (_offlineSince != null)
                  _errorBox(t.rmd2Offline(ld(context,
                      MaterialLocalizations.of(context)
                          .formatShortDate(_offlineSince!)))),
                if (_times != null) ...[
                  RamadanCountdown(
                    sehriEnd: '${_times!['sehri_end'] ?? '--:--'}',
                    iftar: '${_times!['iftar'] ?? '--:--'}',
                  ),
                  const SizedBox(height: Gap.md),
                  ..._timesSection(t),
                ],
                if (_times?['approx_ramadan'] is Map) ...[
                  const SizedBox(height: Gap.md),
                  RamadanApproxCard(
                      approx: Map<String, dynamic>.from(
                          _times!['approx_ramadan'] as Map)),
                ],
                const SizedBox(height: Gap.lg),

                // p3faith: today's prayers + Quran pages (local).
                RamadanDailyTracker(
                  onOpenQuran: FeatureFlags.instance.isOn('quran')
                      ? () => Navigator.of(context).push(MaterialPageRoute(
                          builder: (_) => const QuranScreen()))
                      : null,
                ),
                const SizedBox(height: Gap.md),

                // Ramadan calendar — day N of 30 (user-supplied start;
                // vision-5: else the owner's OFFICIAL start).
                RamadanCalendar(officialStart: _officialStart()),
                const SizedBox(height: Gap.md),

                // Fasting tracker (user-marked, local).
                const RamadanFastingTracker(),
                const SizedBox(height: Gap.md),

                // Zakat calculator — inline, 2.5% + nisab, user-entered amounts.
                const RamadanZakat(),
                // p3faith: the full Tax & Zakat calculator (gold/silver
                // nisab, assets, debts) — one tap, opens on the Zakat tab.
                Align(
                  alignment: AlignmentDirectional.centerStart,
                  child: TextButton.icon(
                    key: const Key('ramadan-zakat-full'),
                    icon: const Icon(Icons.calculate_rounded),
                    label: Text(t.rmd2ZakatFull),
                    onPressed: () => Navigator.of(context).push(
                        MaterialPageRoute(
                            builder: (_) =>
                                const MoneyTaxScreen(initialTab: 1))),
                  ),
                ),
                const SizedBox(height: Gap.md),

                // Source-noted authentic duas.
                const RamadanDuas(),
                const Divider(height: Gap.xl),

                // Eid: salami tracker + greeting / salami card drafts.
                _sectionTitle(t.ramadanEidSection),
                const SizedBox(height: Gap.sm),
                const RamadanSalamiTracker(),
                const SizedBox(height: Gap.md),
                const LifeEidCard(),
              ],
            ),
    );
  }

  List<Widget> _timesSection(AppLocalizations t) {
    final tm = _times!;
    final sehri = '${tm['sehri_end'] ?? '--:--'}';
    final iftar = '${tm['iftar'] ?? '--:--'}';
    return [
      Row(children: [
        Expanded(
          child: _timeCard(
            icon: Icons.nightlight_round_rounded,
            label: t.ramadanSehri,
            time: sehri,
            color: Brand.purple,
          ),
        ),
        const SizedBox(width: Gap.md),
        Expanded(
          child: _timeCard(
            icon: Icons.wb_twilight_rounded,
            label: t.ramadanIftar,
            time: iftar,
            color: Brand.warning,
          ),
        ),
      ]),
      const SizedBox(height: Gap.sm),
      // new-5: official IFB table (source + date) or "calculated" (method)
      if ('${tm['method']}' == 'ifb')
        Text(ramadanSourceLine(context, tm),
            key: Key(ramadanTableOfficial(tm)
                ? 'ramadan-official-note'
                : 'ramadan-ifb-note'),
            style: AType.labelSmall.copyWith(color: Theme.of(context).colorScheme.ds.muted))
      else
        Text(t.ramadanMethodNote(_methodName(t, '${tm['method'] ?? 'karachi'}')),
            style: AType.labelSmall.copyWith(color: Theme.of(context).colorScheme.ds.muted)),
      const SizedBox(height: Gap.sm),
      Wrap(
        spacing: Gap.sm,
        runSpacing: Gap.xs,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          if ('${tm['name_bn'] ?? ''}'.isNotEmpty)
            ActionChip(
              key: const Key('ramadan-district-chip'),
              avatar: const Icon(Icons.place_rounded, size: 18),
              label: Text(t.rmd2District(
                  _isBn ? '${tm['name_bn']}' : '${tm['name_en']}')),
              onPressed: _chooseDistrict,
            ),
          if (_month != null)
            ActionChip(
              key: const Key('ramadan-month-open'),
              avatar: const Icon(Icons.calendar_month_rounded, size: 18),
              label: Text(t.rmd2MonthTable),
              onPressed: () => showRamadanMonth(context, _month!),
            ),
        ],
      ),
      const SizedBox(height: Gap.md),

      // other prayer times — one calm DS card (no glow)
      if (tm['fajr'] != null || tm['isha'] != null)
        DsCard(
          padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.sm),
          child: Column(children: [
            if (tm['fajr'] != null) _prayerRow(t.ramadanFajr, '${tm['fajr']}'),
            if (tm['dhuhr'] != null) _prayerRow(t.ramadanDhuhr, '${tm['dhuhr']}'),
            if (tm['asr'] != null) _prayerRow(t.ramadanAsr, '${tm['asr']}'),
            if (tm['maghrib'] != null) _prayerRow(t.ramadanMaghrib, '${tm['maghrib']}'),
            if (tm['isha'] != null) _prayerRow(t.ramadanIsha, '${tm['isha']}'),
          ]),
        ),
      const SizedBox(height: Gap.lg),

      // alarms
      _sectionTitle(t.ramadanAlarmsSection),
      SwitchListTile(
        key: const Key('ramadan-sehri-switch'),
        contentPadding: EdgeInsets.zero,
        secondary: const Icon(Icons.alarm_rounded),
        title: Text(t.ramadanSehriWake),
        subtitle: Text(t.ramadanSehriWakeValue(ld(context, _sehriPrewake), ld(context, _shift(sehri, -_sehriPrewake)))),
        value: _sehriOn,
        onChanged: (v) {
          setState(() => _sehriOn = v);
          _syncAlarms();
        },
      ),
      Slider(
        value: _sehriPrewake.toDouble(),
        min: 10,
        max: 120,
        divisions: 11,
        label: ld(context, _sehriPrewake),
        onChanged: (v) => setState(() => _sehriPrewake = v.round()),
        onChangeEnd: (_) => _syncAlarms(),
      ),
      SwitchListTile(
        key: const Key('ramadan-iftar-switch'),
        contentPadding: EdgeInsets.zero,
        secondary: const Icon(Icons.notifications_active_rounded),
        title: Text(t.ramadanIftarAlert),
        subtitle: Text(t.ramadanIftarAlertValue(ld(context, _iftarPrealert), ld(context, _shift(iftar, -_iftarPrealert)))),
        value: _iftarOn,
        onChanged: (v) {
          setState(() => _iftarOn = v);
          _syncAlarms();
        },
      ),
      Slider(
        value: _iftarPrealert.toDouble(),
        min: 0,
        max: 30,
        divisions: 6,
        label: ld(context, _iftarPrealert),
        onChanged: (v) => setState(() => _iftarPrealert = v.round()),
        onChangeEnd: (_) => _syncAlarms(),
      ),
      const SizedBox(height: Gap.sm),
      // wake-for-sehri IVR (key-gated). f6: its "available when a partner
      // is connected" note is hidden (no coming-soon lines).
      if (_wakeIvrAvailable)
        Container(
          padding: const EdgeInsets.all(Gap.sm),
          decoration: BoxDecoration(
            color: DsTokens.of(context).cardAlt,
            borderRadius: BorderRadius.circular(DsRadius.small),
          ),
          child: Row(children: [
            Icon(Icons.phone_in_talk_rounded, size: 16, color: DsTokens.of(context).muted),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: Text(t.ramadanWakeCallComing,
                  style: AType.bodySmall.copyWith(color: Theme.of(context).colorScheme.ds.muted)),
            ),
          ]),
        ),
    ];
  }

  Widget _timeCard({
    required IconData icon,
    required String label,
    required String time,
    required Color color,
  }) {
    return Container(
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(
        color: color.withOpacity(0.10),
        borderRadius: BorderRadius.circular(DsRadius.card),
        border: Border.all(color: color.withOpacity(0.25)),
      ),
      child: Column(children: [
        Icon(icon, color: color, size: 28),
        const SizedBox(height: Gap.xs),
        Text(label, style: AType.titleSmall.copyWith(color: color, fontWeight: FontWeight.w600)),
        const SizedBox(height: Gap.xxs),
        FittedBox(
          fit: BoxFit.scaleDown,
          child: Text(ld(context, time),
              style: AType.headlineMedium.copyWith(color: color, fontWeight: FontWeight.bold)),
        ),
      ]),
    );
  }

  Widget _prayerRow(String label, String time) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: Gap.xs),
      child: Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
        Flexible(child: Text(label)),
        Text(ld(context, time), style: AType.bodyLarge.copyWith(fontWeight: FontWeight.w600)),
      ]),
    );
  }

  bool get _isBn => Localizations.localeOf(context).languageCode == 'bn';

  /// lifebar: the server's method id ('karachi') named in the app language.
  String _methodName(AppLocalizations t, String id) =>
      id == 'karachi' ? t.lbDRamadanMethodKarachi : id;

  Widget _sectionTitle(String s) =>
      Text(s, style: AType.titleMedium.copyWith(fontWeight: FontWeight.bold));

  Widget _errorBox(String msg) {
    return Container(
      margin: const EdgeInsets.only(bottom: Gap.md),
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(
        color: Brand.warning.withOpacity(0.12),
        borderRadius: BorderRadius.circular(DsRadius.card),
      ),
      child: Row(children: [
        // theme-aware: the fixed dark-amber text was unreadable in dark mode
        Icon(Icons.info_outline_rounded, size: 18, color: Brand.warnInk(context)),
        const SizedBox(width: Gap.sm),
        Expanded(
            child: Text(msg,
                style: AType.bodyMedium.copyWith(
                    color: Theme.of(context).colorScheme.ds.text))),

      ]),
    );
  }
}


/// lifebar: HH:MM shifted by [deltaMin] (wraps midnight). A missing or
/// malformed time ('--:--' when the server left one out) is returned
/// unchanged instead of crashing the screen (was int.parse -> red screen).
String ramadanShiftHhmm(String hhmm, int deltaMin) {
  final parts = hhmm.split(':');
  if (parts.length != 2) return hhmm;
  final h = int.tryParse(parts[0].trim());
  final m = int.tryParse(parts[1].trim());
  if (h == null || m == null) return hhmm;
  final total = (h * 60 + m + deltaMin) % (24 * 60);
  final norm = (total + 24 * 60) % (24 * 60);
  return '${(norm ~/ 60).toString().padLeft(2, '0')}:'
      '${(norm % 60).toString().padLeft(2, '0')}';
}
