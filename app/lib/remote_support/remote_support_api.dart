import '../api.dart';

/// remote support (mockup 04 yes, owner 24 Dec): the app side of
/// backend/core/views_remote_support.py — "help on your phone".
/// See + draw arrows + talk ONLY: there is no control endpoint and the app
/// never asks for one (permanent owner rule; CI guards on both sides).
class RemoteSupportApi {
  RemoteSupportApi(this.api);
  final ApiClient api;

  static const _base = '/remote-support';

  Future<List<Map<String, dynamic>>> open() async {
    final r = await api.getJson(_base);
    final l = r['sessions'];
    return l is List
        ? l.whereType<Map>().map((m) => m.cast<String, dynamic>()).toList()
        : const [];
  }

  /// I offer to help [userId] (role helper) or ask [userId] for help
  /// (role helped). Circle members only.
  Future<Map<String, dynamic>> ask(int userId, {required bool iHelp}) =>
      api.postJson(_base, {
        'user_id': userId,
        'role': iHelp ? 'helper' : 'helped',
      });

  /// I need help from someone outside my Circle: a one-time 6-digit code.
  Future<Map<String, dynamic>> makeCode() => api.postJson('$_base/code', {});

  /// The helper types her code.
  Future<Map<String, dynamic>> joinCode(String code) =>
      api.postJson('$_base/join-code', {'code': code});

  Future<Map<String, dynamic>> get(int id) => api.getJson('$_base/$id');

  Future<List<Map<String, dynamic>>> history() async {
    final r = await api.getJson('$_base/history');
    final l = r['sessions'];
    return l is List
        ? l.whereType<Map>().map((m) => m.cast<String, dynamic>()).toList()
        : const [];
  }

  Future<Map<String, dynamic>> accept(int id) =>
      api.postJson('$_base/$id/accept', {});
  Future<Map<String, dynamic>> decline(int id) =>
      api.postJson('$_base/$id/decline', {});
  Future<Map<String, dynamic>> end(int id) =>
      api.postJson('$_base/$id/end', {});

  /// Link the live 1:1 call that carries the screen.
  Future<Map<String, dynamic>> linkCall(int id, int callId) =>
      api.postJson('$_base/$id/call', {'call_id': callId});

  /// helper -> her screen: arrow | circle | tap | clear (x, y = 0..1).
  Future<void> guide(int id, String kind, {double? x, double? y}) =>
      api.postJson('/rt/send', {
        'topic': 'support.guide',
        'payload': {
          'session_id': id,
          'kind': kind,
          if (x != null) 'x': x,
          if (y != null) 'y': y,
        },
      });

  /// her phone -> helper: a private page is covered now (never which).
  Future<void> screenCovered(int id, bool covered) => api.postJson('/rt/send', {
    'topic': 'support.screen',
    'payload': {'session_id': id, 'covered': covered},
  });
}
