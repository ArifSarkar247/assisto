import 'dart:convert';

import 'package:flutter/foundation.dart';

import '../api.dart';
import '../crypto/identity_vault.dart';
import '../models.dart';
import '../security/secret_store.dart';

/// hzteam (owner order 6 Dec) — ACCOUNT SWITCH to a managed official profile
/// (e.g. "HalalAdz Team") on the manager's OWN phone.
///
/// Server: POST managed/switch gives a 4-hour session for the profile
/// (core/managed_profiles.py — no password, audit-logged, cannot touch
/// security / money / push). The phone then runs as that account exactly
/// like a normal sign-in, so every part of the app (background isolates,
/// outbox, push handlers) reads ONE consistent account from [SecretStore].
///
/// E2E KEYS NEVER MIX: the phone keeps one identity slot (+ key ring) for the
/// signed-in account. On switch the personal identity is PARKED
/// (`<slot>@park`) and the profile's own identity (`<slot>@u<id>`, or a new
/// key on the first switch) moves in; switching back saves the profile's key
/// under `@u<id>` and restores the parked personal key. Each account keeps its
/// own key + history; neither is ever published for the other account.
/// Crash-safe order + [repair] at start: if the parked personal key is found
/// in the live slot while "switched", the switch back is completed.
class ManagedSwitch {
  ManagedSwitch({SecretStore? store, IdentityVault? vault})
      : _store = store,
        _vault = vault;

  static ManagedSwitch instance = ManagedSwitch();

  final SecretStore? _store;
  final IdentityVault? _vault;
  SecretStore get _s => _store ?? SecretStore.instance;
  IdentityVault get _v => _vault ?? IdentityVault.instance;

  static const kActive = 'mgd_active_v1'; // {profile_id, name, expires_at}
  static const kParkToken = 'mgd_park_token_v1';
  static const slots = [IdentityVault.slot, IdentityVault.ringSlot];

  /// Non-null while this phone acts as a managed profile.
  final ValueNotifier<ManagedActive?> active = ValueNotifier<ManagedActive?>(null);

  bool get isActive => active.value != null;

  /// Profiles this account may act as (cached per app run; [] on error).
  List<Map<String, dynamic>>? _profiles;
  List<Map<String, dynamic>> get profilesCached => _profiles ?? const [];

  /// App start: read the switched state; finish an interrupted switch back.
  /// Returns true when a repair restored the personal account's token.
  Future<bool> load() async {
    final raw = await _s.read(kActive);
    if (raw == null) {
      active.value = null;
      return false;
    }
    try {
      active.value = ManagedActive.fromJson(
          (jsonDecode(raw) as Map).cast<String, dynamic>());
    } catch (_) {
      active.value = null;
    }
    return repair();
  }

  /// The parked personal identity sits in the live slot while "switched" →
  /// the switch back was cut short: complete it (token + flags). Also when
  /// the flag is unreadable or the parked token is gone.
  Future<bool> repair() async {
    if (await _s.read(kActive) == null) return false;
    final park = await _s.read('${IdentityVault.slot}@park');
    final live = await _s.read(IdentityVault.slot);
    final parkedToken = await _s.read(kParkToken);
    final broken = active.value == null || parkedToken == null;
    if (!broken && (park == null || live == null || park != live)) return false;
    if (parkedToken != null) await _s.write('token', parkedToken);
    for (final slot in slots) {
      final p = await _s.read('$slot@park');
      if (p != null) await _s.write(slot, p);
    }
    await _clearFlags();
    _v.forgetCached();
    active.value = null;
    return parkedToken != null;
  }

  Future<List<Map<String, dynamic>>> profiles(ApiClient api,
      {bool force = false}) async {
    if (_profiles != null && !force) return _profiles!;
    try {
      final r = await api.getJson('/managed/profiles');
      _profiles = ((r['profiles'] ?? const []) as List)
          .whereType<Map>()
          .map((m) => m.cast<String, dynamic>())
          .toList();
    } catch (_) {
      _profiles = const [];
    }
    return _profiles!;
  }

  /// Step 1 (network, nothing local changes): ask the server for the
  /// managed session. Null on refusal / offline.
  Future<({String token, AppUser user, DateTime? expiresAt})?> requestSwitch(
      ApiClient api, int profileId) async {
    try {
      final r = await api.postJson('/managed/switch', {'profile_id': profileId});
      final tok = '${r['token'] ?? ''}';
      if (tok.isEmpty || r['user'] is! Map) return null;
      return (
        token: tok,
        user: AppUser.fromJson((r['user'] as Map).cast<String, dynamic>()),
        expiresAt: DateTime.tryParse('${r['expires_at'] ?? ''}'),
      );
    } catch (_) {
      return null;
    }
  }

  /// Step 2 (local): park the personal token + identity, move the profile's
  /// own identity in. Call [ManagedSwitchHost.adopt] right after.
  Future<void> enter({
    required String personalToken,
    required int profileId,
    required String profileName,
    DateTime? expiresAt,
  }) async {
    // 1) park (copy) the personal identity + token
    for (final slot in slots) {
      final cur = await _s.read(slot);
      if (cur != null) {
        await _s.write('$slot@park', cur);
      } else {
        await _s.delete('$slot@park');
      }
    }
    await _s.write(kParkToken, personalToken);
    final a = ManagedActive(
        profileId: profileId, name: profileName, expiresAt: expiresAt);
    await _s.write(kActive, jsonEncode(a.toJson()));
    // 2) the profile's own identity (or none -> a NEW key is made + published
    //    for the profile on adopt). Never the personal key.
    for (final slot in slots) {
      final mine = await _s.read('$slot@u$profileId');
      if (mine != null) {
        await _s.write(slot, mine);
      } else {
        await _s.delete(slot);
      }
    }
    _v.forgetCached();
    active.value = a;
  }

  /// Local switch back: keep the profile's identity for next time, restore
  /// the personal identity + token. Returns the personal token (null when
  /// nothing was parked). The caller adopts it and tells the server.
  Future<String?> leave() async {
    final a = active.value;
    if (a != null) {
      for (final slot in slots) {
        final cur = await _s.read(slot);
        if (cur != null) await _s.write('$slot@u${a.profileId}', cur);
      }
    }
    for (final slot in slots) {
      final p = await _s.read('$slot@park');
      if (p != null) {
        await _s.write(slot, p);
      } else {
        await _s.delete(slot);
      }
    }
    final tok = await _s.read(kParkToken);
    if (tok != null) await _s.write('token', tok);
    await _clearFlags();
    _v.forgetCached();
    active.value = null;
    return tok;
  }

  Future<void> _clearFlags() async {
    await _s.delete(kActive);
    await _s.delete(kParkToken);
    for (final slot in slots) {
      await _s.delete('$slot@park');
    }
  }

  /// Tell the server the managed session is over (best effort, own client).
  static Future<void> revokeOnServer(String? managedToken) async {
    if (managedToken == null || managedToken.isEmpty) return;
    try {
      await ApiClient.detached(managedToken)
          .postJson('/managed/back', const {})
          .timeout(const Duration(seconds: 8));
    } catch (_) {}
  }
}

class ManagedActive {
  final int profileId;
  final String name;
  final DateTime? expiresAt;
  const ManagedActive(
      {required this.profileId, required this.name, this.expiresAt});

  factory ManagedActive.fromJson(Map<String, dynamic> j) => ManagedActive(
        profileId: int.parse('${j['profile_id']}'),
        name: '${j['name'] ?? ''}',
        expiresAt: DateTime.tryParse('${j['expires_at'] ?? ''}'),
      );

  Map<String, dynamic> toJson() => {
        'profile_id': profileId,
        'name': name,
        if (expiresAt != null) 'expires_at': expiresAt!.toIso8601String(),
      };
}
