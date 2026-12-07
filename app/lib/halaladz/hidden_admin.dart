// hidden-admin (owner 7 Dec): a manager of an official profile (e.g. the
// HalalAdz Team) stays a HIDDEN admin of its community with their personal
// account. The server refuses that account's writes in the community's group
// chats (post, react, vote, call, "seen", join) with
// 403 {"detail": "use_official_profile"}. The app treats that answer as a
// state, not an error: no retry loop, and the composer is replaced by a short
// note that says how to post (switch to the official profile).
import '../api.dart';

/// The server's refusal code for a hidden admin's personal account.
const String kUseOfficialProfile = 'use_official_profile';

/// True when [e] is the hidden-admin refusal (403 use_official_profile).
bool isUseOfficialProfile(Object e) =>
    e is ApiException &&
    e.status == 403 &&
    (e.message == kUseOfficialProfile || e.reason == kUseOfficialProfile);
