// merge-03-06: in-memory fakes for the CCTV direct screens (mockups 03) and
// the digital-legacy screens (mockups 06) — widget tests + gallery shots.
import 'dart:typed_data';

import 'package:assisto/api.dart';
import 'package:assisto/cctvdirect/direct_discovery.dart';
import 'package:assisto/cctvdirect/direct_engine.dart';
import 'package:assisto/cctvdirect/direct_vault.dart';
import 'package:assisto/legacy/legacy_source.dart';

import 'cctv1_fakes.dart';

class MemBox implements SecretBox {
  final Map<String, String> m = {};
  @override
  Future<String?> read(String key) async => m[key];
  @override
  Future<void> write(String key, String value) async => m[key] = value;
  @override
  Future<void> delete(String key) async => m.remove(key);
}

const hikInfo = DirectDeviceInfo(
    brand: 'hikvision', host: '192.168.0.64', model: 'DS-7208HQHI-K1', serial: 'DS-7208HQHI-K1-0001', kind: 'DVR');

List<DirectChannel> sixChannels(String lang) {
  final bn = lang == 'bn';
  return [
    DirectChannel(1, bn ? 'গেট' : 'Gate'),
    DirectChannel(2, bn ? 'দোকান' : 'Shop'),
    DirectChannel(3, bn ? 'ক্যাশ' : 'Cash'),
    DirectChannel(4, bn ? 'সিঁড়ি' : 'Stairs'),
    DirectChannel(5, bn ? 'ছাদ' : 'Roof'),
    const DirectChannel(6, '', online: false),
  ];
}

class FakeDirectSession implements DirectSession {
  @override
  final DirectDeviceInfo info;
  final List<DirectChannel> chs;
  final bool pictures;
  final List<Uri> alarmHooks = [];
  int snapshots = 0;
  bool closed = false;
  FakeDirectSession({this.info = hikInfo, List<DirectChannel>? chs, this.pictures = false})
      : chs = chs ?? sixChannels('en');

  @override
  Future<List<DirectChannel>> channels() async => chs;

  @override
  Future<Uint8List> snapshot(int channel, {bool sub = false}) async {
    snapshots++;
    if (!pictures || sub) throw const DirectFailure(DirectError.snapshotFailed);
    return Uint8List.fromList(const [0xff, 0xd8, 0xff, 0xd9]);
  }

  @override
  Future<void> setAlarmPush(Uri hookUrl, {int slot = 1}) async {
    if (info.brand == 'dahua') throw const DirectFailure(DirectError.notSupported);
    alarmHooks.add(hookUrl);
  }

  @override
  void close() => closed = true;
}

Future<ScanResult> fakeScan({bool sweep = false}) async => const ScanResult([
      FoundDevice('192.168.0.64', brand: 'hikvision', model: 'DS-7208HQHI-K1', serial: 'S1', via: 'sadp'),
      FoundDevice('192.168.0.108', brand: 'dahua', model: 'NVR4108HS', via: 'onvif'),
      FoundDevice('192.168.0.23', via: 'onvif'),
    ]);

/// Records every camera the screen adds (and refuses a password).
class RecordingWatchman extends FakeWatchman {
  final List<Map<String, dynamic>> bodies = [];

  /// Throw the server's 402 camera_cap after this many cameras.
  final int? capAfter;
  RecordingWatchman({this.capAfter}) : super('data');

  @override
  Future<Map<String, dynamic>> addCamera(int siteId, Map<String, dynamic> body) async {
    if (capAfter != null && bodies.length >= capAfter!) {
      throw ApiException('Your plan includes 4 cameras; an extra camera needs 30 credits (you don\'t have enough).', 402);
    }
    bodies.add(body);
    return {...await super.addCamera(siteId, body), 'id': 30 + bodies.length, 'camera_token': 'tok${bodies.length}'};
  }
}

const watchLimits = {'included_cameras': 4, 'credits_per_extra_camera': 30, 'period_days': 30};

Map<String, dynamic> fakeSite({bool gatewayOn = false}) => {
      'id': 7,
      'name': 'Mirpur shop',
      'kind': 'shop',
      'gateway': 'phone',
      'gateway_state': {'online': gatewayOn},
    };

// ----------------------------------------------------------------- legacy
class FakeLegacy implements LegacySource {
  final String lang;
  String state;
  int window;
  bool enabled;

  /// paid_steps.sms.why: 'sms_gateway_not_set' | 'cost_not_covered' | '' (on)
  String smsWhy;
  bool fail;
  final List<Map<String, dynamic>> saves = [];
  final List<String> views = [];
  int imHeres = 0;
  List<Map<String, dynamic>> trusted;
  List<Map<String, dynamic>> grants;

  FakeLegacy({
    this.lang = 'en',
    this.state = 'watching',
    this.window = 60,
    this.enabled = true,
    this.smsWhy = 'sms_gateway_not_set',
    this.fail = false,
    List<Map<String, dynamic>>? trusted,
    List<Map<String, dynamic>>? grants,
  })  : trusted = trusted ??
            [
              {'id': 21, 'name': lang == 'bn' ? 'রিনা' : 'Rina'},
              {'id': 22, 'name': lang == 'bn' ? 'মামা' : 'Uncle'},
            ],
        grants = grants ?? [fakeGrant(lang)];

  List<Map<String, dynamic>> _timeline(int w) => [
        {'step': 'push', 'day': w},
        {'step': 'sms_call', 'day': w + 3},
        {'step': 'trusted', 'day': w + 6},
        {'step': 'final_wait', 'day': w + 6, 'wait_days': 7},
      ];

  Map<String, dynamic> status() => {
        'enabled': enabled,
        'state': state,
        'window_days': window,
        'window_default': 60,
        'windows': [30, 60, 90],
        'timeline': _timeline(window),
        'paid_steps': {
          'sms': {'on': smsWhy.isEmpty, 'why': smsWhy},
          'call': {'on': false, 'why': smsWhy.isEmpty ? 'call_gateway_not_set' : smsWhy},
        },
        'nominees': [
          {'id': 5, 'name': lang == 'bn' ? 'রহিমা' : 'Rahima', 'scopes': ['emergency', 'accounts', 'wishes']},
        ],
        'trusted': trusted,
        'grants': const [],
        'audit': const [],
      };

  void _maybeFail() {
    if (fail) throw ApiException('Error 500', 500);
  }

  @override
  Future<Map<String, dynamic>> rule() async {
    _maybeFail();
    return status();
  }

  @override
  Future<Map<String, dynamic>> save(Map<String, dynamic> body) async {
    _maybeFail();
    saves.add(body);
    window = (body['window_days'] as num).toInt();
    enabled = body['enabled'] == true;
    state = enabled ? 'watching' : 'off';
    final ids = (body['trusted_user_ids'] as List).cast<int>();
    trusted = [
      for (final id in ids) {'id': id, 'name': 'P$id'}
    ];
    return status();
  }

  @override
  Future<Map<String, dynamic>> imHere() async {
    imHeres++;
    state = 'watching';
    return status();
  }

  @override
  Future<List<Map<String, dynamic>>> circle() async => [
        {'user_id': 21, 'name': lang == 'bn' ? 'রিনা' : 'Rina'},
        {'user_id': 22, 'name': lang == 'bn' ? 'মামা' : 'Uncle'},
        {'user_id': 23, 'name': lang == 'bn' ? 'সুমন' : 'Sumon'},
      ];

  @override
  Future<List<Map<String, dynamic>>> shared() async {
    _maybeFail();
    return grants;
  }

  @override
  Future<Map<String, dynamic>> view(int grantId, String scope) async {
    views.add(scope);
    final bn = lang == 'bn';
    final data = switch (scope) {
      'emergency' => {
          'blood_group': 'B+',
          'allergies': '',
          'medicines': bn ? 'মেটফরমিন ৫০০' : 'Metformin 500',
          'conditions': bn ? 'ডায়াবেটিস' : 'Diabetes',
          'contacts': '01710000000',
        },
      'accounts' => [
          {'name': 'Sonali Bank', 'type': 'bank'},
          {'name': bn ? 'বিকাশ' : 'bKash', 'type': 'bkash'},
        ],
      'wishes' => {'wishes': bn ? 'জমির দলিল আলমারিতে।' : 'The land papers are in the cupboard.'},
      _ => <String, dynamic>{},
    };
    return {'scope': scope, 'view_only': true, 'data': data};
  }
}

Map<String, dynamic> fakeGrant(String lang) => {
      'id': 9,
      'owner_name': lang == 'bn' ? 'আবদুল করিম' : 'Abdul Karim',
      'scopes': ['emergency', 'accounts', 'wishes'],
      'released_at': '2026-12-18T10:00:00+06:00',
      'wait_days': 7,
      'confirmed_by': 2,
      'view_only': true,
    };
