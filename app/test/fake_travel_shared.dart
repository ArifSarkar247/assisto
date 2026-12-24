// mock-01 (owner mockup 01_travel_shared): FakeApi / gallery stubs for the
// shared trip plan — the server's real response shape
// (backend/core/travel_shared.py trip_dict). Made-up people and prices.

Map<String, dynamic> _who(int id, String name, {bool me = false}) =>
    {'user_id': id, 'name': name, 'me': me};

/// Cox's Bazar, 3 people: Sakib moved the hotel check-out (the banner),
/// three lines on day 1, ৳18,600 split three ways (Rina gets ৳1,400).
Map<String, dynamic> fakeSharedTrip({bool bn = false, bool pending = true}) {
  final mitu = bn ? 'আরিফ' : 'Mitu', rina = bn ? 'রিনা' : 'Rina', sakib = bn ? 'সাকিব' : 'Sakib';
  return {
    'ok': true, 'id': 5, 'title': bn ? 'কক্সবাজার ভ্রমণ' : "Cox's Bazar trip",
    'start': '2026-12-26', 'end': '2026-12-28', 'days': 3, 'creator': true, 'me': 1,
    'source_trip_id': 1,
    'members': [
      {..._who(1, mitu, me: true), 'creator': true},
      {..._who(2, rina), 'creator': false},
      {..._who(3, sakib), 'creator': false},
    ],
    'items': [
      {'id': 11, 'day': '2026-12-26', 'time': '07:30', 'title': bn ? 'ঢাকা থেকে বাস' : 'bus from Dhaka',
       'kind': 'bus', 'version': 1, 'added_by': _who(1, mitu, me: true)},
      {'id': 12, 'day': '2026-12-26', 'time': '16:00', 'title': bn ? 'হোটেলে চেক-ইন' : 'hotel check-in',
       'kind': 'hotel', 'version': 1, 'added_by': _who(2, rina)},
      {'id': 13, 'day': '2026-12-26', 'time': '18:00', 'title': bn ? 'লাবণী সৈকত' : 'Laboni beach',
       'kind': 'beach', 'version': 1, 'added_by': _who(3, sakib)},
    ],
    'costs': [
      {'id': 21, 'label': bn ? 'বাস' : 'bus', 'amount': 550000, 'version': 1,
       'paid_by': _who(1, mitu, me: true), 'added_by': _who(1, mitu, me: true)},
      {'id': 22, 'label': bn ? 'হোটেল' : 'hotel', 'amount': 760000, 'version': 1,
       'paid_by': _who(2, rina), 'added_by': _who(2, rina)},
      {'id': 23, 'label': bn ? 'খাবার' : 'food', 'amount': 550000, 'version': 1,
       'paid_by': _who(3, sakib), 'added_by': _who(3, sakib)},
    ],
    'split': {
      'total': 1860000, 'each': 620000, 'n': 3, 'settled': false,
      'top': {'user_id': 2, 'name': rina, 'gets': 140000, 'me': false},
      'balances': [],
    },
    'pending': pending
        ? {'id': 31, 'actor': _who(3, sakib), 'target': 'item', 'action': 'edit',
           'before': {'day': '2026-12-28', 'time': '11:00', 'title': bn ? 'হোটেল চেক-আউট' : 'hotel check-out', 'kind': 'hotel', 'version': 1},
           'after': {'day': '2026-12-28', 'time': '12:00', 'title': bn ? 'হোটেল চেক-আউট' : 'hotel check-out', 'kind': 'hotel', 'version': 2},
           'undone': false, 'at': '2026-12-24T08:00:00+00:00', 'can_undo': true}
        : null,
    'changes': [],
  };
}

Map<String, dynamic>? fakeTravelSharedGet(String path, {required bool bn, required bool empty}) {
  if (path == '/travel/shared') {
    return {
      'ok': true,
      'trips': empty
          ? <Map<String, dynamic>>[]
          : [
              {'id': 5, 'title': bn ? 'কক্সবাজার ভ্রমণ' : "Cox's Bazar trip", 'start': '2026-12-26',
               'end': '2026-12-28', 'members': 3, 'source_trip_id': 1},
            ],
    };
  }
  if (path.startsWith('/travel/shared/')) return fakeSharedTrip(bn: bn);
  return null;
}

/// POSTs answer with the plan (the banner gone after Undo / OK).
Map<String, dynamic>? fakeTravelSharedPost(String path, Map<String, dynamic> body, {required bool bn}) {
  if (!path.startsWith('/travel/shared')) return null;
  final undoOrSeen = path.endsWith('/undo') || path.endsWith('/seen');
  final t = fakeSharedTrip(bn: bn, pending: !undoOrSeen);
  return t;
}
