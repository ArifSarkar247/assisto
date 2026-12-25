import '../api.dart';
import '../family_alerts_api.dart' show newSosClientId; // netswitch
import '../offline/net_switch.dart'; // netswitch

/// Safe Journey & Personal Safety API surface.
///
/// Implemented as an EXTENSION on ApiClient (built only on its public methods:
/// getJson / postJson / createItem) so this module ships WITHOUT editing the
/// shared api.dart. The integrator SHOULD later fold these into ApiClient
/// proper — the signatures + paths below are authoritative (see report
/// "api.dart methods"). Watchers are circle member ids from GET /circle/members.
extension JourneyApi on ApiClient {
  // ---- item 1/2/4: start, update, end a journey -------------------------

  /// Start a Safe Journey. destination = {name, lat?, lng?}. watcherIds are
  /// circle member ids (the ONLY audience). Returns {id, web_link?, ...}.
  /// POST /journey/start
  Future<Map<String, dynamic>> journeyStart({
    required Map<String, dynamic> destination,
    required String etaIso,
    required List<int> watcherIds,
    Map<String, dynamic>? origin,
    String? mode,
    Map<String, dynamic>? vehicle,
    int? overdueGraceMin,
    bool routeDeviationOn = false,
    int? locationRetentionHours,
    bool night = false,
    int? stopAlertMin,
  }) =>
      postJson('/journey/start', {
        'destination': destination,
        'eta': etaIso,
        'watcher_ids': watcherIds,
        if (origin != null) 'origin': origin,
        if (mode != null) 'mode': mode,
        if (vehicle != null) 'vehicle': vehicle,
        if (overdueGraceMin != null) 'overdue_grace_min': overdueGraceMin,
        'route_deviation_on': routeDeviationOn,
        if (locationRetentionHours != null)
          'location_retention_hours': locationRetentionHours,
        'night': night,
        if (stopAlertMin != null) 'stop_alert_min': stopAlertMin,
      });

  /// Current active journey for the logged-in traveller (or {} if none).
  /// GET /journey/active
  Future<Map<String, dynamic>> journeyActive() => getJson('/journey/active');

  /// Push a live-location fix during a journey. Fires auto-arrival + low-battery
  /// + route-deviation server-side. POST /journey/<id>/location
  Future<Map<String, dynamic>> journeyLocation(
    int id, {
    required double lat,
    required double lng,
    int? battery,
  }) =>
      postJson('/journey/$id/location', {
        'lat': lat,
        'lng': lng,
        if (battery != null) 'battery': battery,
      });

  /// Mark arrived ("I'm safe") — auto or manual. POST /journey/<id>/arrived
  Future<void> journeyArrived(int id) =>
      safetyRetry(() => postJson('/journey/$id/arrived', const {}));

  /// qjourney (owner V2): "I've arrived" with the phone's fresh fix. The
  /// server checks it (distance + earliest possible time): an unusual
  /// arrival answers {arrival: 'unusual'} or 400 {pin: 'required'} when a
  /// safety PIN is set — never "arrived safely".
  Future<Map<String, dynamic>> journeyArrivedChecked(int id,
          {double? lat, double? lng, double? acc, String? pin}) {
    Future<Map<String, dynamic>> send() => postJson('/journey/$id/arrived', {
          if (lat != null && lng != null) 'lat': lat,
          if (lat != null && lng != null) 'lng': lng,
          if (acc != null) 'acc': acc,
          if (pin != null) 'pin': pin,
        });
    // netswitch: re-sent on a new network — but never a PIN try (a wrong
    // PIN counted twice could lock the traveller out)
    return pin == null ? safetyRetry(send) : send();
  }

  /// Stop a journey early (not at destination). Starts the privacy
  /// auto-delete clock. POST /journey/<id>/stop {pin?} — pin is validated
  /// server-side for the duress flow (see [journeyStopWithPin]).
  Future<Map<String, dynamic>> journeyStop(int id, {String? pin}) =>
      postJson('/journey/$id/stop', {if (pin != null) 'pin': pin});

  /// Answer the overdue "Are you OK?" prompt to clear the alert path.
  /// POST /journey/<id>/respond {ok:true}
  Future<void> journeyRespondOk(int id) =>
      safetyRetry(() => postJson('/journey/$id/respond', const {'ok': true}));

  /// item 5: the full trip timeline watchers see (last known locations +
  /// events). GET /journey/<id>/timeline
  Future<Map<String, dynamic>> journeyTimeline(int id) =>
      getJson('/journey/$id/timeline');

  // ---- item 7/8: SOS + duress -------------------------------------------

  /// Fire an SOS during (or outside) a journey. silent=true is the duress
  /// path: watchers alerted, screen must look normal. POST /journey/sos
  Future<Map<String, dynamic>> journeySos({
    int? journeyId,
    double? lat,
    double? lng,
    bool silent = false,
    bool siren = false,
    String? clientId,
  }) {
    // netswitch: ONE press id for every try (the server rings the family
    // once per id — core/family_alerts.sos), re-sent at once on a new network
    final cid = clientId ?? newSosClientId();
    return safetyRetry(() => postJson('/journey/sos', {
          if (journeyId != null) 'journey_id': journeyId,
          if (lat != null) 'lat': lat,
          if (lng != null) 'lng': lng,
          'silent': silent,
          'siren': siren,
          'client_id': cid,
        }));
  }

  /// Store the hashed normal + duress PINs (server hashes; raw never stored).
  /// A duress PIN that differs from the normal one triggers the silent alert.
  /// POST /journey/duress-pin {pin, duress_pin}
  Future<void> setDuressPin({required String pin, required String duressPin}) =>
      postJson('/journey/duress-pin', {'pin': pin, 'duress_pin': duressPin});

  // ---- item 10: "where are you?" consent — NOT BUILT (m2-reality removed
  // two unused client methods that called routes that never existed:
  // journey/where-are-you[/respond]). Re-add with the backend.

  // ---- item 11: nearest help (reuses the existing /nearby provider) -----

  /// Nearest police + hospitals for SOS/overdue. Reuses the Nearby layer
  /// (Google Places -> OSM). Returns {police:[...], hospital:[...]} each ranked
  /// with distance_m + directions. GET /journey/nearest-help?lat&lon
  Future<Map<String, dynamic>> nearestHelp(double lat, double lon) =>
      getJson('/journey/nearest-help?lat=$lat&lon=$lon');

  // ---- item 13: expiring web link for app-less watchers -----------------

  /// The sharable, expiring web link for the current journey (dies on stop).
  /// GET /journey/<id>/web-link -> {url, token}
  Future<Map<String, dynamic>> journeyWebLink(int id) =>
      getJson('/journey/$id/web-link');

  // ---- item 14: routine/scheduled commutes ------------------------------

  /// List saved routine journeys. GET /journey/routines
  Future<List<Map<String, dynamic>>> journeyRoutines() async {
    final r = await getJson('/journey/routines');
    return ((r['routines'] ?? []) as List).cast<Map<String, dynamic>>();
  }

  /// Save/replace a routine journey. POST /journey/routines
  /// {days:["sun",...], time:"18:00", destination:{...}, watcher_ids:[...], enabled}
  Future<void> saveJourneyRoutine(Map<String, dynamic> routine) =>
      postJson('/journey/routines', routine);

  // ---- item 16: wellness check (parents living alone) -------------------

  /// Read the wellness-watch config. GET /journey/wellness
  Future<Map<String, dynamic>> wellnessConfig() => getJson('/journey/wellness');

  /// Update wellness config. parent_opt_in MUST be true to arm.
  /// POST /journey/wellness
  Future<void> saveWellnessConfig(Map<String, dynamic> cfg) =>
      postJson('/journey/wellness', cfg);

  /// Parent pings "I'm fine" (resets the idle clock / answers a prompt).
  /// POST /journey/wellness/ping
  Future<void> wellnessPing() =>
      postJson('/journey/wellness/ping', const {});

  // ---- journey100 ---------------------------------------------------------

  /// Store-and-forward batch of queued fixes [{lat,lng,at,battery?}] (the
  /// server orders, checks and de-futures them). POST /journey/<id>/location
  Future<Map<String, dynamic>> journeyLocationBatch(
          int id, List<Map<String, dynamic>> points) =>
      postJson('/journey/$id/location', {'points': points});

  /// More time (5–120 min). Watchers are told the new arrival time.
  /// POST /journey/<id>/extend {minutes}
  Future<Map<String, dynamic>> journeyExtend(int id, int minutes) =>
      postJson('/journey/$id/extend', {'minutes': minutes});

  /// The ride's photo (JPEG/PNG bytes, base64). POST /journey/<id>/vehicle-photo
  Future<Map<String, dynamic>> journeyVehiclePhoto(int id, String imageB64,
          {String? plate, String? mode}) =>
      postJson('/journey/$id/vehicle-photo', {
        'image_b64': imageB64,
        if (plate != null && plate.isNotEmpty) 'plate': plate,
        if (mode != null) 'mode': mode,
      });

  /// Cancel an SOS countdown. No PIN set -> plain cancel; the duress PIN
  /// answers the same 'cancel' while a silent SOS goes out; a wrong PIN is a
  /// 400 (stay armed). POST /journey/sos/cancel {pin?, journey_id?, lat?, lng?}
  Future<Map<String, dynamic>> journeySosCancel(
          {String? pin, int? journeyId, double? lat, double? lng}) =>
      postJson('/journey/sos/cancel', {
        if (pin != null) 'pin': pin,
        if (journeyId != null) 'journey_id': journeyId,
        if (lat != null) 'lat': lat,
        if (lng != null) 'lng': lng,
      });

  /// Is a safety PIN set on the server? GET /journey/duress-pin
  Future<bool> duressPinConfigured() async =>
      (await getJson('/journey/duress-pin'))['configured'] == true;

  /// Journeys I was chosen to watch. GET /journey/watching
  Future<List<Map<String, dynamic>>> journeysWatching() async {
    final r = await getJson('/journey/watching');
    return ((r['journeys'] ?? []) as List).cast<Map<String, dynamic>>();
  }

  /// Delete a routine. DELETE /journey/routines/<id>
  Future<void> deleteJourneyRoutine(int id) => deleteJson('/journey/routines/$id');

  // ---- saved places (Home / Office / College) ---------------------------

  /// Saved destinations for one-tap journeys. GET /journey/places
  Future<List<Map<String, dynamic>>> savedPlaces() async {
    final r = await getJson('/journey/places');
    return ((r['places'] ?? []) as List).cast<Map<String, dynamic>>();
  }

  /// Save a place {kind: home|school|office|other, label?, name, lat, lng}.
  /// Home/School/Office are one each (saving again replaces it).
  /// POST /journey/places -> the saved row
  Future<Map<String, dynamic>> saveSavedPlace(Map<String, dynamic> place) =>
      postJson('/journey/places', place);

  /// journey2: DELETE /journey/places/<id>
  Future<void> deleteSavedPlace(int id) => deleteJson('/journey/places/$id');

  /// placesafe (owner decision 2 Nov): the "Safe place for anti-theft"
  /// switch of one saved place. PATCH /journey/places/<id> {theft_safe}
  /// -> the saved row. Journey destinations are not affected.
  Future<Map<String, dynamic>> setSavedPlaceTheftSafe(int id, bool on) =>
      patchJson('/journey/places/$id', {'theft_safe': on});

  /// qjourney (owner V2): rename a saved place / change its kind (icon).
  Future<Map<String, dynamic>> updateSavedPlace(int id, {String? name, String? kind}) =>
      patchJson('/journey/places/$id', {
        if (name != null) 'name': name,
        if (kind != null) 'kind': kind,
      });

  // ---- journey2: destination picker, ride details, link off -------------

  /// Coordinates from a pasted Google Maps link (long or maps.app.goo.gl),
  /// a geo: URI or "23.78, 90.41". 400 when nothing usable is in it.
  /// POST /journey/parse-link -> {lat, lng, name}
  Future<Map<String, dynamic>> journeyParseLink(String text) =>
      postJson('/journey/parse-link', {'text': text});

  /// Place-name search through the owner's Places key. {available:false}
  /// without one (the app then hides the search). GET /journey/geocode
  Future<Map<String, dynamic>> journeyGeocode(String q, {double? lat, double? lng}) =>
      getJson('/journey/geocode?q=${Uri.encodeQueryComponent(q)}'
          '${lat != null && lng != null ? '&lat=$lat&lng=$lng' : ''}');

  /// Ride details during the trip {plate, mode, app, driver_name,
  /// driver_phone, note}; watchers get one push per change.
  /// POST /journey/<id>/ride -> {vehicle, changed}
  Future<Map<String, dynamic>> journeyRide(int id, Map<String, dynamic> ride) =>
      postJson('/journey/$id/ride', ride);

  /// Turn every shared watcher link off; a fresh link comes back.
  /// POST /journey/<id>/web-link/revoke -> {url}
  Future<Map<String, dynamic>> journeyRevokeLink(int id) =>
      postJson('/journey/$id/web-link/revoke', const {});

  // ---- owner idea 1: guardian-requested journeys -------------------------

  /// {incoming, outgoing, history, people:[{member_id, name, child}]}
  /// GET /journey/requests
  Future<Map<String, dynamic>> journeyRequests() => getJson('/journey/requests');

  /// Ask to follow someone's trip {member_id, destination, start, end, note}
  /// (child school mode: standing, schedule, minor_declared).
  /// POST /journey/requests
  Future<Map<String, dynamic>> journeyRequestCreate(Map<String, dynamic> body) =>
      postJson('/journey/requests', body);

  /// accept | decline | start | stop (traveller) · cancel (requester).
  /// POST /journey/requests/<id>/<action>
  Future<Map<String, dynamic>> journeyRequestAction(int id, String action) =>
      postJson('/journey/requests/$id/$action', const {});
}
