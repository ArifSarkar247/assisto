// meet05: a fake team-meetings API + fictional data (gallery + tests).
// Sample people are made up.
import 'package:assisto/api.dart';
import 'package:assisto/team_meetings/team_meeting_api.dart';

DateTime meetClock() => DateTime(2026, 12, 21, 15, 50);

String _n(bool bn, String en, String b) => bn ? b : en;

const tmNamesEn = [
  'Rahim',
  'Rahela',
  'Tanvir',
  'Mitu',
  'Jamil',
  'Sumi',
  'Nadia',
  'Babu',
];
const tmNamesBn = [
  'রহিম',
  'রাহেলা',
  'তানভীর',
  'মিতু',
  'জামিল',
  'সুমি',
  'নাদিয়া',
  'বাবু',
];

Map<String, dynamic> meetPrice({
  int credits = 9,
  int max = 20,
  int balance = 160,
}) => {'credits': credits, 'max_credits': max, 'balance': balance};

Map<String, dynamic> meetList(String l, {int max = 8, int maxMinutes = 90}) {
  final bn = l == 'bn';
  final at = meetClock().add(const Duration(minutes: 10));
  final thu = DateTime(2026, 12, 24, 11);
  return {
    'max': max,
    'max_minutes': maxMinutes,
    'minutes_price': meetPrice(),
    'meetings': [
      {
        'meeting_id': 11,
        'title': _n(bn, 'Weekly sales meeting', 'সাপ্তাহিক বিক্রির মিটিং'),
        'kind': 'video',
        'state': 'scheduled',
        'scheduled_at': at.toIso8601String(),
        'duration_min': 45,
        'is_host': true,
        'people': 8,
        'code': 'KDR-4821',
        'link_path': '/m/KDR-4821',
        'ai_notes': true,
        'waiting_room': true,
        'max': max,
        'max_minutes': maxMinutes,
        'minutes_price': meetPrice(),
      },
      {
        'meeting_id': 12,
        'title': _n(bn, 'Client review', 'ক্লায়েন্ট রিভিউ'),
        'kind': 'video',
        'state': 'scheduled',
        'scheduled_at': thu.toIso8601String(),
        'duration_min': 30,
        'is_host': false,
        'people': 4,
        'code': 'PQT-1180',
        'link_path': '/m/PQT-1180',
        'ai_notes': false,
      },
    ],
  };
}

Map<String, dynamic> meetSnap(
  String l, {
  int n = 8,
  bool host = true,
  bool ai = true,
  int? room = 5,
  int waiting = 0,
}) {
  final names = l == 'bn' ? tmNamesBn : tmNamesEn;
  return {
    'meeting_id': 11,
    'title': l == 'bn' ? 'সাপ্তাহিক বিক্রির মিটিং' : 'Weekly sales meeting',
    'kind': 'video',
    'state': 'live',
    'started_at': meetClock()
        .subtract(const Duration(minutes: 12, seconds: 40))
        .toIso8601String(),
    'ended_at': null,
    'duration_min': 45,
    'code': 'KDR-4821',
    'link_path': '/m/KDR-4821',
    'waiting_room': true,
    'ai_notes': ai,
    'is_host': host,
    'my_state': host ? 'host' : 'admitted',
    'in_call': true,
    'room_id': room,
    'max': 8,
    'max_minutes': 90,
    'seats_used': n,
    'people': [
      for (var i = 0; i < n; i++)
        {
          'user_id': i + 1,
          'name': names[i],
          'state': i == 0 ? 'host' : 'admitted',
          'in_call': true,
          'is_me': i == 0,
        },
      for (var i = 0; i < waiting; i++)
        {
          'user_id': 50 + i,
          'name': 'Guest ${i + 1}',
          'state': 'waiting',
          'in_call': false,
          'is_me': false,
        },
    ],
    if (host) 'minutes_price': meetPrice(),
  };
}

Map<String, dynamic> meetMinutes(String l) {
  final bn = l == 'bn';
  return {
    'meeting_id': 11,
    'title': _n(bn, 'Weekly sales meeting', 'সাপ্তাহিক বিক্রির মিটিং'),
    'langs': [l],
    'minutes_price': meetPrice(),
    'minutes': {
      'lang': l,
      'status': 'ready',
      'edited': false,
      'sent': false,
      'ai_written': true,
      'ai_badge': _n(
        bn,
        'Written by AI. Check before sending — fix any mistake right here.',
        'AI-র লেখা। পাঠানোর আগে দেখে নিন — ভুল থাকলে এখানেই ঠিক করুন।',
      ),
      'short': _n(
        bn,
        'December sales are at 86% of target. Late Chattogram deliveries are the main problem. Winter offer starts 24 Dec.',
        'ডিসেম্বরের বিক্রি লক্ষ্যের ৮৬%। চট্টগ্রামে দেরিতে ডেলিভারিই মূল সমস্যা। শীতের অফার শুরু ২৪ ডিসেম্বর।',
      ),
      'decisions': [
        _n(
          bn,
          'Add a second courier for Chattogram.',
          'চট্টগ্রামের জন্য দ্বিতীয় কুরিয়ার নেওয়া হবে।',
        ),
        _n(
          bn,
          'Winter offer: 10% off, new customers only.',
          'শীতের অফার: শুধু নতুন গ্রাহকদের ১০% ছাড়।',
        ),
      ],
      'tasks': [
        {
          'what': _n(bn, 'Compare courier prices', 'কুরিয়ারের দাম তুলনা'),
          'who': _n(bn, 'Tanvir', 'তানভীর'),
          'when': '2026-12-22',
          'when_text': null,
        },
        {
          'what': _n(bn, 'Offer poster', 'অফারের পোস্টার'),
          'who': _n(bn, 'Mitu', 'মিতু'),
          'when': '2026-12-23',
          'when_text': null,
        },
      ],
      'open_questions': const [],
    },
  };
}

Map<String, dynamic> meetEnded(String l) => {
  ...meetSnap(l),
  'state': 'ended',
  'started_at': DateTime(2026, 12, 21, 16).toIso8601String(),
  'ended_at': DateTime(2026, 12, 21, 16, 42).toIso8601String(),
};

/// Records every call; answers from the maps above (or throws [fail]).
class FakeTeamMeetingApi extends TeamMeetingApi {
  FakeTeamMeetingApi({
    this.lang = 'en',
    this.listAnswer,
    this.minutesAnswer,
    this.fail,
  }) : super(ApiClient());
  final String lang;
  Map<String, dynamic>? listAnswer;
  Map<String, dynamic>? minutesAnswer;
  Object? fail;
  final List<String> calls = [];
  Map<String, dynamic> writeAnswer = const {};
  Object? enterError;

  Future<Map<String, dynamic>> _ok(
    String what,
    Map<String, dynamic> Function() f,
  ) async {
    calls.add(what);
    final e = fail;
    if (e != null) throw e;
    return f();
  }

  @override
  Future<Map<String, dynamic>> list() =>
      _ok('list', () => listAnswer ?? meetList(lang));
  @override
  Future<Map<String, dynamic>> get(int id) =>
      _ok('get $id', () => meetSnap(lang));
  @override
  Future<Map<String, dynamic>> edit(int id, Map<String, dynamic> body) => _ok(
    'edit $id ${body.keys.join(',')}',
    () => {...meetSnap(lang), 'state': 'scheduled', ...body},
  );
  @override
  Future<Map<String, dynamic>> enter(
    int id, {
    bool aiNoticeSeen = false,
  }) async {
    calls.add('enter $id ${aiNoticeSeen ? 'seen' : ''}'.trim());
    final e = enterError;
    if (e != null && !aiNoticeSeen) throw e;
    return meetSnap(lang);
  }

  @override
  Future<Map<String, dynamic>> minutes(int id) =>
      _ok('minutes $id', () => minutesAnswer ?? meetMinutes(lang));
  @override
  Future<Map<String, dynamic>> writeMinutes(int id) =>
      _ok('write $id', () => writeAnswer);
  @override
  Future<Map<String, dynamic>> sendMinutes(int id, String lang) => _ok(
    'send $id $lang',
    () => {
      ...(meetMinutes(lang)['minutes'] as Map<String, dynamic>),
      'sent': true,
    },
  );
  @override
  Future<Map<String, dynamic>> leave(int id) =>
      _ok('leave $id', () => {'ok': true});
  @override
  Future<Map<String, dynamic>> end(int id) =>
      _ok('end $id', () => meetEnded(lang));
  @override
  Future<Map<String, dynamic>> admit(int id, int userId) =>
      _ok('admit $id $userId', () => meetSnap(lang));
  @override
  Future<Map<String, dynamic>> deny(int id, int userId) =>
      _ok('deny $id $userId', () => meetSnap(lang));
  @override
  Future<Map<String, dynamic>> note(int id, String text) =>
      _ok('note $id', () => {'ok': true});
}

/// An ApiException like the server's 409 (code + detail).
ApiException meetErr(
  int status,
  String code, [
  Map<String, dynamic> extra = const {},
]) => ApiException(code, status, null, code, {
  'code': code,
  'detail': code,
  ...extra,
});
