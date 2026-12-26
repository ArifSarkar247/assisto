// shop-offers (REMAINING_WORK new-1; owner yes with conditions, inbox 031,
// mockup 80): a verified shop's own offer codes on the public Offers page.
//
//   ShopOffersScreen      everyone: shop · rough area, end date, offer, code
//                         with Copy, honest source line, "Report this offer"
//                         (3 different reports hold it — server).
//   MyShopOffersScreen    the shop owner: my public offers + "Post a shop
//                         offer" (pick one of my live codes, offer text,
//                         division, category). Only verified shops can post.
//
// Owner conditions: NO Boost row at all (no price set); nearby ordering ONLY
// when the location permission was ALREADY granted — this file never asks
// for it (Geolocator.checkPermission + last known position, turned into one
// of the 8 divisions on the phone; only that division name is sent). Behind
// the switch shop_offers_public. Strings: the bilingual table below.
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:geolocator/geolocator.dart';

import '../../api.dart';
import '../../ds/ds.dart';
import '../../theme.dart';

// ------------------------------------------------------------------ source
abstract class ShopOffersSource {
  Future<Map<String, dynamic>> feed({String division = '', String category = ''});
  Future<Map<String, dynamic>> report(int id);
  Future<Map<String, dynamic>> mine();
  Future<List<Map<String, dynamic>>> myCodes();
  Future<Map<String, dynamic>> publish(int codeId, Map<String, dynamic> body);
  Future<Map<String, dynamic>> stop(int offerId);
}

Map<String, dynamic> soMap(Object? v) => v is Map ? v.cast<String, dynamic>() : <String, dynamic>{};
List<Map<String, dynamic>> soList(Object? v) => v is List ? v.map(soMap).toList() : const [];

class ApiShopOffersSource implements ShopOffersSource {
  final ApiClient api;
  ApiShopOffersSource(this.api);
  @override
  Future<Map<String, dynamic>> feed({String division = '', String category = ''}) {
    final q = <String>[
      if (division.isNotEmpty) 'division=${Uri.encodeQueryComponent(division)}',
      if (category.isNotEmpty) 'category=${Uri.encodeQueryComponent(category)}',
    ].join('&');
    return api.getJson(q.isEmpty ? '/offers/shops' : '/offers/shops?$q');
  }

  @override
  Future<Map<String, dynamic>> report(int id) => api.postJson('/offers/shops/$id/report');
  @override
  Future<Map<String, dynamic>> mine() => api.getJson('/bizai/offers/public');
  @override
  Future<List<Map<String, dynamic>>> myCodes() async => soList((await api.getJson('/bizai/offers'))['codes']);
  @override
  Future<Map<String, dynamic>> publish(int codeId, Map<String, dynamic> body) =>
      api.postJson('/bizai/offers/$codeId/public', body);
  @override
  Future<Map<String, dynamic>> stop(int offerId) => api.postJson('/bizai/offers/public/$offerId/stop');
}

// ---------------------------------------------------- rough area (no asking)
const kDivisions = ['dhaka', 'chattogram', 'rajshahi', 'khulna', 'barishal', 'sylhet', 'rangpur', 'mymensingh'];
const _divCenters = {
  'dhaka': (23.81, 90.41),
  'chattogram': (22.36, 91.78),
  'rajshahi': (24.37, 88.60),
  'khulna': (22.85, 89.54),
  'barishal': (22.70, 90.35),
  'sylhet': (24.89, 91.87),
  'rangpur': (25.74, 89.28),
  'mymensingh': (24.75, 90.42),
};

/// The division whose centre is nearest (rough, phone-side only).
String nearestDivision(double lat, double lng) {
  var best = 'dhaka';
  var bestD = double.infinity;
  _divCenters.forEach((k, c) {
    final d = math.pow(lat - c.$1, 2) + math.pow((lng - c.$2) * math.cos(lat * math.pi / 180), 2);
    if (d < bestD) {
      bestD = d.toDouble();
      best = k;
    }
  });
  return best;
}

/// Which division to put first — ONLY when the location permission is
/// already granted. Never requests a permission, never turns on GPS.
typedef DivisionLookup = Future<String?> Function();

Future<String?> divisionIfAlreadyAllowed() async {
  try {
    final p = await Geolocator.checkPermission();
    if (p != LocationPermission.always && p != LocationPermission.whileInUse) return null;
    final pos = await Geolocator.getLastKnownPosition();
    if (pos == null) return null;
    return nearestDivision(pos.latitude, pos.longitude);
  } catch (_) {
    return null;
  }
}

// ----------------------------------------------------------------- strings
bool _bn(BuildContext c) => Localizations.localeOf(c).languageCode == 'bn';

String soStr(BuildContext c, String key) {
  final p = _soStrings[key];
  if (p == null) return key;
  return _bn(c) ? p[0] : p[1];
}

const Map<String, List<String>> _soStrings = {
  'soTitle': ['\u09A6\u09CB\u0995\u09BE\u09A8\u09C7\u09B0 \u0985\u09AB\u09BE\u09B0', 'Shop offers'],
  'soMineTitle': ['\u0985\u09AB\u09BE\u09B0 \u09AA\u09BE\u09A4\u09BE\u09AF\u09BC \u0986\u09AE\u09BE\u09B0 \u0985\u09AB\u09BE\u09B0', 'My offers on the Offers page'],
  'soPostTitle': ['\u09A6\u09CB\u0995\u09BE\u09A8\u09C7\u09B0 \u0985\u09AB\u09BE\u09B0 \u09A6\u09BF\u09A8', 'Post a shop offer'],
  'soCopy': ['\u0995\u09AA\u09BF', 'Copy'],
  'soCopied': ['\u0995\u09CB\u09A1 \u0995\u09AA\u09BF \u09B9\u09AF\u09BC\u09C7\u099B\u09C7', 'Code copied'],
  'soReport': ['\u098F\u0987 \u0985\u09AB\u09BE\u09B0 \u09B0\u09BF\u09AA\u09CB\u09B0\u09CD\u099F \u0995\u09B0\u09C1\u09A8', 'Report this offer'],
  'soReportTitle': ['\u0985\u09AB\u09BE\u09B0\u099F\u09BF \u09B0\u09BF\u09AA\u09CB\u09B0\u09CD\u099F \u0995\u09B0\u09AC\u09C7\u09A8?', 'Report this offer?'],
  'soReportBody': ['\u09AD\u09C1\u09AF\u09BC\u09BE, \u09AD\u09C1\u09B2 \u09AC\u09BE \u09AE\u09C7\u09AF\u09BC\u09BE\u09A6-\u09AA\u09C7\u09B0\u09CB\u09A8\u09CB \u0985\u09AB\u09BE\u09B0 \u09B9\u09B2\u09C7 \u09B0\u09BF\u09AA\u09CB\u09B0\u09CD\u099F \u0995\u09B0\u09C1\u09A8। \u0995\u09AF\u09BC\u09C7\u0995\u099C\u09A8 \u09B0\u09BF\u09AA\u09CB\u09B0\u09CD\u099F \u0995\u09B0\u09B2\u09C7 \u0985\u09AB\u09BE\u09B0\u099F\u09BF \u09AF\u09BE\u099A\u09BE\u0987\u09AF\u09BC\u09C7\u09B0 \u099C\u09A8\u09CD\u09AF \u09B8\u09B0\u09BF\u09AF\u09BC\u09C7 \u09B0\u09BE\u0996\u09BE \u09B9\u09AF\u09BC।', 'Report it if it is fake, wrong or expired. When several people report it, the offer is held for review.'],
  'soReportDone': ['\u09A7\u09A8\u09CD\u09AF\u09AC\u09BE\u09A6 — \u09B0\u09BF\u09AA\u09CB\u09B0\u09CD\u099F \u09AA\u09C7\u09AF\u09BC\u09C7\u099B\u09BF।', 'Thanks — report received.'],
  'soCancel': ['\u09AC\u09BE\u09A4\u09BF\u09B2', 'Cancel'],
  'soEmpty': ['\u098F\u0996\u09A8 \u0995\u09CB\u09A8\u09CB \u09A6\u09CB\u0995\u09BE\u09A8\u09C7\u09B0 \u0985\u09AB\u09BE\u09B0 \u09A8\u09C7\u0987।', 'No shop offers right now.'],
  'soNearFirst': ['\u0986\u09AA\u09A8\u09BE\u09B0 \u098F\u09B2\u09BE\u0995\u09BE\u09B0 \u0985\u09AB\u09BE\u09B0 \u0986\u0997\u09C7 \u09A6\u09C7\u0996\u09BE\u09A8\u09CB \u09B9\u099A\u09CD\u099B\u09C7 (\u09AE\u09CB\u099F\u09BE \u098F\u09B2\u09BE\u0995\u09BE, \u09B8\u09A0\u09BF\u0995 \u09A0\u09BF\u0995\u09BE\u09A8\u09BE \u09A8\u09AF\u09BC)।', 'Offers in your area come first (rough area, never your exact address).'],
  'soLoadFail': ['\u09B2\u09CB\u09A1 \u09B9\u09AF\u09BC\u09A8\u09BF — \u0986\u09AC\u09BE\u09B0 \u099A\u09C7\u09B7\u09CD\u099F\u09BE \u0995\u09B0\u09C1\u09A8।', 'Could not load — try again.'],
  'soRetry': ['\u0986\u09AC\u09BE\u09B0 \u099A\u09C7\u09B7\u09CD\u099F\u09BE', 'Try again'],
  'soNotVerified': ['\u09B6\u09C1\u09A7\u09C1 \u09AF\u09BE\u099A\u09BE\u0987-\u0995\u09B0\u09BE \u09A6\u09CB\u0995\u09BE\u09A8 \u0985\u09AB\u09BE\u09B0 \u09A6\u09BF\u09A4\u09C7 \u09AA\u09BE\u09B0\u09C7 — \u0986\u0997\u09C7 Assisto Market-\u098F \u09A6\u09CB\u0995\u09BE\u09A8 \u09AF\u09BE\u099A\u09BE\u0987 \u09B6\u09C7\u09B7 \u0995\u09B0\u09C1\u09A8।', 'Only verified shops can post offers — finish your shop verification in Assisto Market first.'],
  'soVerifiedNote': ['\u09B6\u09C1\u09A7\u09C1 \u09AF\u09BE\u099A\u09BE\u0987-\u0995\u09B0\u09BE \u09A6\u09CB\u0995\u09BE\u09A8 \u0985\u09AB\u09BE\u09B0 \u09A6\u09BF\u09A4\u09C7 \u09AA\u09BE\u09B0\u09C7। \u09AD\u09C1\u09AF\u09BC\u09BE \u09AC\u09BE \u09AE\u09C7\u09AF\u09BC\u09BE\u09A6-\u09AA\u09C7\u09B0\u09CB\u09A8\u09CB \u0985\u09AB\u09BE\u09B0 \u09A8\u09BF\u099C\u09C7 \u09A5\u09C7\u0995\u09C7 \u09B8\u09B0\u09C7 \u09AF\u09BE\u09AF\u09BC।', 'Only verified shops can post. Fake or expired offers are removed automatically.'],
  'soPickCode': ['\u0995\u09CB\u09A8 \u0985\u09AB\u09BE\u09B0 \u0995\u09CB\u09A1', 'Which offer code'],
  'soNoCodes': ['\u099A\u09BE\u09B2\u09C1 \u0995\u09CB\u09A8\u09CB \u0985\u09AB\u09BE\u09B0 \u0995\u09CB\u09A1 \u09A8\u09C7\u0987 — \u0986\u0997\u09C7 "\u0985\u09AB\u09BE\u09B0 \u0995\u09CB\u09A1" \u09AA\u09BE\u09A4\u09BE\u09AF\u09BC \u09B6\u09C7\u09B7 \u09A4\u09BE\u09B0\u09BF\u0996\u09B8\u09B9 \u098F\u0995\u099F\u09BF \u0995\u09CB\u09A1 \u09AC\u09BE\u09A8\u09BE\u09A8।', 'No live offer code — first make one with an end date on the "Offer codes" page.'],
  'soOfferText': ['\u0985\u09AB\u09BE\u09B0 (\u09EA–\u09EE\u09E6 \u0985\u0995\u09CD\u09B7\u09B0; \u09AB\u09CB\u09A8 \u09A8\u09AE\u09CD\u09AC\u09B0 \u09AC\u09BE \u09B2\u09BF\u0982\u0995 \u09A8\u09AF\u09BC)', 'Offer (4–80 characters; no phone number or link)'],
  'soDivision': ['\u09AC\u09BF\u09AD\u09BE\u0997', 'Division'],
  'soCategory': ['\u09AC\u09BF\u09AD\u09BE\u0997 (\u09AA\u09A3\u09CD\u09AF\u09C7\u09B0 \u09A7\u09B0\u09A8)', 'Category'],
  'soPublish': ['\u0985\u09AB\u09BE\u09B0 \u09AA\u09CD\u09B0\u0995\u09BE\u09B6 \u0995\u09B0\u09C1\u09A8', 'Publish offer'],
  'soStop': ['\u09AC\u09A8\u09CD\u09A7 \u0995\u09B0\u09C1\u09A8', 'Stop'],
  'soState_live': ['\u099A\u09BE\u09B2\u09C1', 'Live'],
  'soState_stopped': ['\u09AC\u09A8\u09CD\u09A7', 'Stopped'],
  'soState_ended': ['\u09AE\u09C7\u09AF\u09BC\u09BE\u09A6 \u09B6\u09C7\u09B7', 'Ended'],
  'soState_held': ['\u09AF\u09BE\u099A\u09BE\u0987 \u099A\u09B2\u099B\u09C7', 'Under review'],
  'soErrGeneric': ['\u098F\u0996\u09A8 \u0995\u09B0\u09BE \u0997\u09C7\u09B2 \u09A8\u09BE — \u0986\u09AC\u09BE\u09B0 \u099A\u09C7\u09B7\u09CD\u099F\u09BE \u0995\u09B0\u09C1\u09A8।', 'Could not do that now — please try again.'],
  'div_dhaka': ['\u09A2\u09BE\u0995\u09BE', 'Dhaka'],
  'div_chattogram': ['\u099A\u099F\u09CD\u099F\u0997\u09CD\u09B0\u09BE\u09AE', 'Chattogram'],
  'div_rajshahi': ['\u09B0\u09BE\u099C\u09B6\u09BE\u09B9\u09C0', 'Rajshahi'],
  'div_khulna': ['\u0996\u09C1\u09B2\u09A8\u09BE', 'Khulna'],
  'div_barishal': ['\u09AC\u09B0\u09BF\u09B6\u09BE\u09B2', 'Barishal'],
  'div_sylhet': ['\u09B8\u09BF\u09B2\u09C7\u099F', 'Sylhet'],
  'div_rangpur': ['\u09B0\u0982\u09AA\u09C1\u09B0', 'Rangpur'],
  'div_mymensingh': ['\u09AE\u09AF\u09BC\u09AE\u09A8\u09B8\u09BF\u0982\u09B9', 'Mymensingh'],
  'cat_grocery': ['\u09AC\u09BE\u099C\u09BE\u09B0 \u0993 \u09AE\u09C1\u09A6\u09BF', 'Groceries'],
  'cat_fashion': ['\u09AA\u09CB\u09B6\u09BE\u0995', 'Fashion'],
  'cat_mobile': ['\u09AE\u09CB\u09AC\u09BE\u0987\u09B2', 'Mobile'],
  'cat_electronics': ['\u0987\u09B2\u09C7\u0995\u099F\u09CD\u09B0\u09A8\u09BF\u0995\u09CD\u09B8', 'Electronics'],
  'cat_food': ['\u0996\u09BE\u09AC\u09BE\u09B0', 'Food'],
  'cat_beauty': ['\u09B8\u09CC\u09A8\u09CD\u09A6\u09B0\u09CD\u09AF', 'Beauty'],
  'cat_home': ['\u0998\u09B0-\u09B8\u0982\u09B8\u09BE\u09B0', 'Home'],
  'cat_kids': ['\u09B6\u09BF\u09B6\u09C1', 'Kids'],
  'cat_health': ['\u09B8\u09CD\u09AC\u09BE\u09B8\u09CD\u09A5\u09CD\u09AF', 'Health'],
};

const _cats = ['grocery', 'fashion', 'mobile', 'electronics', 'food', 'beauty', 'home', 'kids', 'health'];

String _err(BuildContext c, Object e) {
  if (e is ApiException) {
    final d = e.body?['detail'];
    if (d is String && d.isNotEmpty) return d; // the server's own bn/en sentence
  }
  return soStr(c, 'soErrGeneric');
}

Widget _note(BuildContext c, IconData icon, String text, {bool ok = false, Key? key}) {
  final a = AssistoTokens.of(c);
  final (bg, ink) = ok ? (a.successContainer, a.onSuccessContainer) : (a.infoContainer, a.onInfoContainer);
  return Container(
    key: key,
    width: double.infinity,
    padding: const EdgeInsets.all(Gap.md),
    decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(DsRadius.card)),
    child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Icon(icon, color: ink, size: 20),
      const SizedBox(width: Gap.sm),
      Expanded(child: Text(text, style: AType.bodyMedium.copyWith(color: ink))),
    ]),
  );
}

class ShopOfferCard extends StatelessWidget {
  final Map<String, dynamic> offer;
  final VoidCallback? onReport;
  final Widget? trailing;
  const ShopOfferCard({super.key, required this.offer, this.onReport, this.trailing});

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final code = '${offer['code'] ?? ''}';
    final shop = '${offer['shop'] ?? ''}';
    final area = '${offer['area'] ?? ''}';
    return DsCard(
      padding: const EdgeInsets.all(Gap.md),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Icon(Icons.local_offer_rounded, color: scheme.primary, size: 20),
          const SizedBox(width: Gap.sm),
          Expanded(
            child: Text(area.isEmpty ? shop : '$shop · $area',
                maxLines: 2, overflow: TextOverflow.ellipsis,
                style: AType.labelLarge.copyWith(color: scheme.ds.muted)),
          ),
          if (trailing != null) trailing!,
        ]),
        const SizedBox(height: Gap.sm),
        Text('${offer['title'] ?? ''}', style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700)),
        if ('${offer['terms'] ?? ''}'.isNotEmpty) ...[
          const SizedBox(height: Gap.xs),
          Text('${offer['terms']}', style: AType.bodyMedium),
        ],
        if ('${offer['ends_text'] ?? ''}'.isNotEmpty) ...[
          const SizedBox(height: Gap.xs),
          Text('${offer['ends_text']}', style: AType.labelLarge.copyWith(fontWeight: FontWeight.w600)),
        ],
        if (code.isNotEmpty) ...[
          const SizedBox(height: Gap.sm),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.xs),
            decoration: BoxDecoration(
                border: Border.all(color: scheme.primary), borderRadius: BorderRadius.circular(Radii.sm)),
            child: Row(children: [
              Expanded(
                child: Text(code,
                    key: ValueKey('so-code-${offer['id']}'),
                    style: AType.titleSmall.copyWith(fontWeight: FontWeight.w700, letterSpacing: 1.2)),
              ),
              TextButton.icon(
                key: ValueKey('so-copy-${offer['id']}'),
                onPressed: () async {
                  await Clipboard.setData(ClipboardData(text: code));
                  if (context.mounted) {
                    ScaffoldMessenger.of(context)
                      ..hideCurrentSnackBar()
                      ..showSnackBar(SnackBar(content: Text(soStr(context, 'soCopied'))));
                  }
                },
                icon: const Icon(Icons.copy_rounded, size: 18),
                label: Text(soStr(context, 'soCopy')),
              ),
            ]),
          ),
        ],
        const SizedBox(height: Gap.xs),
        Text('${offer['source'] ?? ''}', style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
        if (onReport != null)
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: TextButton.icon(
              key: ValueKey('so-report-${offer['id']}'),
              onPressed: onReport,
              icon: const Icon(Icons.flag_outlined, size: 18),
              label: Text(soStr(context, 'soReport')),
            ),
          ),
      ]),
    );
  }
}

// ================================================================== public
class ShopOffersScreen extends StatefulWidget {
  final ShopOffersSource source;
  final DivisionLookup division;
  const ShopOffersScreen({super.key, required this.source, this.division = divisionIfAlreadyAllowed});

  @override
  State<ShopOffersScreen> createState() => _ShopOffersScreenState();
}

class _ShopOffersScreenState extends State<ShopOffersScreen> {
  List<Map<String, dynamic>>? _offers;
  bool _failed = false;
  String? _div;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _failed = false);
    try {
      _div = await widget.division();
      final r = await widget.source.feed(division: _div ?? '');
      _offers = soList(r['offers']);
    } catch (_) {
      _failed = true;
    }
    if (mounted) setState(() {});
  }

  Future<void> _report(Map<String, dynamic> o) async {
    final go = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true,
        title: Text(soStr(ctx, 'soReportTitle')),
        content: Text(soStr(ctx, 'soReportBody')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(soStr(ctx, 'soCancel'))),
          FilledButton(
              key: const ValueKey('so-report-yes'),
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(soStr(ctx, 'soReport'))),
        ],
      ),
    );
    if (go != true || !mounted) return;
    try {
      await widget.source.report((o['id'] as num).toInt());
      if (mounted) {
        ScaffoldMessenger.of(context)
          ..hideCurrentSnackBar()
          ..showSnackBar(SnackBar(content: Text(soStr(context, 'soReportDone'))));
      }
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(_err(context, e))));
    }
  }

  @override
  Widget build(BuildContext context) {
    final o = _offers;
    return Scaffold(
      appBar: AppBar(title: Text(soStr(context, 'soTitle'))),
      body: _failed
          ? ListView(padding: const EdgeInsets.all(Gap.lg), children: [
              _note(context, Icons.cloud_off_rounded, soStr(context, 'soLoadFail')),
              const SizedBox(height: Gap.md),
              DsButton.secondary(label: soStr(context, 'soRetry'), onPressed: _load),
            ])
          : o == null
              ? const Center(child: CircularProgressIndicator())
              : RefreshIndicator(
                  onRefresh: _load,
                  child: ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 96), children: [
                    if (_div != null) ...[
                      _note(context, Icons.near_me_rounded, soStr(context, 'soNearFirst'),
                          key: const ValueKey('so-near-first')),
                      const SizedBox(height: Gap.md),
                    ],
                    if (o.isEmpty)
                      _note(context, Icons.local_offer_outlined, soStr(context, 'soEmpty'),
                          key: const ValueKey('so-empty'))
                    else
                      for (final x in o)
                        Padding(
                          padding: const EdgeInsets.only(bottom: Gap.md),
                          child: ShopOfferCard(offer: x, onReport: () => _report(x)),
                        ),
                  ]),
                ),
    );
  }
}

// =============================================================== shop owner
class MyShopOffersScreen extends StatefulWidget {
  final ShopOffersSource source;
  const MyShopOffersScreen({super.key, required this.source});

  @override
  State<MyShopOffersScreen> createState() => _MyShopOffersScreenState();
}

class _MyShopOffersScreenState extends State<MyShopOffersScreen> {
  Map<String, dynamic>? _mine;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _failed = false);
    try {
      _mine = await widget.source.mine();
    } catch (_) {
      _failed = true;
    }
    if (mounted) setState(() {});
  }

  Future<void> _post() async {
    final done = await Navigator.push<bool>(
        context, MaterialPageRoute(builder: (_) => PostShopOfferScreen(source: widget.source)));
    if (done == true && mounted) _load();
  }

  @override
  Widget build(BuildContext context) {
    final m = _mine;
    final verified = m?['verified'] == true;
    final offers = soList(m?['offers']);
    return Scaffold(
      appBar: AppBar(title: Text(soStr(context, 'soMineTitle'))),
      body: _failed
          ? ListView(padding: const EdgeInsets.all(Gap.lg), children: [
              _note(context, Icons.cloud_off_rounded, soStr(context, 'soLoadFail')),
              const SizedBox(height: Gap.md),
              DsButton.secondary(label: soStr(context, 'soRetry'), onPressed: _load),
            ])
          : m == null
              ? const Center(child: CircularProgressIndicator())
              : ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 120), children: [
                  _note(context, verified ? Icons.verified_user_rounded : Icons.info_outline_rounded,
                      soStr(context, verified ? 'soVerifiedNote' : 'soNotVerified'),
                      ok: verified, key: const ValueKey('so-verified-note')),
                  const SizedBox(height: Gap.md),
                  for (final o in offers)
                    Padding(
                      padding: const EdgeInsets.only(bottom: Gap.md),
                      child: ShopOfferCard(
                        offer: o,
                        trailing: Text(soStr(context, 'soState_${o['state'] ?? 'live'}'),
                            style: AType.labelMedium.copyWith(fontWeight: FontWeight.w700)),
                      ),
                    ),
                  for (final o in offers.where((o) => o['state'] == 'live'))
                    Align(
                      alignment: AlignmentDirectional.centerEnd,
                      child: TextButton(
                        key: ValueKey('so-stop-${o['id']}'),
                        onPressed: () async {
                          try {
                            await widget.source.stop((o['id'] as num).toInt());
                          } catch (e) {
                            if (context.mounted) {
                              ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(_err(context, e))));
                            }
                          }
                          _load();
                        },
                        child: Text('${soStr(context, 'soStop')}: ${o['code'] ?? ''}'),
                      ),
                    ),
                ]),
      bottomNavigationBar: m == null || !verified
          ? null
          : SafeArea(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.md),
                child: DsButton(
                    key: const ValueKey('so-post'),
                    label: soStr(context, 'soPostTitle'),
                    icon: Icons.add_rounded,
                    expand: true,
                    onPressed: _post),
              ),
            ),
    );
  }
}

class PostShopOfferScreen extends StatefulWidget {
  final ShopOffersSource source;
  const PostShopOfferScreen({super.key, required this.source});

  @override
  State<PostShopOfferScreen> createState() => _PostShopOfferScreenState();
}

class _PostShopOfferScreenState extends State<PostShopOfferScreen> {
  List<Map<String, dynamic>>? _codes;
  int? _code;
  String _div = 'dhaka';
  String _cat = 'grocery';
  final _title = TextEditingController();
  bool _busy = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _title.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final all = await widget.source.myCodes();
      _codes = all.where((c) => c['status'] == 'live' && c['expires_at'] != null).toList();
      if (_codes!.isNotEmpty) _code = (_codes!.first['id'] as num).toInt();
    } catch (_) {
      _codes = const [];
    }
    if (mounted) setState(() {});
  }

  Future<void> _publish() async {
    final code = _code;
    if (code == null) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await widget.source.publish(code, {'title': _title.text.trim(), 'division': _div, 'category': _cat});
      if (mounted) Navigator.pop(context, true);
      return;
    } catch (e) {
      if (mounted) _error = _err(context, e);
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final codes = _codes;
    return Scaffold(
      appBar: AppBar(title: Text(soStr(context, 'soPostTitle'))),
      body: codes == null
          ? const Center(child: CircularProgressIndicator())
          : ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 120), children: [
              if (codes.isEmpty)
                _note(context, Icons.info_outline_rounded, soStr(context, 'soNoCodes'), key: const ValueKey('so-no-codes'))
              else ...[
                DropdownButtonFormField<int>(
                  key: const ValueKey('so-code-pick'),
                  initialValue: _code,
                  isExpanded: true,
                  decoration: InputDecoration(labelText: soStr(context, 'soPickCode')),
                  items: [
                    for (final c in codes)
                      DropdownMenuItem(
                          value: (c['id'] as num).toInt(),
                          child: Text('${c['code']} · ${c['terms'] ?? ''}', overflow: TextOverflow.ellipsis)),
                  ],
                  onChanged: (v) => setState(() => _code = v),
                ),
                const SizedBox(height: Gap.md),
                TextField(
                  key: const ValueKey('so-title'),
                  controller: _title,
                  inputFormatters: [LengthLimitingTextInputFormatter(80)],
                  decoration: InputDecoration(labelText: soStr(context, 'soOfferText')),
                ),
                const SizedBox(height: Gap.md),
                DropdownButtonFormField<String>(
                  key: const ValueKey('so-division'),
                  initialValue: _div,
                  isExpanded: true,
                  decoration: InputDecoration(labelText: soStr(context, 'soDivision')),
                  items: [
                    for (final d in kDivisions) DropdownMenuItem(value: d, child: Text(soStr(context, 'div_$d'))),
                  ],
                  onChanged: (v) => setState(() => _div = v ?? _div),
                ),
                const SizedBox(height: Gap.md),
                DropdownButtonFormField<String>(
                  key: const ValueKey('so-category'),
                  initialValue: _cat,
                  isExpanded: true,
                  decoration: InputDecoration(labelText: soStr(context, 'soCategory')),
                  items: [
                    for (final c in _cats) DropdownMenuItem(value: c, child: Text(soStr(context, 'cat_$c'))),
                  ],
                  onChanged: (v) => setState(() => _cat = v ?? _cat),
                ),
                const SizedBox(height: Gap.md),
                if (_error != null) ...[
                  _note(context, Icons.error_outline_rounded, _error!, key: const ValueKey('so-error')),
                  const SizedBox(height: Gap.md),
                ],
                _note(context, Icons.verified_user_rounded, soStr(context, 'soVerifiedNote'), ok: true),
              ],
            ]),
      bottomNavigationBar: codes == null || codes.isEmpty
          ? null
          : SafeArea(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.md),
                child: DsButton(
                    key: const ValueKey('so-publish'),
                    label: soStr(context, 'soPublish'),
                    busy: _busy,
                    expand: true,
                    onPressed: _busy ? null : _publish),
              ),
            ),
    );
  }
}
