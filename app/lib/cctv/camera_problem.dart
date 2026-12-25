// cctv-d (owner order 029): one clear cause + next step when a camera cannot
// be shown — power, Wi-Fi, the maker's cloud down, relink needed, data cap,
// … — instead of a raw server string ("Something went wrong (502)") or a
// vague "failed". Built on the codes the server already sends:
//
//   * core shop_views._err puts its machine code in "error" (not "reason"),
//     so [cameraErrorCode] reads `reason`, then `error`;
//   * brand-cloud failures: "vendor_<hint>" (cctv_connect_views._cerr) or
//     "vendor_error" + "hint" (cctv_traffic_views, cctv-d) where hint is
//     cctv_connect/base.py HINTS (offline, reauth, network, no_stream, …);
//   * phone / Shop Box live: device_offline, live_limit, camera_disabled …
//
// Pure (no widgets): the tests call it directly.
import 'dart:async';

import '../api.dart';
import '../l10n/app_localizations.dart';

enum CamProblem {
  offline, // power / Wi-Fi at the camera
  relink, // the brand account's permission expired
  cloudDown, // the camera maker's cloud is not answering
  dataCap, // the month's live data allowance is used
  notSetUp, // cloud live not linked for this camera
  liveLimit, // too many viewers right now
  disabled, // switched off in Assisto
  server, // Assisto's own server (5xx)
  network, // this phone's internet
  unknown,
}

/// The server's machine code of a failed call ("" when none).
String cameraErrorCode(Object e) {
  if (e is! ApiException) return '';
  final r = e.reason;
  if (r != null && r.isNotEmpty) return r;
  final b = e.body;
  final v = b == null ? null : b['error'];
  return v is String ? v : '';
}

String _hint(Object e) {
  if (e is! ApiException) return '';
  final h = e.body?['hint'];
  return h is String ? h : '';
}

CamProblem camProblemOf(Object e) {
  if (e is TimeoutException) return CamProblem.network;
  if (e is! ApiException) return CamProblem.network;
  var code = cameraErrorCode(e);
  if (code == 'vendor_error' && _hint(e).isNotEmpty) code = 'vendor_${_hint(e)}';
  switch (code) {
    case 'device_offline':
    case 'vendor_offline':
    case 'offline':
      return CamProblem.offline;
    case 'vendor_reauth':
    case 'vendor_revoked':
    case 'vendor_token_expired':
    case 'not_linked':
      return CamProblem.relink;
    case 'vendor_network':
    case 'vendor_no_stream':
    case 'vendor_vendor':
    case 'vendor_error':
      return CamProblem.cloudDown;
    case 'relay_cap':
      return CamProblem.dataCap;
    case 'vendor_not_configured':
    case 'not_configured':
      return CamProblem.notSetUp;
    case 'live_limit':
      return CamProblem.liveLimit;
    case 'camera_disabled':
      return CamProblem.disabled;
  }
  final s = e.status ?? 0;
  if (s >= 500) return CamProblem.server;
  if (s == 0) return CamProblem.network;
  return CamProblem.unknown;
}

/// The one line for [p]; null for [CamProblem.unknown] (the caller keeps
/// the server's own sentence or its screen's line).
String? camProblemText(AppLocalizations t, CamProblem p) => switch (p) {
      CamProblem.offline => t.cprOffline,
      CamProblem.relink => t.cprRelink,
      CamProblem.cloudDown => t.cprCloudDown,
      CamProblem.dataCap => t.cprDataCap,
      CamProblem.notSetUp => t.cprNotSetUp,
      CamProblem.liveLimit => t.cprLiveLimit,
      CamProblem.disabled => t.cprDisabled,
      CamProblem.server => t.cprServer,
      CamProblem.network => t.cprNetwork,
      CamProblem.unknown => null,
    };

/// True for the client's own English fallback ("Something went wrong (502)"),
/// which must never reach the screen.
bool isRawFallback(String msg) => msg.startsWith('Something went wrong (');

/// The line to show for a camera that could not be opened: the clear cause
/// when known, else the server's sentence (never the raw fallback), else
/// [otherwise].
String cameraFailText(AppLocalizations t, Object e, {required String otherwise}) {
  final known = camProblemText(t, camProblemOf(e));
  if (known != null) return known;
  if (e is ApiException && e.message.isNotEmpty && !isRawFallback(e.message)) return e.message;
  return otherwise;
}
