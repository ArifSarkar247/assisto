// tracker-wizard (owner-approved mockup 29, inbox 013): the pure logic of the
// self-serve "Add a tracker" wizard — no widgets, unit-tested.
//
// The capability table mirrors backend/core/tracker_wizard.py MODELS (the
// server copy wins: GET /vehicle/wizard/models replaces this list). The app
// keeps this copy so step 1 draws at once, even offline.

/// One supported tracker model.
class TwModel {
  const TwModel({
    required this.id,
    required this.name,
    required this.brand,
    required this.protocol,
    required this.network,
    required this.form,
    required this.status,
    required this.acceptsDomain,
    required this.idKind,
  });

  final String id, name, brand, protocol, network, form, status, idKind;
  final bool acceptsDomain;

  bool get isSinoTrack => brand == 'sinotrack';
  bool get id10 => idKind == 'id_10';

  /// Default device password (the setup SMS carries it).
  String get defaultPassword => switch (brand) {
        'sinotrack' => '0000',
        'coban' => '123456',
        _ => '',
      };

  static TwModel? fromJson(Map<String, dynamic> j) {
    final id = '${j['id'] ?? ''}';
    final proto = '${j['protocol'] ?? ''}';
    if (id.isEmpty || proto.isEmpty) return null;
    return TwModel(
      id: id,
      name: '${j['name'] ?? id}',
      brand: '${j['brand'] ?? ''}',
      protocol: proto,
      network: '${j['network'] ?? ''}',
      form: '${j['form'] ?? ''}',
      status: '${j['status'] ?? 'early'}',
      acceptsDomain: j['accepts_domain'] == true,
      idKind: '${j['id_kind'] ?? 'imei_15'}',
    );
  }
}

const List<TwModel> kTwModels = [
  TwModel(id: 'st906', name: 'SinoTrack ST-906 4G', brand: 'sinotrack', protocol: 'h02',
      network: '4G', form: 'bike_car', status: 'testing', acceptsDomain: false, idKind: 'id_10'),
  TwModel(id: 'st901', name: 'SinoTrack ST-901 / 901L', brand: 'sinotrack', protocol: 'h02',
      network: '2G', form: 'bike_car', status: 'testing', acceptsDomain: false, idKind: 'id_10'),
  TwModel(id: 'st903', name: 'SinoTrack ST-903', brand: 'sinotrack', protocol: 'h02',
      network: '2G', form: 'portable', status: 'testing', acceptsDomain: false, idKind: 'id_10'),
  TwModel(id: 'gt06n', name: 'Concox GT06N', brand: 'concox', protocol: 'gt06',
      network: '2G', form: 'bike_car', status: 'early', acceptsDomain: true, idKind: 'imei_15'),
  TwModel(id: 'tk103', name: 'Coban TK103', brand: 'coban', protocol: 'tk103',
      network: '2G', form: 'bike_car', status: 'early', acceptsDomain: false, idKind: 'imei_15'),
  TwModel(id: 'fmb', name: 'Teltonika FMB', brand: 'teltonika', protocol: 'teltonika',
      network: '2G', form: 'car', status: 'early', acceptsDomain: true, idKind: 'imei_15'),
];

/// The five Bangladesh operators, in the order of step 4, with the public
/// internet APN (sources: backend/core/tracker_wizard.py docstring). The
/// server's plan carries the APN actually used; this copy is for display
/// before the plan arrives.
const List<(String, String)> kTwOperators = [
  ('gp', 'gpinternet'),
  ('robi', 'internet'),
  ('airtel', 'internet'),
  ('banglalink', 'blweb'),
  ('teletalk', 'wap'),
];

String twApnFor(String operator) =>
    kTwOperators.firstWhere((o) => o.$1 == operator, orElse: () => ('', '')).$2;

/// Result of checking the typed tracker id.
enum TwIdCheck { empty, ok, tooShort, tooLong, imeiNotId, badCheckDigit }

String twDigits(String s) => s.replaceAll(RegExp(r'\D'), '');

bool twLuhnOk(String d) {
  if (d.length != 15 || int.tryParse(d) == null) return false;
  var sum = 0;
  for (var i = 0; i < 15; i++) {
    var x = d.codeUnitAt(i) - 48;
    if (i.isOdd) {
      x *= 2;
      if (x > 9) x -= 9;
    }
    sum += x;
  }
  return sum % 10 == 0;
}

/// Checked as the user types (step 3). SinoTrack labels print a 10-digit
/// device ID; the 15-digit IMEI is the most common mistake.
TwIdCheck twCheckId(TwModel m, String raw) {
  final d = twDigits(raw);
  if (d.isEmpty) return TwIdCheck.empty;
  if (m.id10) {
    if (d.length == 15) return TwIdCheck.imeiNotId;
    if (d.length < 10) return TwIdCheck.tooShort;
    if (d.length > 10) return TwIdCheck.tooLong;
    return TwIdCheck.ok;
  }
  if (d.length < 15) return TwIdCheck.tooShort;
  if (d.length > 15) return TwIdCheck.tooLong;
  return twLuhnOk(d) ? TwIdCheck.ok : TwIdCheck.badCheckDigit;
}

/// Picks the tracker id out of a scanned code (QR text or barcode): the
/// first digit run that passes [twCheckId] for this model, else null.
String? twIdFromScan(TwModel m, String text) {
  for (final run in RegExp(r'\d{10,17}').allMatches(text)) {
    final d = run.group(0)!;
    if (twCheckId(m, d) == TwIdCheck.ok) return d;
  }
  return null;
}

/// Bangladesh mobile number -> 11 digits "01XXXXXXXXX", or null.
String? twNormalizeBdMobile(String raw) {
  var d = twDigits(raw);
  if (d.startsWith('880')) d = d.substring(2);
  if (d.length == 10 && d.startsWith('1')) d = '0$d';
  if (!RegExp(r'^01[3-9]\d{8}$').hasMatch(d)) return null;
  return d;
}

/// The operator a number's prefix was issued to (numbers can be ported, so
/// this is only a hint — the user's pick always wins).
String? twOperatorFromNumber(String raw) {
  final d = twNormalizeBdMobile(raw);
  if (d == null) return null;
  return switch (d.substring(0, 3)) {
    '017' || '013' => 'gp',
    '018' => 'robi',
    '016' => 'airtel',
    '019' || '014' => 'banglalink',
    '015' => 'teletalk',
    _ => null,
  };
}

/// mm:ss for a duration (never negative).
String twMmSs(Duration d) {
  final s = d.inSeconds < 0 ? 0 : d.inSeconds;
  return '${(s ~/ 60).toString().padLeft(2, '0')}:${(s % 60).toString().padLeft(2, '0')}';
}
