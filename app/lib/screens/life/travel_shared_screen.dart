import 'dart:async';

import 'package:flutter/material.dart';
import 'package:intl/intl.dart' show DateFormat;
import 'package:provider/provider.dart';

import '../../api.dart';
import '../../ds/ds.dart';
import '../../l10n/app_localizations.dart';
import '../../messaging/presence_label.dart' show dayPeriod;
import '../../state.dart';
import '../../theme.dart';
import '../../widgets/app_sheet.dart';
import '../../widgets/cv_empty.dart' show pickCirclePerson;
import '../../widgets/finance_common.dart' show normalizeDigits;
import '../../widgets/ladder_common.dart' show taka;
import '../../widgets/local_counter.dart' show localCounter;
import '../../widgets/local_digits.dart';

/// mock-01 (owner mockup 01_travel_shared, row 41): a trip plan several
/// people edit TOGETHER (server: core/travel_shared.py). Every change shows
/// who made it; a change someone else made shows once as a banner with Undo /
/// OK; the cost split is integer poisha on the server. Only the people the
/// creator adds (from My Circle) can see or change it.
extension TravelSharedApi on ApiClient {
  Future<Map<String, dynamic>> travelSharedList() => getJson('/travel/shared');

  /// {title, start?, end?, source_trip_id?, items?: [{day, time, title, kind}]}
  Future<Map<String, dynamic>> travelSharedCreate(Map<String, dynamic> body) =>
      postJson('/travel/shared', body);

  Future<Map<String, dynamic>> travelShared(int id) => getJson('/travel/shared/$id');

  Future<Map<String, dynamic>> travelSharedAddPerson(int id, int circleMemberId) =>
      postJson('/travel/shared/$id/members', {'circle_member_id': circleMemberId});

  Future<Map<String, dynamic>> travelSharedAddItem(int id, Map<String, dynamic> body) =>
      postJson('/travel/shared/$id/items', body);

  /// body carries the `version` the phone saw (a stale edit is 409).
  Future<Map<String, dynamic>> travelSharedEditItem(int id, int itemId, Map<String, dynamic> body) =>
      postJson('/travel/shared/$id/items/$itemId', body);

  Future<Map<String, dynamic>> travelSharedDeleteItem(int id, int itemId, int version) =>
      postJson('/travel/shared/$id/items/$itemId/delete', {'version': version});

  /// {label, amount (taka), paid_by (user id)}
  Future<Map<String, dynamic>> travelSharedAddCost(int id, Map<String, dynamic> body) =>
      postJson('/travel/shared/$id/costs', body);

  /// what: undo | seen
  Future<Map<String, dynamic>> travelSharedChange(int id, int changeId, String what) =>
      postJson('/travel/shared/$id/changes/$changeId/$what');
}

const kSharedKinds = ['bus', 'train', 'launch', 'air', 'car', 'hotel', 'food', 'beach', 'place', 'other'];
const _transport = ['bus', 'train', 'launch', 'air', 'car'];

String sharedKindLabel(AppLocalizations t, String k) => switch (k) {
      'bus' => t.mtsKindBus,
      'train' => t.mtsKindTrain,
      'launch' => t.mtsKindLaunch,
      'air' => t.mtsKindAir,
      'car' => t.mtsKindCar,
      'hotel' => t.mtsKindHotel,
      'food' => t.mtsKindFood,
      'beach' => t.mtsKindBeach,
      'place' => t.mtsKindPlace,
      _ => t.mtsKindOther,
    };

(IconData, Color) sharedKindLook(BuildContext context, String k) {
  final ds = DsTokens.of(context);
  return switch (k) {
    'bus' => (Icons.directions_bus_rounded, ds.primaryInk),
    'train' => (Icons.train_rounded, ds.primaryInk),
    'launch' => (Icons.directions_boat_rounded, Brand.info),
    'air' => (Icons.flight_rounded, Brand.info),
    'car' => (Icons.directions_car_rounded, ds.primaryInk),
    'hotel' => (Icons.hotel_rounded, Brand.purple),
    'food' => (Icons.restaurant_rounded, Brand.warning),
    'beach' => (Icons.beach_access_rounded, ds.successInk),
    'place' => (Icons.place_rounded, ds.successInk),
    _ => (Icons.event_note_rounded, ds.muted),
  };
}

/// "7:30" (English) / Bangla: day period + 12-hour clock in Bangla digits.
String sharedClock(BuildContext context, String hm) {
  final p = hm.split(':');
  final h = p.isNotEmpty ? int.tryParse(p[0]) : null;
  if (h == null || p.length < 2) return '';
  final bn = Localizations.localeOf(context).languageCode == 'bn';
  if (!bn) return '$h:${p[1]}';
  final t = AppLocalizations.of(context);
  final h12 = h % 12 == 0 ? 12 : h % 12;
  return '${dayPeriod(t, h)} ${toLocalDigits('$h12:${p[1]}', true)}';
}

DateTime? _d(Object? iso) => iso == null ? null : DateTime.tryParse('$iso');

/// "26 Dec" (Bangla month name + digits in Bangla).
String sharedDate(BuildContext context, DateTime d) {
  final bn = Localizations.localeOf(context).languageCode == 'bn';
  return DateFormat(bn ? 'd MMMM' : 'd MMM', bn ? 'bn' : 'en').format(d);
}

/// "26–28 Dec · 3 days · bus + hotel".
String sharedSummary(BuildContext context, Map<String, dynamic> v) {
  final t = AppLocalizations.of(context);
  final bn = Localizations.localeOf(context).languageCode == 'bn';
  final a = _d(v['start']), b = _d(v['end']);
  final parts = <String>[];
  if (a != null && b != null) {
    parts.add(a.month == b.month && a.year == b.year
        ? '${toLocalDigits('${a.day}', bn)}–${sharedDate(context, b)}'
        : '${sharedDate(context, a)} – ${sharedDate(context, b)}');
  } else if (a != null) {
    parts.add(sharedDate(context, a));
  }
  final days = (v['days'] as num?)?.toInt() ?? 0;
  if (days > 0) parts.add(toLocalDigits(days == 1 ? t.mtsDayOne : t.mtsDays('$days'), bn));
  final kinds = [for (final i in (v['items'] as List? ?? const [])) '${(i as Map)['kind']}'];
  final how = <String>[
    for (final k in _transport)
      if (kinds.contains(k)) k,
    if (kinds.contains('hotel')) 'hotel',
  ].map((k) => bn ? sharedKindLabel(t, k) : sharedKindLabel(t, k).toLowerCase());
  if (how.isNotEmpty) parts.add(how.join(' + '));
  return parts.join(' · ');
}

/// The words of one change: "Sakib changed: hotel check-out 11:00 → 12:00".
String sharedChangeText(BuildContext context, Map<String, dynamic> c) {
  final t = AppLocalizations.of(context);
  final actor = c['actor'] is Map ? c['actor'] as Map : const {};
  final name = actor['me'] == true ? t.mtsMe : '${actor['name'] ?? ''}';
  final b = Map<String, dynamic>.from(c['before'] as Map? ?? const {});
  final a = Map<String, dynamic>.from(c['after'] as Map? ?? const {});
  String line(Map<String, dynamic> m) {
    final tm = sharedClock(context, '${m['time'] ?? ''}');
    final title = '${m['title'] ?? ''}';
    return tm.isEmpty ? title : '$tm — $title';
  }

  String cost(Map<String, dynamic> m) =>
      '${m['label'] ?? ''} ${taka(context, (m['amount'] as num?)?.toInt() ?? 0)}';
  final action = '${c['action']}';
  if (c['target'] == 'cost') {
    if (action == 'undo') return t.mtsUndid(name, cost(b.isEmpty ? a : b));
    return action == 'delete' ? t.mtsCostRemoved(name, cost(b)) : t.mtsCostAdded(name, cost(a));
  }
  switch (action) {
    case 'add':
      return t.mtsAdded(name, line(a));
    case 'delete':
      return t.mtsRemoved(name, line(b));
    case 'undo':
      return t.mtsUndid(name, '${a['title'] ?? b['title'] ?? ''}');
  }
  // edit: say exactly what moved
  final what = <String>[];
  final title = '${a['title'] ?? ''}';
  if ('${b['title']}' != title) {
    what.add('${b['title']} → $title');
  } else {
    what.add(title);
  }
  if ('${b['time']}' != '${a['time']}') {
    what.add('${sharedClock(context, '${b['time']}')} → ${sharedClock(context, '${a['time']}')}');
  }
  if ('${b['day']}' != '${a['day']}' && _d(b['day']) != null && _d(a['day']) != null) {
    what.add('${sharedDate(context, _d(b['day'])!)} → ${sharedDate(context, _d(a['day'])!)}');
  }
  if ('${b['kind']}' != '${a['kind']}') {
    what.add(sharedKindLabel(t, '${a['kind']}'));
  }
  return t.mtsChanged(name, what.join(' '));
}

/// First letter cluster (grapheme) of a name ("Rina" -> "R"; a Bangla consonant keeps its vowel sign).
String sharedInitial(String name) {
  final n = name.trim();
  return n.isEmpty ? '?' : n.characters.first.toUpperCase();
}

class SharedTripScreen extends StatefulWidget {
  const SharedTripScreen({super.key, required this.tripId, this.initial});
  final int tripId;

  /// The answer of a create / add-person call (no second load needed).
  final Map<String, dynamic>? initial;

  @override
  State<SharedTripScreen> createState() => _SharedTripScreenState();
}

class _SharedTripScreenState extends State<SharedTripScreen> {
  ApiClient get _api => context.read<AppState>().api;
  Map<String, dynamic>? _v;
  bool _failed = false, _busy = false;

  @override
  void initState() {
    super.initState();
    _v = widget.initial;
    if (_v == null) unawaited(_load());
  }

  Future<void> _load() async {
    setState(() => _failed = false);
    try {
      final r = await _api.travelShared(widget.tripId);
      if (mounted) setState(() => _v = r);
    } catch (_) {
      if (mounted) setState(() => _failed = true);
    }
  }

  /// One server call that answers with the whole plan; a refusal (stale
  /// edit, not allowed) says the server's own words and reloads.
  Future<void> _run(Future<Map<String, dynamic>> Function() call) async {
    if (_busy) return;
    setState(() => _busy = true);
    try {
      final r = await call();
      if (mounted && r['id'] != null) setState(() => _v = r);
    } on ApiException catch (e) {
      _toast(e.message);
      if ((e.status ?? 0) == 409) unawaited(_load());
    } catch (_) {
      if (mounted) _toast(AppLocalizations.of(context).trLoadFailed);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _toast(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context)
      ..clearSnackBars()
      ..showSnackBar(SnackBar(content: Text(msg)));
  }

  Future<void> _addPerson() async {
    final t = AppLocalizations.of(context);
    final row = await pickCirclePerson(context, title: t.mtsAddPerson, subtitle: t.mtsAddPersonSub);
    final id = (row?['circle_id'] as num?)?.toInt();
    if (id == null || !mounted) return;
    await _run(() => _api.travelSharedAddPerson(widget.tripId, id));
  }

  Future<void> _editItem([Map<String, dynamic>? item]) async {
    final v = _v;
    if (v == null) return;
    final r = await showAppSheet<Map<String, dynamic>>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _ItemSheet(trip: v, item: item),
    );
    if (r == null || !mounted) return;
    if (r['_delete'] == true && item != null) {
      await _run(() => _api.travelSharedDeleteItem(
          widget.tripId, (item['id'] as num).toInt(), (item['version'] as num).toInt()));
    } else if (item != null) {
      await _run(() => _api.travelSharedEditItem(widget.tripId, (item['id'] as num).toInt(),
          {...r, 'version': item['version']}));
    } else {
      await _run(() => _api.travelSharedAddItem(widget.tripId, r));
    }
  }

  Future<void> _addCost() async {
    final v = _v;
    if (v == null) return;
    final r = await showAppSheet<Map<String, dynamic>>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _CostSheet(trip: v),
    );
    if (r == null || !mounted) return;
    await _run(() => _api.travelSharedAddCost(widget.tripId, r));
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final v = _v;
    return Scaffold(
      appBar: AppBar(
        title: Text('${v?['title'] ?? ''}'),
        actions: [
          if (v?['creator'] == true)
            IconButton(
              key: const ValueKey('mts_add_person'),
              icon: const Icon(Icons.person_add_alt_1_rounded),
              tooltip: t.mtsAddPerson,
              onPressed: _busy ? null : _addPerson,
            ),
        ],
      ),
      body: v == null
          ? Center(
              child: _failed
                  ? Padding(
                      padding: const EdgeInsets.all(Gap.lg),
                      child: Column(mainAxisSize: MainAxisSize.min, children: [
                        Text(t.trLoadFailed, textAlign: TextAlign.center, style: AType.bodyLarge),
                        const SizedBox(height: Gap.md),
                        DsButton(onPressed: _load, icon: Icons.refresh_rounded, label: t.trRetry),
                      ]),
                    )
                  : const CircularProgressIndicator())
          : RefreshIndicator(onRefresh: _load, child: _body(t, v)),
    );
  }

  Widget _body(AppLocalizations t, Map<String, dynamic> v) {
    final ds = DsTokens.of(context);
    final bn = Localizations.localeOf(context).languageCode == 'bn';
    final members = [for (final m in (v['members'] as List? ?? const [])) Map<String, dynamic>.from(m as Map)];
    final items = [for (final i in (v['items'] as List? ?? const [])) Map<String, dynamic>.from(i as Map)];
    final pending = v['pending'] is Map ? Map<String, dynamic>.from(v['pending'] as Map) : null;
    final start = _d(v['start']);
    final byDay = <String, List<Map<String, dynamic>>>{};
    for (final i in items) {
      byDay.putIfAbsent('${i['day']}', () => []).add(i);
    }
    final days = byDay.keys.toList()..sort();
    final split = Map<String, dynamic>.from(v['split'] as Map? ?? const {});
    final top = split['top'] is Map ? split['top'] as Map : null;
    return ListView(
      key: const ValueKey('mts_list'),
      padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.xxl)),
      children: [
        // ---- who + when
        DsCard(
          key: const ValueKey('mts_people'),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              for (final m in members.take(5))
                Padding(
                  padding: const EdgeInsets.only(right: Gap.xs),
                  child: Semantics(
                    label: '${m['name']}',
                    excludeSemantics: true,
                    child: DsAvatar(
                      size: 40,
                      child: Text(sharedInitial('${m['name']}'),
                          style: AType.titleSmall.copyWith(color: ds.primaryInk, fontWeight: FontWeight.w700)),
                    ),
                  ),
                ),
              const SizedBox(width: Gap.sm),
              Expanded(
                child: Text(toLocalDigits(t.mtsEditing('${members.length}'), bn),
                    key: const ValueKey('mts_editing'), style: AType.bodyLarge.copyWith(color: ds.text)),
              ),
            ]),
            const SizedBox(height: Gap.sm),
            Text(sharedSummary(context, v),
                key: const ValueKey('mts_summary'), style: AType.bodyLarge.copyWith(color: ds.muted)),
          ]),
        ),
        // ---- the newest change someone else made (Undo / OK)
        if (pending != null) ...[
          const SizedBox(height: Gap.md),
          Container(
            key: const ValueKey('mts_pending'),
            padding: const EdgeInsets.all(Gap.lg),
            decoration: BoxDecoration(color: ds.cardAlt, borderRadius: BorderRadius.circular(DsRadius.card)),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Semantics(
                liveRegion: true,
                child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  DsAvatar(
                    size: 36,
                    child: Text(sharedInitial('${(pending['actor'] as Map?)?['name'] ?? ''}'),
                        style: AType.labelLarge.copyWith(color: ds.primaryInk, fontWeight: FontWeight.w700)),
                  ),
                  const SizedBox(width: Gap.md),
                  Expanded(
                    child: Text(toLocalDigits(sharedChangeText(context, pending), bn),
                        key: const ValueKey('mts_pending_text'),
                        style: AType.bodyLarge.copyWith(color: ds.text)),
                  ),
                ]),
              ),
              const SizedBox(height: Gap.md),
              Row(children: [
                if (pending['can_undo'] == true) ...[
                  Expanded(
                    child: DsButton.secondary(
                      buttonKey: const ValueKey('mts_undo'),
                      expand: true,
                      label: t.mtsUndo,
                      onPressed: _busy
                          ? null
                          : () => _run(() => _api.travelSharedChange(
                              widget.tripId, (pending['id'] as num).toInt(), 'undo')),
                    ),
                  ),
                  const SizedBox(width: Gap.md),
                ],
                Expanded(
                  child: DsButton(
                    buttonKey: const ValueKey('mts_ok'),
                    expand: true,
                    label: t.mtsOk,
                    onPressed: _busy
                        ? null
                        : () => _run(() =>
                            _api.travelSharedChange(widget.tripId, (pending['id'] as num).toInt(), 'seen')),
                  ),
                ),
              ]),
            ]),
          ),
        ],
        // ---- the plan, day by day
        if (days.isEmpty) ...[
          const SizedBox(height: Gap.md),
          DsCard(child: Text(t.mtsNothingYet, key: const ValueKey('mts_empty'), style: AType.bodyMedium)),
        ],
        for (var di = 0; di < days.length; di++) ...[
          DsSectionHeader(_dayTitle(t, days[di], start, di)),
          DsSurface(
            padding: const EdgeInsets.symmetric(vertical: Gap.xs),
            child: Column(children: [
              for (var i = 0; i < byDay[days[di]]!.length; i++) ...[
                if (i > 0)
                  Divider(height: 1, indent: Gap.lg, endIndent: Gap.lg, color: ds.border.withValues(alpha: 0.6)),
                _itemRow(t, byDay[days[di]]![i]),
              ],
            ]),
          ),
        ],
        const SizedBox(height: Gap.md),
        DsButton.secondary(
          buttonKey: const ValueKey('mts_add_line'),
          expand: true,
          icon: Icons.add_rounded,
          label: t.mtsAddLine,
          onPressed: _busy ? null : () => _editItem(),
        ),
        // ---- cost split
        DsSectionHeader(t.mtsCostTitle),
        DsCard(
          key: const ValueKey('mts_split'),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Expanded(child: _stat(taka(context, (split['total'] as num?)?.toInt() ?? 0), t.mtsTotal, ds.text)),
            Expanded(child: _stat(taka(context, (split['each'] as num?)?.toInt() ?? 0), t.mtsEach, ds.text)),
            Expanded(
              child: top == null
                  ? _stat(taka(context, 0), t.mtsSettled, ds.successInk)
                  : _stat(taka(context, (top['gets'] as num?)?.toInt() ?? 0),
                      top['me'] == true ? t.mtsYouGet : t.mtsGets('${top['name']}'), ds.successInk),
            ),
          ]),
        ),
        const SizedBox(height: Gap.md),
        DsButton.secondary(
          buttonKey: const ValueKey('mts_add_cost'),
          expand: true,
          icon: Icons.add_card_rounded,
          label: t.mtsAddCost,
          onPressed: _busy ? null : _addCost,
        ),
        const SizedBox(height: Gap.lg),
        Container(
          key: const ValueKey('mts_privacy'),
          padding: const EdgeInsets.all(Gap.lg),
          decoration: BoxDecoration(color: ds.cardAlt, borderRadius: BorderRadius.circular(DsRadius.card)),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Icon(Icons.lock_outline_rounded, color: ds.text),
            const SizedBox(width: Gap.md),
            Expanded(child: Text(t.mtsPrivacy, style: AType.bodyLarge.copyWith(color: ds.text))),
          ]),
        ),
      ],
    );
  }

  String _dayTitle(AppLocalizations t, String iso, DateTime? start, int index) {
    final d = _d(iso);
    final n = d != null && start != null ? d.difference(start).inDays + 1 : index + 1;
    final bn = Localizations.localeOf(context).languageCode == 'bn';
    return toLocalDigits(t.mtsDay('${n < 1 ? index + 1 : n}', d == null ? iso : sharedDate(context, d)), bn);
  }

  Widget _stat(String value, String label, Color color) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          FittedBox(
            fit: BoxFit.scaleDown,
            alignment: AlignmentDirectional.centerStart,
            child: Text(value, style: AType.titleLarge.copyWith(color: color, fontWeight: FontWeight.w800)),
          ),
          Text(label, style: AType.bodyMedium.copyWith(color: DsTokens.of(context).muted)),
        ],
      );

  Widget _itemRow(AppLocalizations t, Map<String, dynamic> i) {
    final ds = DsTokens.of(context);
    final (icon, tint) = sharedKindLook(context, '${i['kind']}');
    final tm = sharedClock(context, '${i['time'] ?? ''}');
    final who = i['added_by'] is Map ? i['added_by'] as Map : const {};
    final by = who['me'] == true ? t.mtsAddedByMe : t.mtsAddedBy('${who['name'] ?? ''}');
    return InkWell(
      key: ValueKey('mts_item_${i['id']}'),
      onTap: _busy ? null : () => _editItem(i),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.md),
        child: Row(children: [
          Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(
              color: tint.withValues(alpha: ds.isDark ? 0.24 : 0.12),
              borderRadius: BorderRadius.circular(DsRadius.card),
            ),
            child: Icon(icon, color: tint, semanticLabel: sharedKindLabel(t, '${i['kind']}')),
          ),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(tm.isEmpty ? '${i['title']}' : '$tm — ${i['title']}',
                  style: AType.titleMedium.copyWith(color: ds.text, fontWeight: FontWeight.w600)),
              Text(by, style: AType.bodyMedium.copyWith(color: ds.muted)),
            ]),
          ),
        ]),
      ),
    );
  }
}

// ---------------------------------------------------------------- sheets
class _ItemSheet extends StatefulWidget {
  const _ItemSheet({required this.trip, this.item});
  final Map<String, dynamic> trip;
  final Map<String, dynamic>? item;

  @override
  State<_ItemSheet> createState() => _ItemSheetState();
}

class _ItemSheetState extends State<_ItemSheet> {
  late final TextEditingController _what =
      TextEditingController(text: '${widget.item?['title'] ?? ''}');
  late final TextEditingController _time =
      TextEditingController(text: '${widget.item?['time'] ?? ''}');
  late String _kind = '${widget.item?['kind'] ?? 'other'}';
  late String? _day = widget.item?['day'] as String? ?? widget.trip['start'] as String?;

  @override
  void dispose() {
    _what.dispose();
    _time.dispose();
    super.dispose();
  }

  List<String> get _days {
    final a = _d(widget.trip['start']), b = _d(widget.trip['end']);
    if (a == null || b == null || b.isBefore(a) || b.difference(a).inDays > 60) {
      return [if (_day != null) _day!];
    }
    return [
      for (var d = a; !d.isAfter(b); d = d.add(const Duration(days: 1)))
        '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}'
    ];
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final days = _days;
    return Padding(
      padding: EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg + MediaQuery.of(context).viewInsets.bottom),
      child: SingleChildScrollView(
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          DsSheetHeader(widget.item == null ? t.mtsAddLine : t.mtsEditLine),
          TextField(
            key: const ValueKey('mts_f_what'),
            controller: _what,
            maxLength: 120,
            buildCounter: localCounter,
            decoration: InputDecoration(labelText: t.mtsFieldWhat),
          ),
          TextField(
            key: const ValueKey('mts_f_time'),
            controller: _time,
            keyboardType: TextInputType.datetime,
            decoration: InputDecoration(labelText: t.mtsFieldTime),
          ),
          if (days.isNotEmpty) ...[
            const SizedBox(height: Gap.md),
            DropdownButtonFormField<String>(
              key: const ValueKey('mts_f_day'),
              initialValue: days.contains(_day) ? _day : days.first,
              isExpanded: true,
              decoration: InputDecoration(labelText: t.mtsFieldDay),
              items: [
                for (var i = 0; i < days.length; i++)
                  DropdownMenuItem(
                      value: days[i],
                      child: Text(toLocalDigits(
                          t.mtsDay('${i + 1}', sharedDate(context, DateTime.parse(days[i]))),
                          Localizations.localeOf(context).languageCode == 'bn'))),
              ],
              onChanged: (v) => setState(() => _day = v),
            ),
          ],
          const SizedBox(height: Gap.md),
          Text(t.mtsFieldKind, style: AType.titleSmall),
          const SizedBox(height: Gap.xs),
          Wrap(spacing: Gap.sm, runSpacing: Gap.xs, children: [
            for (final k in kSharedKinds)
              DsChip(
                key: ValueKey('mts_kind_$k'),
                label: sharedKindLabel(t, k),
                icon: sharedKindLook(context, k).$1,
                selected: _kind == k,
                onSelected: (_) => setState(() => _kind = k),
              ),
          ]),
          const SizedBox(height: Gap.lg),
          DsButton(
            buttonKey: const ValueKey('mts_f_save'),
            expand: true,
            icon: Icons.check_rounded,
            label: t.mtsSave,
            onPressed: () {
              if (_what.text.trim().isEmpty) return;
              Navigator.pop(context, {
                'title': _what.text.trim(),
                'time': normalizeDigits(_time.text.trim()),
                'kind': _kind,
                if (_day != null || days.isNotEmpty) 'day': days.contains(_day) ? _day : days.first,
              });
            },
          ),
          if (widget.item != null) ...[
            const SizedBox(height: Gap.sm),
            DsButton.danger(
              buttonKey: const ValueKey('mts_f_delete'),
              expand: true,
              icon: Icons.delete_outline_rounded,
              label: t.mtsDeleteLine,
              onPressed: () => Navigator.pop(context, {'_delete': true}),
            ),
          ],
        ]),
      ),
    );
  }
}

class _CostSheet extends StatefulWidget {
  const _CostSheet({required this.trip});
  final Map<String, dynamic> trip;

  @override
  State<_CostSheet> createState() => _CostSheetState();
}

class _CostSheetState extends State<_CostSheet> {
  final _label = TextEditingController();
  final _amount = TextEditingController();
  late int? _payer = (widget.trip['me'] as num?)?.toInt();

  @override
  void dispose() {
    _label.dispose();
    _amount.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final members = [
      for (final m in (widget.trip['members'] as List? ?? const [])) Map<String, dynamic>.from(m as Map)
    ];
    return Padding(
      padding: EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg + MediaQuery.of(context).viewInsets.bottom),
      child: SingleChildScrollView(
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          DsSheetHeader(t.mtsAddCost),
          TextField(
            key: const ValueKey('mts_c_label'),
            controller: _label,
            maxLength: 80,
            buildCounter: localCounter,
            decoration: InputDecoration(labelText: t.mtsCostLabel),
          ),
          TextField(
            key: const ValueKey('mts_c_amount'),
            controller: _amount,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: InputDecoration(labelText: t.mtsCostAmount),
          ),
          const SizedBox(height: Gap.md),
          DropdownButtonFormField<int>(
            key: const ValueKey('mts_c_payer'),
            initialValue: _payer,
            isExpanded: true,
            decoration: InputDecoration(labelText: t.mtsPaidBy),
            items: [
              for (final m in members)
                DropdownMenuItem(
                    value: (m['user_id'] as num).toInt(),
                    child: Text(m['me'] == true ? t.mtsMe : '${m['name']}')),
            ],
            onChanged: (v) => setState(() => _payer = v),
          ),
          const SizedBox(height: Gap.lg),
          DsButton(
            buttonKey: const ValueKey('mts_c_save'),
            expand: true,
            icon: Icons.check_rounded,
            label: t.mtsSave,
            onPressed: () {
              final amount = normalizeDigits(_amount.text.trim()).replaceAll(',', '');
              if (_label.text.trim().isEmpty || double.tryParse(amount) == null) return;
              Navigator.pop(context, {'label': _label.text.trim(), 'amount': amount, 'paid_by': _payer});
            },
          ),
        ]),
      ),
    );
  }
}
