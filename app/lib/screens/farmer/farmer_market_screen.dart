// farm-listing + feed (REMAINING_WORK new-6; owner yes with conditions,
// inbox 031, mockup 83). One page with three tabs:
//
//   Prices     today's official DAM prices (owner-entered, source + date —
//              backend core/official_prices.py); honest line when none.
//   List       farmers' listings (crop / animal / produce) — area only
//              (division + a district from the official list, never an
//              address); "Ask for contact" — numbers appear only after the
//              farmer accepts.
//   Mine       my listings (opt-in: only what I post) + requests in / out.
//
// The livestock FEED CALCULATOR card appears ONLY when the server says a
// complete, dated DLS table is in (feed_guide.available) — never an
// estimate or a placeholder (owner condition). Behind the switch
// farmer_listing. Strings: the bilingual table below.
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../api.dart';
import '../../ds/ds.dart';
import '../../theme.dart';

abstract class FarmSource {
  Future<Map<String, dynamic>> meta();
  Future<List<Map<String, dynamic>>> damPrices();
  Future<List<Map<String, dynamic>>> listings({String division = '', String kind = ''});
  Future<List<Map<String, dynamic>>> mine();
  Future<Map<String, dynamic>> create(Map<String, dynamic> body);
  Future<Map<String, dynamic>> close(int id, String how);
  Future<Map<String, dynamic>> contact(int id, String note);
  Future<Map<String, dynamic>> report(int id);
  Future<Map<String, dynamic>> requests();
  Future<Map<String, dynamic>> act(int requestId, String action);
  Future<Map<String, dynamic>> feed(String animal, String weight, String milk);
}

Map<String, dynamic> fmMap(Object? v) => v is Map ? v.cast<String, dynamic>() : <String, dynamic>{};
List<Map<String, dynamic>> fmList(Object? v) => v is List ? v.map(fmMap).toList() : const [];

class ApiFarmSource implements FarmSource {
  final ApiClient api;
  ApiFarmSource(this.api);
  @override
  Future<Map<String, dynamic>> meta() => api.getJson('/farm/meta');
  @override
  Future<List<Map<String, dynamic>>> damPrices() async =>
      fmList((await api.getJson('/prices/official'))['items']).where((i) => i['source'] == 'DAM').toList();
  @override
  Future<List<Map<String, dynamic>>> listings({String division = '', String kind = ''}) async {
    final q = [if (division.isNotEmpty) 'division=$division', if (kind.isNotEmpty) 'kind=$kind'].join('&');
    return fmList((await api.getJson(q.isEmpty ? '/farm/listings' : '/farm/listings?$q'))['listings']);
  }

  @override
  Future<List<Map<String, dynamic>>> mine() async => fmList((await api.getJson('/farm/listings/mine'))['listings']);
  @override
  Future<Map<String, dynamic>> create(Map<String, dynamic> body) => api.postJson('/farm/listings', body);
  @override
  Future<Map<String, dynamic>> close(int id, String how) => api.postJson('/farm/listings/$id/close', {'how': how});
  @override
  Future<Map<String, dynamic>> contact(int id, String note) =>
      api.postJson('/farm/listings/$id/contact', {'note': note});
  @override
  Future<Map<String, dynamic>> report(int id) => api.postJson('/farm/listings/$id/report');
  @override
  Future<Map<String, dynamic>> requests() => api.getJson('/farm/requests');
  @override
  Future<Map<String, dynamic>> act(int requestId, String action) => api.postJson('/farm/requests/$requestId/$action');
  @override
  Future<Map<String, dynamic>> feed(String animal, String weight, String milk) =>
      api.postJson('/farm/feed', {'animal': animal, 'weight_kg': weight, 'milk_l': milk});
}

bool _bn(BuildContext c) => Localizations.localeOf(c).languageCode == 'bn';

String fmStr(BuildContext c, String key) {
  final p = _fmStrings[key];
  if (p == null) return key;
  return _bn(c) ? p[0] : p[1];
}

const Map<String, List<String>> _fmStrings = {
  'fmTitle': ['\u0995\u09C3\u09B7\u0995\u09C7\u09B0 \u09AC\u09BE\u099C\u09BE\u09B0', "Farmers' market"],
  'fmTabPrices': ['\u09AC\u09BE\u099C\u09BE\u09B0\u09A6\u09B0', 'Prices'],
  'fmTabList': ['\u09A4\u09BE\u09B2\u09BF\u0995\u09BE', 'List'],
  'fmTabMine': ['\u0986\u09AE\u09BE\u09B0', 'Mine'],
  'fmNoDam': ['\u0986\u099C\u0995\u09C7\u09B0 DAM \u09AC\u09BE\u099C\u09BE\u09B0\u09A6\u09B0 \u098F\u0996\u09A8\u09CB \u09AC\u09B8\u09BE\u09A8\u09CB \u09B9\u09AF\u09BC\u09A8\u09BF।', "Today's DAM prices are not in yet."],
  'fmPriceSource': ['\u09B8\u09C2\u09A4\u09CD\u09B0: {s}, {d}', 'Source: {s}, {d}'],
  'fmStale': ['\u09AA\u09C1\u09B0\u09CB\u09A8\u09CB \u09A6\u09B0', 'Old price'],
  'fmEmptyList': ['\u098F\u0996\u09A8 \u0995\u09CB\u09A8\u09CB \u09AC\u09BF\u099C\u09CD\u099E\u09BE\u09AA\u09A8 \u09A8\u09C7\u0987।', 'No listings right now.'],
  'fmAsk': ['\u09AF\u09CB\u0997\u09BE\u09AF\u09CB\u0997\u09C7\u09B0 \u0985\u09A8\u09C1\u09B0\u09CB\u09A7', 'Ask for contact'],
  'fmAskTitle': ['\u0995\u09C3\u09B7\u0995\u0995\u09C7 \u0985\u09A8\u09C1\u09B0\u09CB\u09A7 \u09AA\u09BE\u09A0\u09BE\u09AC\u09C7\u09A8?', 'Send the farmer a request?'],
  'fmAskBody': ['\u0995\u09C3\u09B7\u0995 \u09B0\u09BE\u099C\u09BF \u09B9\u09B2\u09C7 \u09A4\u09AC\u09C7\u0987 \u0986\u09AA\u09A8\u09BE\u09B0\u09BE \u098F\u0995\u09C7 \u0985\u09AA\u09B0\u09C7\u09B0 \u09AB\u09CB\u09A8 \u09A8\u09AE\u09CD\u09AC\u09B0 \u09A6\u09C7\u0996\u09AC\u09C7\u09A8। \u09AB\u09CB\u09A8 \u09A8\u09AE\u09CD\u09AC\u09B0 \u09AC\u09BE \u0985\u0997\u09CD\u09B0\u09BF\u09AE \u099F\u09BE\u0995\u09BE\u09B0 \u0995\u09A5\u09BE \u09B2\u09BF\u0996\u09AC\u09C7\u09A8 \u09A8\u09BE।', 'You see each other\'s phone number only if the farmer accepts. Do not write a phone number or ask for an advance.'],
  'fmNote': ['\u099B\u09CB\u099F \u09A8\u09CB\u099F (\u0990\u099A\u09CD\u099B\u09BF\u0995)', 'Short note (optional)'],
  'fmSend': ['\u09AA\u09BE\u09A0\u09BE\u09A8', 'Send'],
  'fmCancel': ['\u09AC\u09BE\u09A4\u09BF\u09B2', 'Cancel'],
  'fmSent': ['\u0985\u09A8\u09C1\u09B0\u09CB\u09A7 \u09AA\u09BE\u09A0\u09BE\u09A8\u09CB \u09B9\u09AF\u09BC\u09C7\u099B\u09C7।', 'Request sent.'],
  'fmReport': ['\u09B0\u09BF\u09AA\u09CB\u09B0\u09CD\u099F', 'Report'],
  'fmReported': ['\u09A7\u09A8\u09CD\u09AF\u09AC\u09BE\u09A6 — \u09B0\u09BF\u09AA\u09CB\u09B0\u09CD\u099F \u09AA\u09C7\u09AF\u09BC\u09C7\u099B\u09BF।', 'Thanks — report received.'],
  'fmAreaOnly': ['\u09B6\u09C1\u09A7\u09C1 \u098F\u09B2\u09BE\u0995\u09BE \u09A6\u09C7\u0996\u09BE\u09A8\u09CB \u09B9\u09AF\u09BC — \u0995\u0996\u09A8\u09CB \u09A0\u09BF\u0995\u09BE\u09A8\u09BE \u09A8\u09AF\u09BC। \u09A8\u09AE\u09CD\u09AC\u09B0 \u09B6\u09C1\u09A7\u09C1 \u0995\u09C3\u09B7\u0995 \u09B0\u09BE\u099C\u09BF \u09B9\u09B2\u09C7।', 'Only the area is shown — never an address. Numbers only if the farmer accepts.'],
  'fmPost': ['\u09AC\u09BF\u0995\u09CD\u09B0\u09BF\u09B0 \u09AC\u09BF\u099C\u09CD\u099E\u09BE\u09AA\u09A8 \u09A6\u09BF\u09A8', 'Post a listing'],
  'fmKind_crop': ['\u09AB\u09B8\u09B2', 'Crop'],
  'fmKind_animal': ['\u09AA\u09B6\u09C1', 'Animal'],
  'fmKind_produce': ['\u09AA\u09A3\u09CD\u09AF', 'Produce'],
  'fmWhat': ['\u0995\u09C0 \u09AC\u09BF\u0995\u09CD\u09B0\u09BF \u0995\u09B0\u09AC\u09C7\u09A8', 'What are you selling'],
  'fmQty': ['\u09AA\u09B0\u09BF\u09AE\u09BE\u09A3 (\u09AF\u09C7\u09AE\u09A8 \u09EB \u09AE\u09A3, \u09E7\u099F\u09BF)', 'Quantity (e.g. 5 maund, 1)'],
  'fmPrice': ['\u09A6\u09BE\u09AE (\u099F\u09BE\u0995\u09BE, \u09E6 = \u0986\u09B2\u09CB\u099A\u09A8\u09BE \u09B8\u09BE\u09AA\u09C7\u0995\u09CD\u09B7\u09C7)', 'Price (taka, 0 = ask)'],
  'fmDivision': ['\u09AC\u09BF\u09AD\u09BE\u0997', 'Division'],
  'fmDistrict': ['\u099C\u09C7\u09B2\u09BE', 'District'],
  'fmPublish': ['\u09AA\u09CD\u09B0\u0995\u09BE\u09B6 \u0995\u09B0\u09C1\u09A8', 'Publish'],
  'fmSold': ['\u09AC\u09BF\u0995\u09CD\u09B0\u09BF \u09B9\u09AF\u09BC\u09C7\u099B\u09C7', 'Sold'],
  'fmRemove': ['\u09B8\u09B0\u09BE\u09A8', 'Remove'],
  'fmIncoming': ['\u0986\u09AE\u09BE\u09B0 \u0995\u09BE\u099B\u09C7 \u0985\u09A8\u09C1\u09B0\u09CB\u09A7', 'Requests to me'],
  'fmOutgoing': ['\u0986\u09AE\u09BE\u09B0 \u09AA\u09BE\u09A0\u09BE\u09A8\u09CB \u0985\u09A8\u09C1\u09B0\u09CB\u09A7', 'Requests I sent'],
  'fmAccept': ['\u09B0\u09BE\u099C\u09BF', 'Accept'],
  'fmDecline': ['\u09A8\u09BE', 'Decline'],
  'fmWithdraw': ['\u09AB\u09BF\u09B0\u09BF\u09AF\u09BC\u09C7 \u09A8\u09BF\u09A8', 'Withdraw'],
  'fmPhone': ['\u09AB\u09CB\u09A8: {p}', 'Phone: {p}'],
  'fmState_pending': ['\u0985\u09AA\u09C7\u0995\u09CD\u09B7\u09BE\u09AF\u09BC', 'Waiting'],
  'fmState_accepted': ['\u09B0\u09BE\u099C\u09BF \u09B9\u09AF\u09BC\u09C7\u099B\u09C7\u09A8', 'Accepted'],
  'fmState_declined': ['\u09B0\u09BE\u099C\u09BF \u09B9\u09A8\u09A8\u09BF', 'Declined'],
  'fmState_withdrawn': ['\u09AB\u09BF\u09B0\u09BF\u09AF\u09BC\u09C7 \u09A8\u09C7\u0993\u09AF\u09BC\u09BE', 'Withdrawn'],
  'fmFeedTitle': ['\u0997\u09AC\u09BE\u09A6\u09BF\u09AA\u09B6\u09C1\u09B0 \u0996\u09BE\u09AC\u09BE\u09B0 — \u09A6\u09BF\u09A8\u09C7', 'Livestock feed — per day'],
  'fmAnimal': ['\u09AA\u09B6\u09C1', 'Animal'],
  'fmWeight': ['\u0993\u099C\u09A8 (\u0995\u09C7\u099C\u09BF)', 'Weight (kg)'],
  'fmMilk': ['\u09A6\u09C1\u09A7/\u09A6\u09BF\u09A8 (\u09B2\u09BF\u099F\u09BE\u09B0)', 'Milk/day (litres)'],
  'fmCalc': ['\u09B9\u09BF\u09B8\u09BE\u09AC \u0995\u09B0\u09C1\u09A8', 'Calculate'],
  'fmFeedNote': ['\u098F\u099F\u09BF \u09B8\u09BE\u09A7\u09BE\u09B0\u09A3 \u09B9\u09BF\u09B8\u09BE\u09AC। \u0985\u09B8\u09C1\u09B8\u09CD\u09A5 \u09AC\u09BE \u0997\u09B0\u09CD\u09AD\u09AC\u09A4\u09C0 \u09AA\u09B6\u09C1\u09B0 \u099C\u09A8\u09CD\u09AF \u0989\u09AA\u099C\u09C7\u09B2\u09BE \u09AA\u09CD\u09B0\u09BE\u09A3\u09BF\u09B8\u09AE\u09CD\u09AA\u09A6 \u0995\u09B0\u09CD\u09AE\u0995\u09B0\u09CD\u09A4\u09BE\u09B0 \u09B8\u09BE\u09A5\u09C7 \u0995\u09A5\u09BE \u09AC\u09B2\u09C1\u09A8।', 'A general guide. For a sick or pregnant animal, talk to the upazila livestock officer.'],
  'fmKg': ['{n} \u0995\u09C7\u099C\u09BF', '{n} kg'],
  'fmLoadFail': ['\u09B2\u09CB\u09A1 \u09B9\u09AF\u09BC\u09A8\u09BF — \u0986\u09AC\u09BE\u09B0 \u099A\u09C7\u09B7\u09CD\u099F\u09BE \u0995\u09B0\u09C1\u09A8।', 'Could not load — try again.'],
  'fmRetry': ['\u0986\u09AC\u09BE\u09B0 \u099A\u09C7\u09B7\u09CD\u099F\u09BE', 'Try again'],
  'fmErrGeneric': ['\u098F\u0996\u09A8 \u0995\u09B0\u09BE \u0997\u09C7\u09B2 \u09A8\u09BE — \u0986\u09AC\u09BE\u09B0 \u099A\u09C7\u09B7\u09CD\u099F\u09BE \u0995\u09B0\u09C1\u09A8।', 'Could not do that now — please try again.'],
  'div_dhaka': ['\u09A2\u09BE\u0995\u09BE', 'Dhaka'],
  'div_chattogram': ['\u099A\u099F\u09CD\u099F\u0997\u09CD\u09B0\u09BE\u09AE', 'Chattogram'],
  'div_rajshahi': ['\u09B0\u09BE\u099C\u09B6\u09BE\u09B9\u09C0', 'Rajshahi'],
  'div_khulna': ['\u0996\u09C1\u09B2\u09A8\u09BE', 'Khulna'],
  'div_barishal': ['\u09AC\u09B0\u09BF\u09B6\u09BE\u09B2', 'Barishal'],
  'div_sylhet': ['\u09B8\u09BF\u09B2\u09C7\u099F', 'Sylhet'],
  'div_rangpur': ['\u09B0\u0982\u09AA\u09C1\u09B0', 'Rangpur'],
  'div_mymensingh': ['\u09AE\u09AF\u09BC\u09AE\u09A8\u09B8\u09BF\u0982\u09B9', 'Mymensingh'],
};

String _fill(String s, Map<String, String> v) {
  var out = s;
  v.forEach((k, x) => out = out.replaceAll('{$k}', x));
  return out;
}

String _digits(BuildContext c, String s) =>
    _bn(c) ? String.fromCharCodes(s.runes.map((r) => r >= 0x30 && r <= 0x39 ? 0x09E6 + r - 0x30 : r)) : s;

String _err(BuildContext c, Object e) {
  if (e is ApiException) {
    final d = e.body?['detail'];
    if (d is String && d.isNotEmpty) return d;
  }
  return fmStr(c, 'fmErrGeneric');
}

Widget _note(BuildContext c, IconData icon, String text, {Key? key, bool warn = false}) {
  final a = AssistoTokens.of(c);
  final (bg, ink) = warn ? (a.warningContainer, a.onWarningContainer) : (a.infoContainer, a.onInfoContainer);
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

class FarmerMarketScreen extends StatefulWidget {
  final FarmSource source;
  const FarmerMarketScreen({super.key, required this.source});

  @override
  State<FarmerMarketScreen> createState() => _FarmerMarketScreenState();
}

class _FarmerMarketScreenState extends State<FarmerMarketScreen> {
  Map<String, dynamic>? _meta;
  List<Map<String, dynamic>> _dam = const [], _list = const [], _mine = const [];
  Map<String, dynamic> _req = const {};
  bool _failed = false, _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _failed = false;
    });
    try {
      _meta = await widget.source.meta();
      _list = await widget.source.listings();
      _mine = await widget.source.mine();
      _req = await widget.source.requests();
      try {
        _dam = await widget.source.damPrices();
      } catch (_) {
        _dam = const [];
      }
    } catch (_) {
      _failed = true;
    }
    if (mounted) setState(() => _loading = false);
  }

  bool get _feedOn => fmMap(_meta?['feed_guide'])['available'] == true;

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 3,
      child: Scaffold(
        appBar: AppBar(
          title: Text(fmStr(context, 'fmTitle')),
          bottom: TabBar(tabs: [
            Tab(key: const ValueKey('fm-tab-prices'), text: fmStr(context, 'fmTabPrices')),
            Tab(key: const ValueKey('fm-tab-list'), text: fmStr(context, 'fmTabList')),
            Tab(key: const ValueKey('fm-tab-mine'), text: fmStr(context, 'fmTabMine')),
          ]),
        ),
        body: _loading
            ? const Center(child: CircularProgressIndicator())
            : _failed
                ? ListView(padding: const EdgeInsets.all(Gap.lg), children: [
                    _note(context, Icons.cloud_off_rounded, fmStr(context, 'fmLoadFail'), warn: true),
                    const SizedBox(height: Gap.md),
                    DsButton.secondary(label: fmStr(context, 'fmRetry'), onPressed: _load),
                  ])
                : TabBarView(children: [_prices(context), _listings(context), _mineTab(context)]),
      ),
    );
  }

  // ---------------------------------------------------------------- prices
  Widget _prices(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 96), children: [
      if (_feedOn) ...[
        FeedCalculatorCard(source: widget.source, guide: fmMap(_meta?['feed_guide'])),
        const SizedBox(height: Gap.md),
      ],
      if (_dam.isEmpty)
        _note(context, Icons.info_outline_rounded, fmStr(context, 'fmNoDam'), key: const ValueKey('fm-no-dam'))
      else
        for (final p in _dam)
          DsCard(
            padding: const EdgeInsets.all(Gap.md),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                Expanded(
                    child: Text('${p['name'] ?? ''}${'${p['unit'] ?? ''}'.isEmpty ? '' : ' (${p['unit']})'}',
                        style: AType.titleSmall.copyWith(fontWeight: FontWeight.w700))),
                Text(_digits(context, '\u09F3${p['min']}${p['max'] != null && p['max'] != p['min'] ? '–${p['max']}' : ''}'),
                    style: AType.titleSmall),
              ]),
              const SizedBox(height: Gap.xs),
              Text(
                  _fill(fmStr(context, 'fmPriceSource'),
                          {'s': '${p['source'] ?? 'DAM'}', 'd': _digits(context, '${p['date'] ?? ''}')}) +
                      (p['stale'] == true ? ' · ${fmStr(context, 'fmStale')}' : ''),
                  style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
            ]),
          ),
    ]);
  }

  // -------------------------------------------------------------- listings
  String _area(Map<String, dynamic> l) {
    final d = '${l['district_name'] ?? ''}';
    final v = fmStr(context, 'div_${l['division']}');
    return d.isEmpty ? v : '$d, $v';
  }

  Widget _listingCard(BuildContext context, Map<String, dynamic> l, {List<Widget> actions = const []}) =>
      Padding(
        padding: const EdgeInsets.only(bottom: Gap.md),
        child: DsCard(
          key: ValueKey('fm-listing-${l['id']}'),
          padding: const EdgeInsets.all(Gap.md),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(fmStr(context, 'fmKind_${l['kind']}'),
                style: AType.labelMedium.copyWith(color: Theme.of(context).colorScheme.ds.muted)),
            Text('${l['title'] ?? ''}', style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700)),
            if ('${l['qty_text'] ?? ''}'.isNotEmpty) Text('${l['qty_text']}', style: AType.bodyMedium),
            Text('${l['price_text'] ?? ''}', style: AType.bodyMedium),
            Text(_area(l), key: ValueKey('fm-area-${l['id']}'), style: AType.bodySmall),
            if (actions.isNotEmpty) Wrap(spacing: Gap.sm, children: actions),
          ]),
        ),
      );

  Future<void> _ask(Map<String, dynamic> l) async {
    // the dialog owns its text field (disposed with the dialog, after its
    // exit animation); null = cancelled
    final text = await showDialog<String>(context: context, builder: (_) => const _AskDialog());
    if (text == null || !mounted) return;
    try {
      await widget.source.contact((l['id'] as num).toInt(), text);
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(fmStr(context, 'fmSent'))));
      _req = await widget.source.requests();
      if (mounted) setState(() {});
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(_err(context, e))));
    }
  }

  Widget _listings(BuildContext context) => RefreshIndicator(
        onRefresh: _load,
        child: ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 96), children: [
          _note(context, Icons.shield_rounded, fmStr(context, 'fmAreaOnly'), key: const ValueKey('fm-area-only')),
          const SizedBox(height: Gap.md),
          if (_list.where((l) => l['mine'] != true).isEmpty)
            _note(context, Icons.inbox_rounded, fmStr(context, 'fmEmptyList'))
          else
            for (final l in _list.where((l) => l['mine'] != true))
              _listingCard(context, l, actions: [
                FilledButton.tonal(
                    key: ValueKey('fm-ask-${l['id']}'), onPressed: () => _ask(l), child: Text(fmStr(context, 'fmAsk'))),
                TextButton(
                    key: ValueKey('fm-report-${l['id']}'),
                    onPressed: () async {
                      try {
                        await widget.source.report((l['id'] as num).toInt());
                        if (context.mounted) {
                          ScaffoldMessenger.of(context)
                              .showSnackBar(SnackBar(content: Text(fmStr(context, 'fmReported'))));
                        }
                      } catch (e) {
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(_err(context, e))));
                        }
                      }
                    },
                    child: Text(fmStr(context, 'fmReport'))),
              ]),
        ]),
      );

  // ------------------------------------------------------------------- mine
  Widget _mineTab(BuildContext context) {
    final inc = fmList(_req['incoming']);
    final out = fmList(_req['outgoing']);
    return ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 120), children: [
      DsButton(
          key: const ValueKey('fm-post'),
          label: fmStr(context, 'fmPost'),
          icon: Icons.add_rounded,
          expand: true,
          onPressed: () async {
            final ok = await Navigator.push<bool>(context,
                MaterialPageRoute(builder: (_) => PostFarmListingScreen(source: widget.source, meta: _meta ?? const {})));
            if (ok == true) _load();
          }),
      const SizedBox(height: Gap.md),
      for (final l in _mine)
        _listingCard(context, l, actions: [
          if (l['state'] == 'live') ...[
            TextButton(
                key: ValueKey('fm-sold-${l['id']}'),
                onPressed: () => _close(l, 'sold'),
                child: Text(fmStr(context, 'fmSold'))),
            TextButton(
                onPressed: () => _close(l, 'removed'),
                child: Text(fmStr(context, 'fmRemove'))),
          ],
        ]),
      if (inc.isNotEmpty) ...[
        Text(fmStr(context, 'fmIncoming'), style: AType.titleSmall.copyWith(fontWeight: FontWeight.w700)),
        const SizedBox(height: Gap.xs),
        for (final r in inc) _reqTile(context, r, incoming: true),
        const SizedBox(height: Gap.md),
      ],
      if (out.isNotEmpty) ...[
        Text(fmStr(context, 'fmOutgoing'), style: AType.titleSmall.copyWith(fontWeight: FontWeight.w700)),
        const SizedBox(height: Gap.xs),
        for (final r in out) _reqTile(context, r, incoming: false),
      ],
    ]);
  }

  Future<void> _close(Map<String, dynamic> l, String how) async {
    try {
      await widget.source.close((l['id'] as num).toInt(), how);
      await _load();
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(_err(context, e))));
    }
  }

  Widget _reqTile(BuildContext context, Map<String, dynamic> r, {required bool incoming}) {
    final st = '${r['state'] ?? 'pending'}';
    final phone = '${r['phone'] ?? ''}';
    Future<void> act(String a) async {
      try {
        await widget.source.act((r['id'] as num).toInt(), a);
        _req = await widget.source.requests();
        if (mounted) setState(() {});
      } catch (e) {
        if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(_err(context, e))));
      }
    }

    return DsCard(
      key: ValueKey('fm-req-${r['id']}'),
      padding: const EdgeInsets.all(Gap.md),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text('${fmMap(r['listing'])['title'] ?? ''}', style: AType.titleSmall.copyWith(fontWeight: FontWeight.w700)),
        Text('${r['name'] ?? ''} · ${fmStr(context, 'fmState_$st')}', style: AType.bodyMedium),
        if (incoming && '${r['note'] ?? ''}'.isNotEmpty) Text('${r['note']}', style: AType.bodySmall),
        if (st == 'accepted' && phone.isNotEmpty)
          SelectableText(_fill(fmStr(context, 'fmPhone'), {'p': phone}),
              key: ValueKey('fm-phone-${r['id']}'), style: AType.titleSmall),
        if (st == 'pending')
          Wrap(spacing: Gap.sm, children: [
            if (incoming) ...[
              FilledButton.tonal(
                  key: ValueKey('fm-accept-${r['id']}'), onPressed: () => act('accept'), child: Text(fmStr(context, 'fmAccept'))),
              TextButton(onPressed: () => act('decline'), child: Text(fmStr(context, 'fmDecline'))),
            ] else
              TextButton(onPressed: () => act('withdraw'), child: Text(fmStr(context, 'fmWithdraw'))),
          ]),
      ]),
    );
  }
}

class PostFarmListingScreen extends StatefulWidget {
  final FarmSource source;
  final Map<String, dynamic> meta;
  const PostFarmListingScreen({super.key, required this.source, required this.meta});

  @override
  State<PostFarmListingScreen> createState() => _PostFarmListingScreenState();
}

class _PostFarmListingScreenState extends State<PostFarmListingScreen> {
  String _kind = 'animal', _div = 'dhaka', _district = '';
  final _title = TextEditingController(), _qty = TextEditingController(), _price = TextEditingController();
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    for (final c in [_title, _qty, _price]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _publish() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await widget.source.create({
        'kind': _kind,
        'title': _title.text.trim(),
        'qty_text': _qty.text.trim(),
        'price_taka': _price.text.trim().isEmpty ? '0' : _price.text.trim(),
        'division': _div,
        'district': _district,
      });
      if (mounted) Navigator.pop(context, true);
      return;
    } catch (e) {
      if (mounted) _error = _err(context, e);
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final districts = fmList(widget.meta['districts']);
    final divisions = [for (final d in (widget.meta['divisions'] as List? ?? const [])) '$d'];
    return Scaffold(
      appBar: AppBar(title: Text(fmStr(context, 'fmPost'))),
      body: ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 120), children: [
        Wrap(spacing: Gap.sm, children: [
          for (final k in ['animal', 'crop', 'produce'])
            ChoiceChip(
                key: ValueKey('fm-kind-$k'),
                label: Text(fmStr(context, 'fmKind_$k')),
                selected: _kind == k,
                onSelected: (_) => setState(() => _kind = k)),
        ]),
        const SizedBox(height: Gap.md),
        TextField(
            key: const ValueKey('fm-title'),
            controller: _title,
            inputFormatters: [LengthLimitingTextInputFormatter(80)],
            decoration: InputDecoration(labelText: fmStr(context, 'fmWhat'))),
        const SizedBox(height: Gap.md),
        TextField(
            key: const ValueKey('fm-qty'),
            controller: _qty,
            inputFormatters: [LengthLimitingTextInputFormatter(40)],
            decoration: InputDecoration(labelText: fmStr(context, 'fmQty'))),
        const SizedBox(height: Gap.md),
        TextField(
            key: const ValueKey('fm-price'),
            controller: _price,
            keyboardType: TextInputType.number,
            inputFormatters: [LengthLimitingTextInputFormatter(9)],
            decoration: InputDecoration(labelText: fmStr(context, 'fmPrice'))),
        const SizedBox(height: Gap.md),
        DropdownButtonFormField<String>(
          key: const ValueKey('fm-division'),
          initialValue: divisions.contains(_div) ? _div : null,
          isExpanded: true,
          decoration: InputDecoration(labelText: fmStr(context, 'fmDivision')),
          items: [for (final d in divisions) DropdownMenuItem(value: d, child: Text(fmStr(context, 'div_$d')))],
          onChanged: (v) => setState(() => _div = v ?? _div),
        ),
        const SizedBox(height: Gap.md),
        DropdownButtonFormField<String>(
          key: const ValueKey('fm-district'),
          initialValue: _district.isEmpty ? null : _district,
          isExpanded: true,
          decoration: InputDecoration(labelText: fmStr(context, 'fmDistrict')),
          items: [
            for (final d in districts)
              DropdownMenuItem(value: '${d['code']}', child: Text('${d['name']}', overflow: TextOverflow.ellipsis)),
          ],
          onChanged: (v) => setState(() => _district = v ?? ''),
        ),
        const SizedBox(height: Gap.md),
        if (_error != null) ...[
          _note(context, Icons.error_outline_rounded, _error!, warn: true, key: const ValueKey('fm-error')),
          const SizedBox(height: Gap.md),
        ],
        _note(context, Icons.shield_rounded, fmStr(context, 'fmAreaOnly')),
      ]),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.md),
          child: DsButton(
              key: const ValueKey('fm-publish'),
              label: fmStr(context, 'fmPublish'),
              busy: _busy,
              expand: true,
              onPressed: _busy ? null : _publish),
        ),
      ),
    );
  }
}

/// Shown ONLY when the server has a complete, dated DLS table.
class FeedCalculatorCard extends StatefulWidget {
  final FarmSource source;
  final Map<String, dynamic> guide;
  const FeedCalculatorCard({super.key, required this.source, required this.guide});

  @override
  State<FeedCalculatorCard> createState() => _FeedCalculatorCardState();
}

class _FeedCalculatorCardState extends State<FeedCalculatorCard> {
  final _w = TextEditingController(), _m = TextEditingController();
  late String _animal = fmList(widget.guide['animals']).isEmpty
      ? ''
      : '${fmList(widget.guide['animals']).first['key']}';
  Map<String, dynamic>? _res;
  String? _error;

  @override
  void dispose() {
    _w.dispose();
    _m.dispose();
    super.dispose();
  }

  Future<void> _calc() async {
    try {
      _res = await widget.source.feed(_animal, _w.text.trim(), _m.text.trim());
      _error = null;
    } catch (e) {
      _res = null;
      _error = _err(context, e);
    }
    if (mounted) setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    final animals = fmList(widget.guide['animals']);
    final scheme = Theme.of(context).colorScheme;
    return DsCard(
      key: const ValueKey('fm-feed-card'),
      padding: const EdgeInsets.all(Gap.md),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(fmStr(context, 'fmFeedTitle'), style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700)),
        const SizedBox(height: Gap.sm),
        Wrap(spacing: Gap.sm, children: [
          for (final a in animals)
            ChoiceChip(
                label: Text('${a['label']}'),
                selected: _animal == a['key'],
                onSelected: (_) => setState(() => _animal = '${a['key']}')),
        ]),
        const SizedBox(height: Gap.sm),
        TextField(
            key: const ValueKey('fm-weight'),
            controller: _w,
            keyboardType: TextInputType.number,
            decoration: InputDecoration(labelText: fmStr(context, 'fmWeight'))),
        const SizedBox(height: Gap.sm),
        TextField(
            key: const ValueKey('fm-milk'),
            controller: _m,
            keyboardType: TextInputType.number,
            decoration: InputDecoration(labelText: fmStr(context, 'fmMilk'))),
        const SizedBox(height: Gap.sm),
        DsButton.secondary(key: const ValueKey('fm-calc'), label: fmStr(context, 'fmCalc'), onPressed: _calc),
        if (_error != null) Text(_error!, style: AType.bodySmall.copyWith(color: scheme.error)),
        if (_res != null) ...[
          const SizedBox(height: Gap.sm),
          for (final it in fmList(_res!['items']))
            Text('${it['label']}: ${_fill(fmStr(context, 'fmKg'), {'n': _digits(context, '${it['kg']}')})}',
                style: AType.bodyMedium),
          Text(
              _fill(fmStr(context, 'fmPriceSource'),
                  {'s': '${_res!['source'] ?? ''}', 'd': _digits(context, '${_res!['date'] ?? ''}')}),
              key: const ValueKey('fm-feed-source'),
              style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
        ],
        const SizedBox(height: Gap.sm),
        Text(fmStr(context, 'fmFeedNote'), style: AType.bodySmall),
      ]),
    );
  }
}

class _AskDialog extends StatefulWidget {
  const _AskDialog();

  @override
  State<_AskDialog> createState() => _AskDialogState();
}

class _AskDialogState extends State<_AskDialog> {
  final _note = TextEditingController();

  @override
  void dispose() {
    _note.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
        scrollable: true,
        title: Text(fmStr(context, 'fmAskTitle')),
        content: Column(mainAxisSize: MainAxisSize.min, children: [
          Text(fmStr(context, 'fmAskBody')),
          const SizedBox(height: Gap.sm),
          TextField(
              key: const ValueKey('fm-note'),
              controller: _note,
              inputFormatters: [LengthLimitingTextInputFormatter(200)],
              decoration: InputDecoration(labelText: fmStr(context, 'fmNote'))),
        ]),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: Text(fmStr(context, 'fmCancel'))),
          FilledButton(
              key: const ValueKey('fm-send'),
              onPressed: () => Navigator.pop(context, _note.text.trim()),
              child: Text(fmStr(context, 'fmSend'))),
        ],
      );
}
