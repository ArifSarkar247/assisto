// legacy (row 60, owner yes 24 Dec on mockups 06_legacy_inactivity +
// 06_legacy_nominee_view): every server call of the two digital-legacy pages
// behind one seam, so widget tests and the screenshot gallery inject a fake.
// Shapes mirror backend/core/legacy_inactivity.py (status, shared_with_me,
// view) and core/views_module5.py (circle members).
import '../api.dart';

abstract class LegacySource {
  /// GET legacy/rule -> {enabled, state, window_days, windows, timeline,
  /// paid_steps, nominees, trusted, ...}.
  Future<Map<String, dynamic>> rule();

  /// Configure the rule (POST legacy/rule). Returns the new status.
  Future<Map<String, dynamic>> save(Map<String, dynamic> body);

  /// "I'm here" — cancels a running ladder.
  Future<Map<String, dynamic>> imHere();

  /// Accepted My Circle people who have an Assisto account:
  /// [{user_id, name}].
  Future<List<Map<String, dynamic>>> circle();

  /// Grants released to me: [{id, owner_name, scopes, released_at,
  /// wait_days, confirmed_by}].
  Future<List<Map<String, dynamic>>> shared();

  /// View-only data of one shared part (every call is audited server-side).
  Future<Map<String, dynamic>> view(int grantId, String scope);
}

List<Map<String, dynamic>> lgList(Object? v) =>
    v is List ? v.whereType<Map>().map((m) => m.cast<String, dynamic>()).toList() : const [];

Map<String, dynamic> lgMap(Object? v) => v is Map ? v.cast<String, dynamic>() : <String, dynamic>{};

class ApiLegacySource implements LegacySource {
  final ApiClient api;
  ApiLegacySource(this.api);

  @override
  Future<Map<String, dynamic>> rule() => api.getJson('/legacy/rule');
  @override
  Future<Map<String, dynamic>> save(Map<String, dynamic> body) => api.postJson('/legacy/rule', body);
  @override
  Future<Map<String, dynamic>> imHere() => api.postJson('/legacy/im-here');
  @override
  Future<List<Map<String, dynamic>>> circle() async {
    final r = await api.getJson('/circle/members');
    return [
      for (final m in lgList(r['results'] ?? r['members']))
        if ((m['state'] ?? 'accepted') == 'accepted' && m['peer_user_id'] is num)
          {'user_id': (m['peer_user_id'] as num).toInt(), 'name': (m['name'] ?? '').toString()},
    ];
  }

  @override
  Future<List<Map<String, dynamic>>> shared() async => lgList((await api.getJson('/legacy/shared'))['shared']);
  @override
  Future<Map<String, dynamic>> view(int grantId, String scope) => api.getJson('/legacy/shared/$grantId/$scope');
}
