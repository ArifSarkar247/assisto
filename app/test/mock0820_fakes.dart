// mock08-20: in-memory sources for the seller verification and offer code
// screens (widget tests + gallery shots). Shapes copy backend/core/
// market_verify.py and core/offer_codes.py payloads (money in POISHA).
// Made-up data only — test fixture, never shipped.
import 'dart:io' show SocketException;

import 'package:assisto/screens/market/seller_verify_screen.dart';
import 'package:assisto/screens/mktengine/offer_codes_screen.dart';

class FakeSellerVerifySource implements SellerVerifySource {
  FakeSellerVerifySource(
      {Map<String, String>? states, this.smsReady = false, this.offline = false, this.lang = 'en'})
      : states = states ?? {'nid': 'approved', 'trade': 'submitted', 'shop_photo': 'none', 'wallet': 'none'};

  final Map<String, String> states;
  final String lang;
  final bool smsReady;
  bool offline;
  final calls = <String>[];
  final uploads = <(String, int, String)>[]; // step, file count, source

  Map<String, dynamic> _payload() {
    final steps = [
      for (final s in kSvSteps)
        {
          'step': s,
          'state': states[s] ?? 'none',
          'required': s != 'trade',
          'note': states[s] == 'rejected' ? 'Blurry photo' : '',
          if (s == 'wallet' && states[s] != 'none') ...{'provider': 'bkash', 'last4': '2333', 'proven': false},
        },
    ];
    // owner 24 Dec: NID + live shop photo + wallet are required; the licence
    // is optional (extra badge) and offered last
    final todo = kSvSteps.where((s) => (states[s] ?? 'none') == 'none' || states[s] == 'rejected').toList();
    final next = todo.where((s) => s != 'trade').firstOrNull ?? todo.firstOrNull;
    final lvl = kSvSteps.where((s) => s != 'trade' && states[s] == 'approved').length;
    return {
      'steps': steps,
      'level': lvl,
      'verified': lvl == 3,
      'licence_verified': states['trade'] == 'approved',
      'review_hours': 48,
      'next_step': next,
      'sms_ready': smsReady,
      'purge_days': 90,
      // bn: what the server sends in Bangla (made-up shop)
      'shop_name': lang == 'bn' ? '\u09B0\u09B9\u09AE\u09BE\u09A8 \u09B8\u09CD\u099F\u09CB\u09B0' : 'Rahman Store',
      'area_label': lang == 'bn'
          ? '\u09AE\u09BF\u09B0\u09AA\u09C1\u09B0 \u09E7\u09E6, \u09A2\u09BE\u0995\u09BE'
          : 'Mirpur 10, Dhaka',
      'category_label': lang == 'bn' ? '\u09AE\u09C1\u09A6\u09BF' : 'Grocery',
      'seller_status': 'approved',
    };
  }

  @override
  Future<Map<String, dynamic>> load() async {
    calls.add('load');
    if (offline) throw const SocketException('offline');
    return _payload();
  }

  @override
  Future<Map<String, dynamic>> upload(String step, List<(List<int>, String)> files, {String source = ''}) async {
    calls.add('upload:$step');
    uploads.add((step, files.length, source));
    states[step] = 'submitted';
    return _payload();
  }

  @override
  Future<Map<String, dynamic>> walletStart(String provider, String number) async {
    calls.add('wallet:$provider:$number');
    if (!smsReady) {
      states['wallet'] = 'pending_sms';
      return {'ok': true, 'state': 'pending_sms', 'last4': '2333', ..._payload()};
    }
    states['wallet'] = 'pending_sms';
    return {'ok': true, 'state': 'code_sent', 'last4': '2333', ..._payload()};
  }

  @override
  Future<Map<String, dynamic>> walletConfirm(String code) async {
    calls.add('confirm:$code');
    states['wallet'] = 'submitted';
    return _payload();
  }

  @override
  Future<Map<String, dynamic>> deleteAll() async {
    calls.add('delete');
    for (final s in kSvSteps) {
      states[s] = 'none';
    }
    return {'ok': true, 'deleted': 4, ..._payload()};
  }
}

/// The picker the app would open: records camera vs gallery.
class FakePicker {
  final asked = <bool>[];
  Future<(List<int>, String)?> call(bool camera) async {
    asked.add(camera);
    return (const [0xFF, 0xD8, 0xFF, 0xE0, 1, 2, 3, 4], camera ? 'cam.jpg' : 'gal.jpg');
  }
}

class FakeOfferCodeSource implements OfferCodeSource {
  FakeOfferCodeSource({this.empty = false, this.lang = 'en'});
  bool empty;
  final String lang;
  final calls = <String>[];
  Map<String, dynamic>? lastCreate;
  Map<String, dynamic>? lastPost;

  Map<String, dynamic> code() {
    final bn = lang == 'bn';
    return {
      'id': 5,
      'code': 'SHEET50',
      'kind': 'flat',
      'amount': 5000,
      'min_order': 50000,
      'status': 'live',
      'once_per_customer': true,
      'terms': bn
          ? '৳৫০ ছাড় · ৳৫০০-র বেশি কেনায় · ৩১ ডিসেম্বর পর্যন্ত · একজন একবার'
          : '৳50 off · orders over ৳500 · until 31 Dec · once per customer',
      'results': {'orders': 12, 'sales': 840000, 'discount': 60000},
      'sources': [
        {
          'id': 5,
          'code': 'SHEET50',
          'main': true,
          'channel': 'facebook',
          'post_title': bn ? 'শীতের চাদর — নতুন স্টক' : 'Winter shawls — new stock',
          'date_text': bn ? '১৪ ডিসেম্বর' : '14 Dec',
          'orders': 9,
          'sales': 630000,
          'status': 'live',
        },
        {
          'id': 6,
          'code': 'SHEET50-WA',
          'main': false,
          'channel': 'whatsapp',
          'post_title': '',
          'date_text': bn ? '১৬ ডিসেম্বর' : '16 Dec',
          'orders': 3,
          'sales': 210000,
          'status': 'live',
        },
      ],
    };
  }

  @override
  Future<Map<String, dynamic>> list() async {
    calls.add('list');
    return {
      'codes': empty ? [] : [code()],
      'posts': [],
      'channels': kOfcChannels,
    };
  }

  @override
  Future<Map<String, dynamic>> create(Map<String, dynamic> body) async {
    calls.add('create');
    lastCreate = body;
    empty = false;
    return {'code': code()};
  }

  @override
  Future<Map<String, dynamic>> addPost(int id, Map<String, dynamic> body) async {
    calls.add('post:$id');
    lastPost = body;
    return {'code': code()};
  }

  @override
  Future<Map<String, dynamic>> stop(int id) async {
    calls.add('stop:$id');
    return {'code': code()};
  }
}
