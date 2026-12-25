import '../api.dart';

/// meet05 (mockup 05, owner yes 24 Dec): the office / team meetings API
/// (backend core/views_meetings.py). A meeting is a thin layer over a My
/// Circle group call: the live call is an ordinary GroupCall room
/// (`room_id` in the snapshot).
///
/// Every number the pages show comes from the server: the participant cap
/// (`max`, measured by the mesh load test and enforced by the server), the
/// meeting length cap (`max_minutes`) and the AI-minutes price
/// (`minutes_price`, set through Profit Guard; host only).
class TeamMeetingApi {
  TeamMeetingApi(this.api);
  final ApiClient api;

  Future<Map<String, dynamic>> list() => api.getJson('/meetings');

  Future<Map<String, dynamic>> create({
    required String title,
    String kind = 'video',
    DateTime? scheduledAt,
    int? durationMin,
    bool waitingRoom = true,
    bool aiNotes = false,
  }) => api.postJson('/meetings', {
    'title': title,
    'kind': kind,
    if (scheduledAt != null)
      'scheduled_at': scheduledAt.toUtc().toIso8601String(),
    if (durationMin != null) 'duration_min': durationMin,
    'waiting_room': waitingRoom,
    'ai_notes': aiNotes,
  });

  /// Code or link -> the snapshot (inside) or the lobby (`my_state`
  /// 'waiting').
  Future<Map<String, dynamic>> joinCode(String code) =>
      api.postJson('/meetings/join-code', {'code': code});

  Future<Map<String, dynamic>> get(int id) => api.getJson('/meetings/$id');

  Future<Map<String, dynamic>> edit(int id, Map<String, dynamic> body) =>
      api.patchJson('/meetings/$id', body);

  Future<Map<String, dynamic>> admit(int id, int userId) =>
      api.postJson('/meetings/$id/admit', {'user_id': userId});

  Future<Map<String, dynamic>> deny(int id, int userId) =>
      api.postJson('/meetings/$id/deny', {'user_id': userId});

  Future<Map<String, dynamic>> enter(int id, {bool aiNoticeSeen = false}) =>
      api.postJson('/meetings/$id/enter', {
        if (aiNoticeSeen) 'ai_notice_seen': true,
      });

  Future<Map<String, dynamic>> leave(int id) =>
      api.postJson('/meetings/$id/leave');

  Future<Map<String, dynamic>> end(int id) => api.postJson('/meetings/$id/end');

  /// One sentence this phone transcribed from MY voice (never audio).
  Future<Map<String, dynamic>> note(int id, String text) =>
      api.postJson('/meetings/$id/notes', {'text': text});

  Future<Map<String, dynamic>> minutes(int id) =>
      api.getJson('/meetings/$id/minutes');

  /// Host: write the minutes (charged the price shown first).
  Future<Map<String, dynamic>> writeMinutes(int id) =>
      api.postJson('/meetings/$id/minutes');

  Future<Map<String, dynamic>> sendMinutes(int id, String lang) =>
      api.postJson('/meetings/$id/minutes/send', {'lang': lang});
}

/// The AI-minutes price the server set through Profit Guard (host only).
class MinutesPrice {
  const MinutesPrice({
    required this.credits,
    required this.maxCredits,
    required this.balance,
  });
  final int credits;
  final int maxCredits;
  final int balance;

  bool get affordable => balance >= credits;

  static MinutesPrice? of(Object? raw) {
    if (raw is! Map) return null;
    int n(Object? v) => v is num ? v.toInt() : int.tryParse('$v') ?? 0;
    final c = n(raw['credits']);
    final m = n(raw['max_credits']);
    if (c <= 0 && m <= 0) return null;
    return MinutesPrice(
      credits: c,
      maxCredits: m > 0 ? m : c,
      balance: n(raw['balance']),
    );
  }
}

/// Small pure readers over a meeting snapshot / list row.
class MeetingView {
  MeetingView(this.raw);
  final Map<String, dynamic> raw;

  int get id => _int(raw['meeting_id'] ?? raw['id']);
  String get title => '${raw['title'] ?? ''}';
  String get kind => '${raw['kind'] ?? 'video'}';
  bool get video => kind == 'video';
  String get state => '${raw['state'] ?? ''}';
  bool get live => state == 'live';
  bool get isHost => raw['is_host'] == true;
  bool get aiNotes => raw['ai_notes'] == true;
  bool get waitingRoom => raw['waiting_room'] != false;
  String get code => '${raw['code'] ?? ''}';
  String get myState => '${raw['my_state'] ?? ''}';
  bool get waiting => myState == 'waiting';
  int get durationMin => _int(raw['duration_min'], 45);
  int? get roomId {
    final r = _int(raw['room_id']);
    return r > 0 ? r : null;
  }

  /// The server's participant cap (0 = unknown).
  int get max => _int(raw['max']);
  int get maxMinutes => _int(raw['max_minutes']);

  /// People inside (list rows carry a count; snapshots a list).
  int get peopleCount {
    final p = raw['people'];
    if (p is List) {
      return p
          .whereType<Map>()
          .where((x) => x['state'] == 'host' || x['state'] == 'admitted')
          .length;
    }
    return _int(p);
  }

  List<Map<String, dynamic>> get people => [
    for (final x in (raw['people'] is List ? raw['people'] as List : const []))
      if (x is Map) x.cast<String, dynamic>(),
  ];

  List<Map<String, dynamic>> get waitingPeople =>
      people.where((p) => p['state'] == 'waiting').toList();

  bool get full => max > 0 && _int(raw['seats_used'], peopleCount) >= max;

  DateTime? get scheduledAt => _time(raw['scheduled_at']);
  DateTime? get startedAt => _time(raw['started_at']);

  /// Shareable link (https://lifeassisto.com/m/CODE).
  String get link {
    final p = '${raw['link_path'] ?? (code.isEmpty ? '' : '/m/$code')}';
    return p.isEmpty ? '' : 'lifeassisto.com$p';
  }

  MinutesPrice? get price => MinutesPrice.of(raw['minutes_price']);

  static int _int(Object? v, [int fallback = 0]) =>
      v is num ? v.toInt() : int.tryParse('${v ?? ''}') ?? fallback;

  static DateTime? _time(Object? v) {
    if (v == null) return null;
    return DateTime.tryParse('$v')?.toLocal();
  }
}

/// "In 10 min" / "Live now" / null for a meeting card badge.
({bool live, int minutes})? startsIn(MeetingView m, DateTime now) {
  if (m.live) return (live: true, minutes: 0);
  final at = m.scheduledAt;
  if (at == null || m.state != 'scheduled') return null;
  final d = at.difference(now).inMinutes;
  if (d < 0 || d > 120) return null;
  return (live: false, minutes: d);
}
