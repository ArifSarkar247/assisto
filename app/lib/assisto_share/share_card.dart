// Assisto Share — the server-driven card model (docs/share_contract.md v1).
//
// Every Share card is drawn from the server's JSON only, so a new card kind,
// line, colour, badge or button needs a SERVER change only. This file is the
// one lenient parser: missing / wrong-typed fields fall back to safe defaults
// and never throw; an unknown kind is drawn with the generic layout and an
// unknown action / field type is skipped / shown as text (contract section 9).
import 'dart:convert';

/// Kinds v1 sends. Only used for small styling touches; every kind (known or
/// not) goes through the same generic layout.
class ShareKind {
  static const signal = 'signal';
  static const outcome = 'outcome';
  static const brief = 'brief';
  static const review = 'admin_review';
  static const vip = 'vip_offer';
  static const notice = 'notice';
}

/// Action types this build can run (contract section 4). Others are hidden.
class ShareActionType {
  static const post = 'post';
  static const editSheet = 'edit_sheet';
  static const buy = 'buy';
  static const link = 'link';
  static const known = {post, editSheet, buy, link};
}

String _s(dynamic v) => v == null ? '' : '$v'.trim();

Map<String, dynamic> _m(dynamic v) =>
    v is Map ? v.map((k, e) => MapEntry('$k', e)) : <String, dynamic>{};

List<dynamic> _l(dynamic v) => v is List ? v : const [];

/// The `<key>_bn` / `<key>_en` text for the app language, else `<key>`.
String sharePick(Map<String, dynamic> m, String key, bool bn) {
  final a = _s(m[bn ? '${key}_bn' : '${key}_en']);
  if (a.isNotEmpty) return a;
  final b = _s(m['$key${bn ? '_en' : '_bn'}']);
  return _s(m[key]).isNotEmpty ? _s(m[key]) : b;
}

/// A number from JSON (num or numeric string, Bangla digits allowed).
double? shareNum(dynamic v) {
  if (v is num) return v.isFinite ? v.toDouble() : null;
  if (v is String) return parseLocalNumber(v);
  return null;
}

/// Parses a number typed with ASCII or Bangla digits (e.g. "1,234.5" or the same in Bangla digits).
/// Returns null for anything that is not a finite number.
double? parseLocalNumber(String raw) {
  final b = StringBuffer();
  for (final r in raw.trim().runes) {
    if (r >= 0x09E6 && r <= 0x09EF) {
      b.writeCharCode(0x30 + (r - 0x09E6)); // Bangla digit -> ASCII
    } else if (r == 0x2C || r == 0x20 || r == 0x09F3) {
      // thousands separators, spaces and the taka sign are ignored
    } else {
      b.writeCharCode(r);
    }
  }
  final s = b.toString();
  if (!RegExp(r'^-?(\d+\.?\d*|\.\d+)$').hasMatch(s)) return null;
  final d = double.tryParse(s);
  return (d == null || !d.isFinite) ? null : d;
}

class ShareLine {
  final String text;
  final String style; // normal | muted | good | bad | bold | (unknown = normal)
  /// v1.1: what the line says (`zone` | `targets` | `score` | ''). A build
  /// that draws that part natively hides the line; older builds show it, so
  /// the server can send both and every build shows the information once.
  final String role;
  const ShareLine(this.text, this.style, [this.role = '']);

  static ShareLine? from(dynamic v) {
    if (v is String || v is num) {
      final s = _s(v);
      return s.isEmpty ? null : ShareLine(s, 'normal');
    }
    final m = _m(v);
    final t = _s(m['text'] ?? m['value']);
    return t.isEmpty
        ? null
        : ShareLine(t, _s(m['style']).toLowerCase(), _s(m['role']).toLowerCase());
  }
}

/// v1.1: one take-profit level; [hit] once the price reached it.
class ShareTarget {
  final double value;
  final bool hit;
  const ShareTarget(this.value, {this.hit = false});

  static ShareTarget? from(dynamic v, {bool hit = false}) {
    if (v is Map) {
      final m = _m(v);
      final d = shareNum(m['value'] ?? m['price']);
      return d == null ? null : ShareTarget(d, hit: m['hit'] == true || hit);
    }
    final d = shareNum(v);
    return d == null ? null : ShareTarget(d, hit: hit);
  }
}

class ShareLevels {
  final String side; // buy | sell | ''
  final double? entry;
  final double? stop;
  final double? target;
  final String currency;

  /// v1.1: the buy zone (both ends, low <= high), drawn instead of [entry].
  final double? zoneLow;
  final double? zoneHigh;

  /// v1.1: every target in order (T1, T2, ...), drawn instead of [target].
  final List<ShareTarget> targets;
  const ShareLevels(
      {this.side = '',
      this.entry,
      this.stop,
      this.target,
      this.currency = '',
      this.zoneLow,
      this.zoneHigh,
      this.targets = const []});

  bool get hasZone => zoneLow != null && zoneHigh != null;

  bool get isEmpty =>
      entry == null && stop == null && target == null && !hasZone && targets.isEmpty;

  static ShareLevels? from(dynamic v) {
    if (v is! Map) return null;
    final m = _m(v);
    var lo = shareNum(m['buy_zone_low'] ?? m['zone_low']);
    var hi = shareNum(m['buy_zone_high'] ?? m['zone_high']);
    if (lo == null || hi == null || lo <= 0 || hi <= 0) {
      lo = hi = null; // half a zone is no zone: the entry tile stays
    } else if (lo > hi) {
      (lo, hi) = (hi, lo);
    }
    final hitCount = shareNum(m['targets_hit'])?.round() ?? 0;
    final raw = _l(m['targets']);
    final targets = <ShareTarget>[
      for (var i = 0; i < raw.length && i < 6; i++)
        if (ShareTarget.from(raw[i], hit: i < hitCount) case final t?) t,
    ];
    final l = ShareLevels(
      side: _s(m['side']).toLowerCase(),
      entry: shareNum(m['entry']),
      stop: shareNum(m['stop_loss'] ?? m['stop']),
      target: shareNum(m['target']),
      currency: _s(m['currency']),
      zoneLow: lo,
      zoneHigh: hi,
      targets: targets,
    );
    return l.isEmpty ? null : l;
  }
}

class ShareChart {
  final String imageUrl;
  final List<double> points;
  final double? entry;
  final double? stop;
  final double? target;
  const ShareChart(
      {this.imageUrl = '', this.points = const [], this.entry, this.stop, this.target});

  static ShareChart? from(dynamic v) {
    if (v is! Map) return null;
    final m = _m(v);
    final pts = <double>[
      for (final p in _l(m['points']))
        if (shareNum(p is Map ? (p['v'] ?? p['y']) : p) case final d?) d,
    ];
    final marks = _m(m['marks']);
    final c = ShareChart(
      imageUrl: _s(m['image_url']),
      points: pts.length > 1000 ? pts.sublist(pts.length - 1000) : pts,
      entry: shareNum(marks['entry']),
      stop: shareNum(marks['stop_loss']),
      target: shareNum(marks['target']),
    );
    return (c.imageUrl.isEmpty && c.points.length < 2) ? null : c;
  }
}

class ShareImage {
  final String url;
  final double? w;
  final double? h;
  const ShareImage(this.url, this.w, this.h);

  double? get aspect => (w != null && h != null && w! > 0 && h! > 0) ? w! / h! : null;

  static ShareImage? from(dynamic v) {
    if (v is String && v.trim().isNotEmpty) return ShareImage(v.trim(), null, null);
    final m = _m(v);
    final u = _s(m['url']);
    return u.isEmpty ? null : ShareImage(u, shareNum(m['w']), shareNum(m['h']));
  }
}

class ShareAction {
  final String id;
  final String type; // post | edit_sheet | buy | link | (unknown)
  final String style; // primary | secondary | danger
  final bool disabled;
  final String url; // link only
  final Map<String, dynamic> buy; // buy only
  final Map<String, dynamic> raw;
  const ShareAction(
      {required this.id,
      required this.type,
      this.style = '',
      this.disabled = false,
      this.url = '',
      this.buy = const {},
      this.raw = const {}});

  bool get known => ShareActionType.known.contains(type);
  String label(bool bn) => sharePick(raw, 'label', bn);
  String confirm(bool bn) => sharePick(raw, 'confirm', bn);

  static ShareAction? from(dynamic v) {
    final m = _m(v);
    final id = _s(m['id']);
    if (id.isEmpty) return null;
    return ShareAction(
      id: id,
      type: _s(m['type'] ?? 'post').toLowerCase(),
      style: _s(m['style']).toLowerCase(),
      disabled: m['disabled'] == true,
      url: _s(m['url']),
      buy: _m(m['buy']),
      raw: m,
    );
  }
}

class ShareFormField {
  final String key;
  final String type; // number | text (unknown = text)
  final dynamic value;
  final bool required;
  final int? maxLength;
  final Map<String, dynamic> raw;
  const ShareFormField(this.key, this.type, this.value, this.required, this.maxLength, this.raw);

  bool get isNumber => type == 'number';
  String label(bool bn) {
    final l = sharePick(raw, 'label', bn);
    return l.isEmpty ? key : l;
  }

  static ShareFormField? from(dynamic v) {
    final m = _m(v);
    final key = _s(m['key']);
    if (key.isEmpty) return null;
    final ml = shareNum(m['max_length'])?.round();
    return ShareFormField(key, _s(m['type']).toLowerCase(), m['value'],
        m['required'] == true, (ml != null && ml > 0) ? ml : null, m);
  }
}

class ShareForm {
  final List<ShareFormField> fields;
  final String rule; // buy_levels | sell_levels | ''
  final List<ShareAction> submit; // ids: save_approve | save
  final Map<String, dynamic> raw;
  const ShareForm(this.fields, this.rule, this.submit, this.raw);

  String title(bool bn) => sharePick(raw, 'title', bn);

  static ShareForm? from(dynamic v) {
    if (v is! Map) return null;
    final m = _m(v);
    final fields = [
      for (final f in _l(m['fields']))
        if (ShareFormField.from(f) case final x?) x,
    ];
    if (fields.isEmpty) return null;
    return ShareForm(
      fields,
      _s(m['rule']).toLowerCase(),
      [
        for (final a in _l(m['submit']))
          if (ShareAction.from(a) case final x?) x,
      ],
      m,
    );
  }
}

class ShareDecided {
  final String decision; // approve | reject | edit_approve | ...
  final String byName;
  final DateTime? at;
  final String text; // the server's full sentence
  const ShareDecided(this.decision, this.byName, this.at, this.text);

  static ShareDecided? from(dynamic v) {
    if (v is! Map) return null;
    final m = _m(v);
    final d = ShareDecided(_s(m['decision']).toLowerCase(), _s(m['by_name']),
        DateTime.tryParse(_s(m['at'])), _s(m['text']));
    return (d.decision.isEmpty && d.text.isEmpty) ? null : d;
  }
}

/// One Share card, as the server sent it (contract section 3).
class ShareCard {
  final int? id;
  final int v;
  final String kind;
  final String channel;
  final String title;
  final String subtitle;
  final String badge;
  final String badgeTone;
  final List<ShareLine> lines;
  final String text;
  final ShareLevels? levels;
  final ShareChart? chart;
  final ShareImage? image;
  final String disclaimer;
  final List<ShareAction> actions;
  final ShareForm? form;
  final ShareDecided? decided;
  final String statusText;
  final bool hidden;
  final String fallbackText;
  final String stateUrl;

  /// v1.1: signal score 0-100 (null = not sent), drawn as a small meter.
  final double? score;

  final Map<String, dynamic> raw;

  const ShareCard({
    required this.kind,
    this.id,
    this.v = 1,
    this.channel = '',
    this.title = '',
    this.subtitle = '',
    this.badge = '',
    this.badgeTone = '',
    this.lines = const [],
    this.text = '',
    this.levels,
    this.chart,
    this.image,
    this.disclaimer = '',
    this.actions = const [],
    this.form,
    this.decided,
    this.statusText = '',
    this.hidden = false,
    this.fallbackText = '',
    this.stateUrl = '',
    this.score,
    this.raw = const {},
  });

  /// Buttons this build can draw (unknown types are dropped).
  List<ShareAction> get knownActions => [for (final a in actions) if (a.known) a];

  /// Nothing to draw generically -> the plain text bubble.
  bool get isEmptyGeneric =>
      title.isEmpty && subtitle.isEmpty && lines.isEmpty && text.isEmpty &&
      levels == null && chart == null && image == null;

  /// The act endpoint: `<state_url>/act`, else `share/cards/<id>/act`.
  String get actPath {
    final s = shareApiPath(stateUrl);
    if (s.isNotEmpty) return '${s.endsWith('/') ? s.substring(0, s.length - 1) : s}/act';
    return id == null ? '' : '/share/cards/$id/act';
  }

  static ShareCard fromJson(Map<String, dynamic> j, {int? cardId}) {
    final badge = j['badge'];
    final bm = _m(badge);
    return ShareCard(
      id: shareNum(j['id'])?.round() ?? cardId,
      v: shareNum(j['v'])?.round() ?? 1,
      kind: _s(j['kind']).toLowerCase(),
      channel: _s(j['channel']).toLowerCase(),
      title: _s(j['title']),
      subtitle: _s(j['subtitle']),
      badge: badge is String ? badge.trim() : _s(bm['text']),
      badgeTone: _s(bm['tone']).toLowerCase(),
      lines: [
        for (final l in _l(j['lines']))
          if (ShareLine.from(l) case final x?) x,
      ],
      text: _s(j['text']),
      levels: ShareLevels.from(j['levels']),
      chart: ShareChart.from(j['chart']),
      image: ShareImage.from(j['image']),
      disclaimer: _s(j['disclaimer']),
      actions: [
        for (final a in _l(j['actions']))
          if (ShareAction.from(a) case final x?) x,
      ],
      form: ShareForm.from(j['form']),
      decided: ShareDecided.from(j['decided']),
      statusText: _s(j['status_text']),
      hidden: j['hidden'] == true,
      fallbackText: _s(j['fallback_text']),
      stateUrl: _s(j['state_url']),
      score: switch (shareNum(j['score'])) {
        final d? when d >= 0 && d <= 100 => d,
        _ => null,
      },
      raw: j,
    );
  }

  /// The same card without its buttons (404 / 410 on refresh: keep the
  /// snapshot, drop the actions — contract section 2.3).
  ShareCard withoutActions() =>
      ShareCard.fromJson({...raw, 'actions': const [], 'form': null}, cardId: id);
}

/// The card envelope inside a decrypted group message (contract section 2):
/// `{"type": "card", "v": 1, "card_id": 123, "card": {...}}`.
/// [contentType] is the message's routing `content_type`.
/// Returns null for an ordinary message.
ShareCard? decodeShareCard(String? plaintext, {String contentType = ''}) {
  final t = (plaintext ?? '').trim();
  if (!t.startsWith('{')) return null;
  if (contentType != 'card' && !t.contains('"card"')) return null;
  try {
    final j = jsonDecode(t);
    if (j is! Map) return null;
    final env = _m(j);
    if (env['type'] != 'card' && contentType != 'card') return null;
    final card = env['card'];
    if (card is! Map) return null;
    return ShareCard.fromJson(_m(card), cardId: shareNum(env['card_id'])?.round());
  } catch (_) {
    return null;
  }
}

/// A message is a card bubble when the server routed it as one, or its
/// plaintext is a card envelope.
bool isShareCardMessage(Map<String, dynamic> msg, String? plaintext) =>
    '${msg['content_type'] ?? ''}' == 'card' ||
    decodeShareCard(plaintext, contentType: '${msg['content_type'] ?? ''}') != null;

/// The readable text of a card message (previews / copy / plain fallback).
String shareFallbackOf(String? plaintext) {
  final c = decodeShareCard(plaintext);
  if (c == null) return plaintext ?? '';
  if (c.fallbackText.isNotEmpty) return c.fallbackText;
  return [c.title, ...c.lines.map((l) => l.text), c.text]
      .where((s) => s.isNotEmpty)
      .join('\n');
}

// --------------------------------------------------------------- validation

enum LevelProblem { none, missing, positive, buyOrder, sellOrder }

/// The phone-side HINT for edited levels (the server is the judge).
/// buy_levels: stop < entry < target; sell_levels: target < entry < stop;
/// all > 0. Any other rule: only "filled in".
LevelProblem checkLevels(String rule, double? entry, double? stop, double? target) {
  if (entry == null || stop == null || target == null) return LevelProblem.missing;
  if (entry <= 0 || stop <= 0 || target <= 0) return LevelProblem.positive;
  if (rule == 'sell_levels') {
    return (target < entry && entry < stop) ? LevelProblem.none : LevelProblem.sellOrder;
  }
  if (rule == 'buy_levels') {
    return (stop < entry && entry < target) ? LevelProblem.none : LevelProblem.buyOrder;
  }
  return LevelProblem.none;
}

/// An API path from a server url ("https://host/api/v1/x", "/api/v1/x",
/// "/x" or "x"); '' when there is none.
String shareApiPath(String url) {
  var p = url.trim();
  if (p.isEmpty) return '';
  if (p.startsWith('http://') || p.startsWith('https://')) {
    final u = Uri.tryParse(p);
    if (u == null) return '';
    p = u.hasQuery ? '${u.path}?${u.query}' : u.path;
  }
  if (p.startsWith('/api/v1/')) p = p.substring('/api/v1'.length);
  if (p.startsWith('api/v1/')) p = p.substring('api/v1'.length);
  return p.startsWith('/') ? p : '/$p';
}
