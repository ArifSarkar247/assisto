import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../api.dart';
import 'train_api.dart';
import 'train_share_service.dart' show trainDistM;
import 'train_sms_parse.dart' show trainAsciiDigits; // train-real
import 'train_v2_native.dart';

/// train-app (Train Tracker V2, D): OFFLINE like the best offline train apps.
///
///  * [TrainOfflineStore]: every timetable + the learned tower-to-track map
///    on the phone (one small file, the size is shown before download; the
///    app offers a refresh when it is older than 7 days).
///  * [trainOfflineLine]: with no internet AND no GPS, where the train is —
///    from the phone's serving cell tower (when the map knows it) else from
///    the timetable — in the SAME "line" shape the server sends, always
///    labelled (tower / timetable estimate), never "100 % accurate".
///  * [TrainOutbox]: check-ins and 16318 reports made offline wait on the
///    phone and are sent when the internet returns (the GPS points of a
///    running share wait in TrainShareController's own saved queue).

/// One stop of a timetable in the offline pack.
class OffStop {
  final String id, bn, en;
  final double km;
  final double? lat, lng;

  /// minutes after the origin's departure (arrival / departure here)
  final int arrMin, depMin;
  final bool stop;

  /// train-real: other names people type for this station (the pack's
  /// "al": Bogra, Chittagong, Kamalapur in Bangla ...), for the offline search
  final List<String> aliases;

  /// train-real: the official times here are arrival-only (the last stop)
  /// or departure-only (the first stop) — the search row shows the right one
  final bool hasArr, hasDep;
  const OffStop(this.id, this.bn, this.en, this.km,
      {this.lat,
      this.lng,
      required this.arrMin,
      required this.depMin,
      this.stop = true,
      this.aliases = const [],
      this.hasArr = true,
      this.hasDep = true});
}

class OffTrain {
  final String no, nameBn, nameEn;

  /// origin departure, minutes after midnight (Dhaka time)
  final int depMin;

  /// weekdays it does NOT run (DateTime.weekday: 1 = Monday .. 7 = Sunday)
  final Set<int> offDays;
  final List<OffStop> stops;

  /// suspended / not running now (e.g. the cross-border trains) — shown
  /// with a clear label, never placed on the line
  final bool suspended;
  const OffTrain(this.no, this.nameBn, this.nameEn, this.depMin, this.offDays, this.stops,
      {this.suspended = false});

  double get km => stops.isEmpty ? 0 : stops.last.km;
}

/// "HH:MM", or minutes after midnight (the compact bundle; -1 = none).
int? _hm(Object? v) {
  if (v is num) return v < 0 ? null : v.toInt();
  final m = RegExp(r'^(\d{1,2}):(\d{2})').firstMatch('${v ?? ''}');
  if (m == null) return null;
  return int.parse(m.group(1)!) * 60 + int.parse(m.group(2)!);
}

/// The server's off-day numbers are Python's (0 = Monday .. 6 = Sunday)
/// unless the pack says `off_day_base: 1` (1 = Monday .. 7 = Sunday).
Set<int> _offDays(Object? raw, int base) => {
      for (final d in (raw is List ? raw : const []))
        if (d is num) base == 0 ? d.toInt() + 1 : d.toInt()
    };

OffTrain? parseOffTrain(Map raw, {int offDayBase = 0}) {
  final stopsRaw = raw['stops'];
  if (stopsRaw is! List || stopsRaw.length < 2) return null;
  int? first;
  var dayAdd = 0;
  int? prev;
  final stops = <OffStop>[];
  for (final s in stopsRaw) {
    if (s is! Map) continue;
    final a = _hm(s['arr']) ?? _hm(s['dep']);
    final d = _hm(s['dep']) ?? _hm(s['arr']);
    if (a == null || d == null) continue;
    first ??= d;
    // past midnight: times go "down" — add a day
    var aa = a + dayAdd;
    if (prev != null && aa < prev) {
      dayAdd += 1440;
      aa += 1440;
    }
    var dd = d + dayAdd;
    if (dd < aa) {
      dayAdd += 1440;
      dd += 1440;
    }
    prev = dd;
    final lat = (s['lat'] as num?)?.toDouble(), lng = (s['lng'] as num?)?.toDouble();
    var km = (s['km'] as num?)?.toDouble();
    if (km == null || km < 0) {
      // no official km: the straight-line distance from the stop before
      final b = stops.isEmpty ? null : stops.last;
      km = b == null
          ? 0
          : b.km + (b.lat != null && lat != null ? trainDistM(b.lat!, b.lng!, lat, lng!) / 1000 : 0);
    }
    stops.add(OffStop('${s['id']}', '${s['bn'] ?? ''}', '${s['en'] ?? ''}',
        km,
        lat: lat,
        lng: lng,
        arrMin: aa - first,
        depMin: dd - first,
        stop: s['stop'] != false,
        aliases: [for (final a in (s['al'] is List ? s['al'] as List : const [])) '$a'],
        hasArr: _hm(s['arr']) != null,
        hasDep: _hm(s['dep']) != null));
  }
  if (first == null || stops.length < 2) return null;
  return OffTrain('${raw['no']}', '${raw['name_bn'] ?? ''}', '${raw['name_en'] ?? ''}', first,
      _offDays(raw['off_days'], offDayBase), stops,
      suspended: raw['suspended'] == true);
}

/// The learned tower -> track map entry: where on the line this tower was
/// seen by riders (km from the train's origin, for that train), or the
/// station it covers.
class OffTower {
  final String? stationId, trainNo;
  final double? km;

  /// compact bundle: where on the rail the tower was learned
  final double? lat, lng;
  final int samples;
  const OffTower({this.stationId, this.trainNo, this.km, this.lat, this.lng, this.samples = 0});
}

/// The data lane's compact bundle (train_data.offline_bundle(), plan doc
/// offline-bundle section): `st` = [code, bn, en, lat*1e5, lng*1e5]; `tr` = [no,
/// bn, en, kind, status (2 = suspended), off-day bitmask (bit0 = Monday),
/// [[station index, arr min or -1, dep min or -1, km*10 or -1], ...]];
/// `tw` = [mcc, mnc, tac, cid, segment, metres, samples, lat*1e5?, lng*1e5?].
Map<String, dynamic> _fromCompact(Map<String, dynamic> j) {
  final st = [for (final r in (j['st'] as List? ?? const [])) r is List ? r : const []];
  // train-real: `al` = [[station index, [other names]], ...] (optional)
  final al = <int, List>{
    for (final a in (j['al'] as List? ?? const []))
      if (a is List && a.length >= 2 && a[0] is num && a[1] is List) (a[0] as num).toInt(): a[1] as List
  };
  double? e5(Object? v) => v is num ? v / 1e5 : null;
  Map<String, dynamic> station(int i) {
    final r = i >= 0 && i < st.length ? st[i] : const [];
    return {
      'id': r.isNotEmpty ? '${r[0]}' : '$i',
      'bn': r.length > 1 ? '${r[1] ?? ''}' : '',
      'en': r.length > 2 ? '${r[2] ?? ''}' : '',
      'lat': r.length > 3 ? e5(r[3]) : null,
      'lng': r.length > 4 ? e5(r[4]) : null,
      if (al[i] != null) 'al': al[i],
    };
  }

  final trains = <Map<String, dynamic>>[];
  for (final r in (j['tr'] as List? ?? const [])) {
    if (r is! List || r.length < 7) continue;
    final mask = (r[5] as num?)?.toInt() ?? 0;
    trains.add({
      'no': '${r[0]}',
      'name_bn': '${r[1] ?? ''}',
      'name_en': '${r[2] ?? ''}',
      'suspended': (r[4] as num?)?.toInt() != 1,
      'off_days': [for (var d = 0; d < 7; d++) if (mask & (1 << d) != 0) d],
      'stops': [
        for (final s in (r[6] as List? ?? const []))
          if (s is List && s.length >= 4)
            {
              ...station((s[0] as num).toInt()),
              'arr': s[1],
              'dep': s[2],
              'km': (s[3] as num) < 0 ? null : (s[3] as num) / 10,
            }
      ],
    });
  }
  final towers = <Map<String, dynamic>>[
    for (final w in (j['tw'] as List? ?? const []))
      if (w is List && w.length >= 9)
        {'k': trainTowerKey(w[0], w[1], w[2], w[3]), 'lat': e5(w[7]), 'lng': e5(w[8]), 'n': w[6]}
  ];
  return {'version': j['ver'] ?? j['version'] ?? '', 'off_day_base': 0, 'trains': trains, 'towers': towers};
}

class TrainOfflinePack {
  final String version;
  final DateTime? savedAt;
  final int sizeBytes;
  final Map<String, OffTrain> trains;
  final Map<String, List<OffTower>> towers;
  const TrainOfflinePack(
      {required this.version,
      this.savedAt,
      this.sizeBytes = 0,
      this.trains = const {},
      this.towers = const {}});

  bool get stale => savedAt == null || DateTime.now().difference(savedAt!).inDays >= 7;

  static TrainOfflinePack fromJson(Map<String, dynamic> raw, {DateTime? savedAt, int sizeBytes = 0}) {
    final j = raw.containsKey('tr') ? _fromCompact(raw) : raw;
    final base = (j['off_day_base'] as num?)?.toInt() ?? 0;
    final trains = <String, OffTrain>{};
    for (final t in (j['trains'] as List? ?? const [])) {
      if (t is! Map) continue;
      final o = parseOffTrain(t, offDayBase: base);
      if (o != null) trains[o.no] = o;
    }
    final towers = <String, List<OffTower>>{};
    for (final w in (j['towers'] as List? ?? const [])) {
      if (w is! Map || w['k'] == null) continue;
      (towers['${w['k']}'] ??= []).add(OffTower(
          stationId: w['s'] == null ? null : '${w['s']}',
          trainNo: w['no'] == null ? null : '${w['no']}',
          km: (w['km'] as num?)?.toDouble(),
          lat: (w['lat'] as num?)?.toDouble(),
          lng: (w['lng'] as num?)?.toDouble(),
          samples: (w['n'] as num?)?.toInt() ?? 0));
    }
    return TrainOfflinePack(
        version: '${j['version'] ?? ''}',
        savedAt: savedAt,
        sizeBytes: sizeBytes,
        trains: trains,
        towers: towers);
  }
}

/// Where the train is, worked out on the phone.
class OffPosition {
  /// tower | timetable
  final String source;

  /// not_started | running | arrived | off_day
  final String state;
  final double km;
  final DateTime at;
  const OffPosition(this.source, this.state, this.km, this.at);
}

/// train-real: Bangladesh trains run on Dhaka time (UTC+6, no DST). The
/// Dhaka wall clock of the instant [at], as a UTC DateTime whose fields are
/// Dhaka's (so .year/.day/.weekday/.hour are Dhaka's on any phone zone).
DateTime trainDhakaWall(DateTime at) => at.toUtc().add(const Duration(hours: 6));

/// The instant of a Dhaka wall-clock time made by [trainDhakaWall].
DateTime _wallToInstant(DateTime wall) =>
    DateTime.utc(wall.year, wall.month, wall.day, wall.hour, wall.minute, wall.second)
        .subtract(const Duration(hours: 6));

/// train-real: "today" (+ [addDays]) as Dhaka's date "YYYY-MM-DD" — a phone
/// abroad (or set to UTC) asked for the wrong day's trains after midnight.
String trainDhakaToday({DateTime? now, int addDays = 0}) {
  final w = trainDhakaWall(now ?? DateTime.now());
  final d = DateTime.utc(w.year, w.month, w.day).add(Duration(days: addDays));
  return '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
}

/// train-real: true when the train [tr] (a list row: server off_days,
/// 0 = Monday) has its weekly off day on [isoDate] (its departure date).
bool trainOffOn(Map tr, String isoDate) {
  final d = DateTime.tryParse(isoDate);
  final off = tr['off_days'];
  if (d == null || off is! List) return false;
  return off.any((x) => x is num && x.toInt() + 1 == d.weekday);
}

/// The run of [t] that matters at [now]: the one running now, else today's.
/// Dhaka wall clock in, Dhaka wall clock out (see [trainDhakaWall]).
DateTime? _runStart(OffTrain t, DateTime now) {
  final w = trainDhakaWall(now);
  final today = DateTime.utc(w.year, w.month, w.day);
  for (final back in [1, 0]) {
    final day = today.subtract(Duration(days: back));
    if (t.offDays.contains(day.weekday)) continue;
    final start = day.add(Duration(minutes: t.depMin));
    final end = start.add(Duration(minutes: t.stops.last.arrMin));
    if (!w.isBefore(start) && !w.isAfter(end)) return start;
  }
  if (t.offDays.contains(today.weekday)) return null;
  return today.add(Duration(minutes: t.depMin));
}

/// Timetable estimate: linear between the stops' times, standing still
/// while the timetable says it stands at a station.
OffPosition timetablePosition(OffTrain t, DateTime now) {
  if (t.suspended) return OffPosition('timetable', 'suspended', 0, now);
  final start = _runStart(t, now);
  if (start == null) return OffPosition('timetable', 'off_day', 0, now);
  final m = trainDhakaWall(now).difference(start).inSeconds / 60.0;
  if (m < 0) return OffPosition('timetable', 'not_started', 0, now);
  if (m >= t.stops.last.arrMin) return OffPosition('timetable', 'arrived', t.km, now);
  for (var i = 0; i < t.stops.length; i++) {
    final s = t.stops[i];
    if (m >= s.arrMin && m <= s.depMin) return OffPosition('timetable', 'running', s.km, now);
    if (i + 1 < t.stops.length) {
      final n = t.stops[i + 1];
      if (m > s.depMin && m < n.arrMin) {
        final f = (m - s.depMin) / (n.arrMin - s.depMin);
        return OffPosition('timetable', 'running', s.km + (n.km - s.km) * f, now);
      }
    }
  }
  return OffPosition('timetable', 'running', 0, now);
}

/// Tower position: the phone's serving cell in the learned map, for THIS
/// train (its own km first, else a station of its route).
OffPosition? towerPosition(TrainOfflinePack p, OffTrain t, TrainCell? cell, DateTime now) {
  if (cell == null) return null;
  final hits = p.towers[cell.key];
  if (hits == null || hits.isEmpty) return null;
  OffTower? best;
  for (final h in hits) {
    if (h.trainNo == t.no && h.km != null && (best == null || h.samples > best.samples)) best = h;
  }
  if (best != null) return OffPosition('tower', 'running', best.km!.clamp(0, t.km).toDouble(), now);
  // compact map: the tower's learned point, projected on this train's route
  for (final h in hits) {
    if (h.lat == null || h.lng == null) continue;
    final km = trainKmAlong(t, h.lat!, h.lng!);
    if (km != null) return OffPosition('tower', 'running', km, now);
  }
  for (final h in hits) {
    final st = t.stops.where((s) => s.id == h.stationId);
    if (st.isNotEmpty) return OffPosition('tower', 'running', st.first.km, now);
  }
  return null;
}

/// km along [t]'s route of the point (lat, lng): projected on the straight
/// lines between its STOPS; null when farther than 8 km from all. The
/// engine snaps each learned tower to the real (curved) rail line, and an
/// intercity's stops can be 50+ km apart, so the real line may bow a few km
/// away from the straight stop-to-stop chord — 8 km keeps those towers.
double? trainKmAlong(OffTrain t, double lat, double lng) {
  final kx = 111320.0 * math.cos(lat * math.pi / 180), ky = 110540.0;
  double? best, bestD;
  for (var i = 0; i + 1 < t.stops.length; i++) {
    final a = t.stops[i], b = t.stops[i + 1];
    if (a.lat == null || a.lng == null || b.lat == null || b.lng == null) continue;
    final ax = (a.lng! - lng) * kx, ay = (a.lat! - lat) * ky;
    final bx = (b.lng! - lng) * kx, by = (b.lat! - lat) * ky;
    final dx = bx - ax, dy = by - ay;
    final len2 = dx * dx + dy * dy;
    final f = len2 == 0 ? 0.0 : (-(ax * dx + ay * dy) / len2).clamp(0.0, 1.0);
    final x = ax + f * dx, y = ay + f * dy;
    final d = math.sqrt(x * x + y * y);
    if (bestD == null || d < bestD) {
      bestD = d;
      best = a.km + (b.km - a.km) * f;
    }
  }
  return bestD != null && bestD <= kTowerChordM ? best : null;
}

/// How far a learned tower may lie from the stop-to-stop chord.
const double kTowerChordM = 8000;

/// The offline "line" in the server's line_view shape (+ "source"), so the
/// same timeline widget draws it. ETAs/times are from the timetable.
Map<String, dynamic> trainOfflineLine(OffTrain t, OffPosition pos) {
  final w = trainDhakaWall(pos.at);
  final start = _runStart(t, pos.at) ?? DateTime.utc(w.year, w.month, w.day).add(Duration(minutes: t.depMin));
  final out = <Map<String, dynamic>>[];
  int? nowI, nextI;
  final known = pos.state == 'running' || pos.state == 'arrived';
  for (var i = 0; i < t.stops.length; i++) {
    final s = t.stops[i];
    final passed = known && s.km * 1000 <= pos.km * 1000 + 150;
    if (passed) nowI = i;
    if (!passed && nextI == null && known) nextI = i;
    // an instant (UTC, "Z"): read back on any phone zone as the official time
    final sched = _wallToInstant(start.add(Duration(minutes: s.arrMin)));
    out.add({
      'id': s.id, 'bn': s.bn, 'en': s.en, 'km': s.km, 'stop': s.stop,
      'lat': s.lat, 'lng': s.lng,
      'sched': sched.toIso8601String(), 'eta': sched.toIso8601String(), 'passed': passed,
    });
  }
  int? passing;
  if (nowI != null && (pos.km - t.stops[nowI].km) <= 1.5) passing = nowI;
  return {
    'stations': out,
    'now_index': nowI,
    'passing': passing,
    'next_index': nextI,
    'source': pos.source,
    'state': pos.state,
  };
}

typedef TrainPackFetch = Future<Map<String, dynamic>> Function(String? have);

/// The offline file. Tests set [TrainOfflineStore.I] with a temp [dir].
class TrainOfflineStore extends ChangeNotifier {
  TrainOfflineStore({this.dir});
  static TrainOfflineStore I = TrainOfflineStore();

  final Directory? dir;
  TrainOfflinePack? _pack;
  bool _loaded = false;
  bool busy = false;

  TrainOfflinePack? get pack => _pack;

  Future<File> _file() async {
    final d = dir ?? await getApplicationSupportDirectory();
    return File('${d.path}/train_offline_v2.json');
  }

  Future<TrainOfflinePack?> load() async {
    if (_loaded) return _pack;
    _loaded = true;
    try {
      final f = await _file();
      if (!await f.exists()) return null;
      final raw = await f.readAsString();
      final j = jsonDecode(raw) as Map<String, dynamic>;
      _pack = TrainOfflinePack.fromJson(Map<String, dynamic>.from(j['pack'] as Map),
          savedAt: DateTime.tryParse('${j['saved_at']}'), sizeBytes: raw.length);
      notifyListeners();
    } catch (_) {
      _pack = null; // a broken file is ignored (downloaded again)
    }
    return _pack;
  }

  /// Download (or refresh) the pack. Returns false on no internet.
  Future<bool> download(TrainPackFetch fetch) async {
    if (busy) return false;
    busy = true;
    notifyListeners();
    try {
      final j = await fetch(_pack?.version);
      // {same: true} (or not_modified): the phone already has this version
      if ((j['same'] == true || j['not_modified'] == true) && _pack != null) {
        await _save(j, touchOnly: true);
        return true;
      }
      await _save(j);
      return true;
    } catch (_) {
      return false;
    } finally {
      busy = false;
      notifyListeners();
    }
  }

  Future<void> _save(Map<String, dynamic> j, {bool touchOnly = false}) async {
    final f = await _file();
    final now = DateTime.now();
    if (touchOnly) {
      final old = jsonDecode(await f.readAsString()) as Map<String, dynamic>;
      old['saved_at'] = now.toIso8601String();
      final raw = jsonEncode(old);
      await f.writeAsString(raw, flush: true);
      _pack = TrainOfflinePack.fromJson(Map<String, dynamic>.from(old['pack'] as Map),
          savedAt: now, sizeBytes: raw.length);
      return;
    }
    final raw = jsonEncode({'saved_at': now.toIso8601String(), 'pack': j});
    await f.writeAsString(raw, flush: true);
    _pack = TrainOfflinePack.fromJson(j, savedAt: now, sizeBytes: raw.length);
  }

  Future<void> remove() async {
    try {
      final f = await _file();
      if (await f.exists()) await f.delete();
    } catch (_) {
      // best-effort
    }
    _pack = null;
    notifyListeners();
  }

  @visibleForTesting
  void debugSet(TrainOfflinePack? p) {
    _pack = p;
    _loaded = true;
    notifyListeners();
  }
}

/// Human size: "1.2 MB" / "640 KB" (digits localised by the caller).
String trainSizeLabel(int bytes) {
  if (bytes >= 1024 * 1024) return '${(bytes / (1024 * 1024)).toStringAsFixed(1)} MB';
  return '${(bytes / 1024).ceil()} KB';
}

// ------------------------------------------------------------------ outbox

/// One report made without internet.
class TrainOutItem {
  final String kind; // checkin | text
  final String no;
  final Map<String, dynamic> body;
  const TrainOutItem(this.kind, this.no, this.body);
  Map<String, dynamic> toJson() => {'kind': kind, 'no': no, 'body': body};
}

/// Check-ins and shared texts (16318 replies, posts) wait here (saved on the phone) until the
/// internet returns; at most 50, older than 24 h are dropped (they would no
/// longer help anyone and the server would refuse them).
class TrainOutbox extends ValueNotifier<int> {
  TrainOutbox() : super(0);
  static TrainOutbox I = TrainOutbox();
  static const _key = 'train_outbox_v2';
  static const int max = 50;
  bool _flushing = false;

  Future<List<TrainOutItem>> _read() async {
    try {
      final p = await SharedPreferences.getInstance();
      final raw = p.getString(_key);
      if (raw == null) return [];
      final now = DateTime.now();
      return [
        for (final e in (jsonDecode(raw) as List))
          if (e is Map &&
              now.difference(DateTime.tryParse('${(e['body'] as Map?)?['at']}') ?? now).inHours < 24)
            TrainOutItem('${e['kind']}', '${e['no']}', Map<String, dynamic>.from(e['body'] as Map))
      ];
    } catch (_) {
      return [];
    }
  }

  Future<void> _write(List<TrainOutItem> items) async {
    try {
      final p = await SharedPreferences.getInstance();
      await p.setString(_key, jsonEncode([for (final i in items) i.toJson()]));
    } catch (_) {
      // best-effort
    }
    value = items.length;
  }

  Future<void> refreshCount() async => value = (await _read()).length;

  Future<void> add(TrainOutItem item) async {
    final items = await _read()..add(item);
    while (items.length > max) {
      items.removeAt(0);
    }
    await _write(items);
  }

  /// Send what waits. Stops at the first network error (still offline);
  /// a refused item (4xx) is dropped. Returns how many were sent.
  Future<int> flush(ApiClient api) async {
    if (_flushing) return 0;
    _flushing = true;
    var sent = 0;
    try {
      final items = await _read();
      while (items.isNotEmpty) {
        final i = items.first;
        try {
          if (i.kind == 'checkin') {
            await api.trainCheckin(i.no, i.body);
          } else {
            await api.trainText(i.body);
          }
          sent++;
        } on ApiException catch (e) {
          if ((e.status ?? 500) >= 500) break; // server trouble: try later
        } catch (_) {
          break; // still offline
        }
        items.removeAt(0);
      }
      await _write(items);
    } finally {
      _flushing = false;
    }
    return sent;
  }
}

/// train-e2e: the train list with NO internet. Before, the list said "could
/// not load" and the offline pack's timetables were unreachable (a dead
/// end); now the same rows come from the pack on the phone. [q] matches the
/// number (Bangla digits too), either name or any stop, like the server.
List<Map<String, dynamic>> trainOfflineSearch(TrainOfflinePack p, String q, {int limit = 60}) {
  final norm = trainSearchCanon(q);
  String hm(int m) {
    final x = ((m % 1440) + 1440) % 1440;
    return '${(x ~/ 60).toString().padLeft(2, '0')}:${(x % 60).toString().padLeft(2, '0')}';
  }

  // train-real: the station the query names (as the server does), so each
  // row can say when THIS train is there
  final here = _offStationQuery(p, norm);
  final out = <Map<String, dynamic>>[];
  for (final t in p.trains.values) {
    if (t.stops.isEmpty) continue;
    final names = [
      trainSearchCanon(t.no),
      trainSearchCanon(t.nameBn),
      trainSearchCanon(t.nameEn),
      for (final s in t.stops) ..._stopNames(s).$1,
    ];
    if (norm.isNotEmpty && !names.any((n) => n.isNotEmpty && n.contains(norm))) continue;
    final a = t.stops.first, b = t.stops.last;
    final row = <String, dynamic>{
      'no': t.no,
      'name_bn': t.nameBn,
      'name_en': t.nameEn,
      'from': {'id': a.id, 'bn': a.bn, 'en': a.en},
      'to': {'id': b.id, 'bn': b.bn, 'en': b.en},
      'dep': hm(t.depMin + a.depMin),
      'arr': hm(t.depMin + b.arrMin),
      // back to the server's numbers (0 = Monday) for the same row widget
      'off_days': [for (final d in t.offDays) d - 1]..sort(),
      'suspended': t.suspended,
      'approved': true,
      'offline': true,
    };
    final i = here.isEmpty ? -1 : t.stops.indexWhere((s) => here.contains(s.id));
    if (i >= 0) {
      final s = t.stops[i];
      final arr = i > 0 && s.hasArr ? hm(t.depMin + s.arrMin) : null;
      final dep = i < t.stops.length - 1 && s.hasDep ? hm(t.depMin + s.depMin) : null;
      row['at'] = {'id': s.id, 'bn': s.bn, 'en': s.en, 'arr': arr, 'dep': dep, 'time': dep ?? arr};
    }
    out.add(row);
  }
  if (here.isNotEmpty) {
    // trains that stop there first, in clock order; the rest after
    String k(Map r) => r['at'] is Map ? '0${(r['at'] as Map)['time'] ?? '99:99'}' : '1';
    out.sort((x, y) => k(x).compareTo(k(y)));
  }
  return out.length > limit ? out.sublist(0, limit) : out;
}

/// train-real: one form for typed text, like the server's train_names.canon:
/// lower case, ASCII digits, one form for the nukta letters (a keyboard types
/// U+09A1 U+09BC where the data has U+09DC), no apostrophes / dots / hyphens.
String trainSearchCanon(String x) => trainAsciiDigits(x.toLowerCase())
    .replaceAll(RegExp(r"['’`.]"), '')
    .replaceAll('-', ' ')
    .replaceAll(RegExp(r'[‌‍]'), '')
    .replaceAll(RegExp(r'\s+'), ' ')
    .trim();

String _coreName(String x) => trainSearchCanon(x).replaceAll(RegExp(r'\s*\(.*?\)\s*'), ' ').trim();

/// (full names + other names, core names + other names) of a stop.
(List<String>, List<String>) _stopNames(OffStop s) {
  final al = [for (final a in s.aliases) trainSearchCanon(a)];
  return (
    [trainSearchCanon(s.bn), trainSearchCanon(s.en), ...al].where((n) => n.isNotEmpty).toList(),
    [_coreName(s.bn), _coreName(s.en), ...al].where((n) => n.isNotEmpty).toList(),
  );
}

/// Station ids the (canonical) query names — exact (or core / other name),
/// else a name starting with it, else (5+ letters) a name containing it.
/// Empty for a train number or name.
Set<String> _offStationQuery(TrainOfflinePack p, String q) {
  if (q.length < 3 || RegExp(r'^\d+$').hasMatch(q)) return const {};
  final exact = <String>{}, start = <String>{}, inside = <String>{};
  for (final t in p.trains.values) {
    for (final s in t.stops) {
      final (full, core) = _stopNames(s);
      if (full.contains(q) || core.contains(q)) {
        exact.add(s.id);
      } else if (full.any((n) => n.startsWith(q))) {
        start.add(s.id);
      } else if (q.length >= 5 && full.any((n) => n.contains(q))) {
        inside.add(s.id);
      }
    }
  }
  return exact.isNotEmpty ? exact : (start.isNotEmpty ? start : inside);
}

/// train-e2e: the train's name in the reader's language (the list and the
/// header showed the Bangla name in the English app).
String trainNameOf(Map? tr, bool bn) {
  if (tr == null) return '';
  final b = '${tr['name_bn'] ?? ''}', e = '${tr['name_en'] ?? ''}';
  return bn && b.isNotEmpty ? b : (e.isNotEmpty ? e : b);
}
