import 'api.dart';
import 'offline/net_switch.dart'; // netswitch

/// family100 — family alerts delivered by SERVER push (core/family_alerts.py).
///
/// An extension on ApiClient (public getJson/postJson only) so the shared
/// api.dart stays untouched. Paths are authoritative:
///   POST /family/sos {lat?, lng?, source, client_id}
///   POST /family/sos/resolve
///   GET  /family/alerts            -> {received:[...], sent:[...], unseen}
///   POST /family/alerts/<id>/seen
///   POST /family/alerts/received {ids:[...]}
extension FamilyAlertsApi on ApiClient {
  /// SOS from any surface. [clientId] makes a retry the SAME event (the
  /// server never rings a phone twice for one press). Returns
  /// {recipients, sent, no_device, push_off, held, failed, duplicate}.
  Future<Map<String, dynamic>> familySos({
    double? lat,
    double? lng,
    required String source,
    required String clientId,
  }) =>
      // netswitch: never waits on a socket the network switch killed — a new
      // network re-sends at once with the SAME press id (one SOS, ever)
      safetyRetry(() => postJson('/family/sos', {
            if (lat != null) 'lat': lat,
            if (lng != null) 'lng': lng,
            'source': source,
            'client_id': clientId,
          }));

  /// "I'm safe now" — tells everyone who got the SOS.
  Future<Map<String, dynamic>> familySosResolve() =>
      safetyRetry(() => postJson('/family/sos/resolve')); // idempotent state

  Future<Map<String, dynamic>> familyAlerts() => getJson('/family/alerts');

  Future<Map<String, dynamic>> familyAlertSeen(int id) =>
      postJson('/family/alerts/$id/seen');

  /// guardian2: "I'm responding" on an SOS -> the other guardians and the
  /// sender see "<name> is responding". Returns {responders:[{name, at, me}]}.
  Future<Map<String, dynamic>> familySosResponding(int id) =>
      postJson('/family/alerts/$id/responding');
}

/// A fresh id for one SOS press (time + a little entropy; no plugin).
String newSosClientId() {
  final n = DateTime.now().microsecondsSinceEpoch;
  return 'sos-$n-${(n * 7919) % 100003}';
}
