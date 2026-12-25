// tracker-wizard: the fake wizard API shared by tracker_wizard_test.dart and
// tracker_wizard_shots_test.dart (no network, no SMS).
import 'package:assisto/api.dart';
import 'package:assisto/vehicle/tracker_wizard_logic.dart';

import 'fake_api.dart';

const twIp = '16.4.105.173';

String twLuhn(String p14) {
  var sum = 0;
  for (var i = 0; i < 14; i++) {
    var d = int.parse(p14[i]);
    if (i.isOdd) {
      d *= 2;
      if (d > 9) d -= 9;
    }
    sum += d;
  }
  return '$p14${(10 - sum % 10) % 10}';
}

/// The server's wizard API as a fake (same SMS formats as
/// backend/core/tracker_wizard.py — the Django tests pin the real strings).
class WizFakeApi extends FakeApi {
  WizFakeApi({this.dnsReady = false});
  final bool dnsReady;
  final List<Map<String, dynamic>> posted = [];
  final List<String> plans = [];
  String state = 'pending';
  bool hasFix = false;
  int setupS = 360;
  String? refuse; // a machine reason for the next bind

  Map<String, dynamic> tracker() => {
    'id': 9,
    'state': state,
    'protocol': posted.isEmpty ? 'h02' : posted.last['protocol'],
    'pair_expires_at': DateTime.now().toUtc().add(const Duration(minutes: 9)).toIso8601String(),
  };

  static const _apn = {
    'gp': 'gpinternet',
    'robi': 'internet',
    'airtel': 'internet',
    'banglalink': 'blweb',
    'teletalk': 'wap',
  };

  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    if (path == '/vehicle/wizard/models') {
      return {
        'models': [
          for (final m in kTwModels)
            {
              'id': m.id,
              'name': m.name,
              'brand': m.brand,
              'protocol': m.protocol,
              'network': m.network,
              'form': m.form,
              'status': m.status,
              'accepts_domain': m.acceptsDomain,
              'id_kind': m.idKind,
            },
        ],
        'sends_sms': false,
      };
    }
    if (path.startsWith('/vehicle/wizard/plan')) {
      plans.add(path);
      final q = Uri.parse(path).queryParameters;
      final model = q['model']!, op = q['operator']!, apn = _apn[op]!;
      final pw = q['password'] ?? '';
      final dns = dnsReady && (model == 'gt06n' || model == 'fmb');
      final host = dns ? 'gps.lifeassisto.com' : twIp;
      final steps = model.startsWith('st')
          ? [
              ['803${pw.isEmpty ? '0000' : pw} $apn', 'apn'],
              ['804${pw.isEmpty ? '0000' : pw} $host 5023', 'server'],
              ['710${pw.isEmpty ? '0000' : pw}', 'gprs_on'],
            ]
          : [
              ['APN,$apn#', 'apn'],
              ['SERVER,${dns ? 1 : 0},$host,5023,0#', 'server'],
              ['GPRSON,1#', 'gprs_on'],
              ['TIMER,10,180#', 'interval'],
            ];
      return {
        'apn': apn,
        'operator': {'id': op},
        'server': {'address': host, 'kind': dns ? 'dns' : 'ip', 'port': 5023},
        'reply_ok': model.startsWith('st') ? 'SET OK' : 'OK',
        'steps': [
          for (var i = 0; i < steps.length; i++) {'n': i + 1, 'sms': steps[i][0], 'what': steps[i][1]},
        ],
        'sends_sms': false,
      };
    }
    if (path == '/vehicle/wizard/status/9') {
      return {
        'id': 9,
        'state': state,
        'connected': state == 'paired',
        'has_fix': hasFix,
        'setup_s': state == 'paired' && hasFix ? setupS : null,
        'pair_expires_at': state == 'expired'
            ? DateTime.now().toUtc().subtract(const Duration(minutes: 1)).toIso8601String()
            : DateTime.now().toUtc().add(const Duration(minutes: 9)).toIso8601String(),
      };
    }
    return super.getJson(path);
  }

  @override
  Future<Map<String, dynamic>> postJson(String path, [Map<String, dynamic> body = const {}]) async {
    if (path == '/vehicle/trackers') {
      final r = refuse;
      if (r != null) {
        refuse = null;
        throw ApiException(r, 409, null, r);
      }
      posted.add(body);
      if (state == 'expired') state = 'pending';
      return {'ok': true, 'tracker': tracker()};
    }
    return super.postJson(path, body);
  }
}
