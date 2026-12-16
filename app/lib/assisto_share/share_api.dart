// Assisto Share — the few calls a card makes (docs/share_contract.md).
// Every url comes from the card JSON; the app never builds a Share route
// itself, so the server can move them without an app update.
import '../api.dart';
import 'share_card.dart';

/// What came back from a card call.
class ShareResult {
  final int status; // HTTP status; 0 = no network / no answer
  final Map<String, dynamic> body;
  const ShareResult(this.status, this.body);

  bool get ok => status >= 200 && status < 300;
  bool get offline => status == 0;
  bool get alreadyDecided => status == 409;
  bool get forbidden => status == 403 || status == 401;
  bool get outOfCredits => status == 402;
  bool get gone => status == 404 || status == 410;

  String get reason => body['reason'] is String ? body['reason'] as String : '';

  /// The server's own message in the app language (`detail_bn` /
  /// `detail_en`), else ''.
  String message(bool bn) {
    for (final k in [bn ? 'detail_bn' : 'detail_en', bn ? 'detail_en' : 'detail_bn',
        'detail', 'message']) {
      final v = body[k];
      if (v is String && v.trim().isNotEmpty) return v.trim();
    }
    return '';
  }

  /// The card in the answer (`card` on 200 / 400 / 409), else null.
  Map<String, dynamic>? get card {
    final c = body['card'];
    return c is Map ? c.map((k, v) => MapEntry('$k', v)) : null;
  }
}

class ShareApi {
  final ApiClient api;
  ShareApi(this.api);

  /// Fresh state of one card (decision, who/when, VIP status).
  Future<ShareResult> state(String url) async {
    final p = shareApiPath(url);
    if (p.isEmpty) return const ShareResult(0, {});
    try {
      final j = await api.getJson(p);
      return ShareResult(j['ok'] == false ? 400 : 200, j);
    } on ApiException catch (e) {
      return ShareResult(e.status ?? 0, e.body ?? {'detail': e.message});
    } catch (_) {
      return const ShareResult(0, {});
    }
  }

  /// GET share/vip (the viewer's VIP status, price and buy params).
  Future<ShareResult> vip() => state('/share/vip');

  /// POST a card action. Never throws: HTTP errors come back as a status.
  Future<ShareResult> post(String url, Map<String, dynamic> body) async {
    final p = shareApiPath(url);
    if (p.isEmpty) return const ShareResult(0, {});
    try {
      final r = await api.postJsonRaw(p, body);
      final status = r['_status'] is int ? r['_status'] as int : 0;
      return ShareResult(status, {...r}..remove('_status'));
    } catch (_) {
      return const ShareResult(0, {});
    }
  }
}
