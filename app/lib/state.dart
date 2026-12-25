import 'feature_flags.dart' show FeatureFlags; // feature-flags
import 'notiflisten/ai_reply_notif.dart' show AiReplyNotifService; // ai-reply-notif
import 'dart:async';
import 'dart:math';
import 'package:flutter/material.dart' show ThemeMode, Locale;
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart' show AppLifecycleListener; // offline1st
import 'package:shared_preferences/shared_preferences.dart';

import 'api.dart';
import 'home_api.dart';
import 'db.dart';
import 'models.dart';
import 'sync_repo.dart';
import 'reminders/reminder_alarms.dart' show ReminderAlarms; // remmeter
import 'reminders/reminder_actions.dart' show ReminderActions; // remnotes
import 'reminders/reminder_freshness.dart'; // proof-notif
import 'notifications.dart' show Notifications; // remnotes
import 'background.dart';
import 'push/push_service.dart';
import 'security/secret_store.dart';
import 'services/error_report.dart';
import 'services/own_device_guard.dart'; // grab-guard
import 'family_sos/sos_numbers_sync.dart'; // sos-numbers
import 'crypto/e2e.dart';
import 'crypto/key_service.dart';
import 'crypto/identity_vault.dart';
import 'vault/vault_e2e.dart' show VaultE2E;
import 'vault/vault_offline.dart' show VaultOffline;
import 'vault/vault_temp.dart' show VaultTemp;
import 'halaladz/managed_switch.dart'; // hzteam
import 'perf/perf_marks.dart'; // faststart: startup step marks (CI-only define)
import 'offline/net_status.dart'; // offline1st
import 'offline/net_switch.dart'; // netswitch
import 'calls/call_native.dart' show CallNative; // netswitch
import 'crypto/plain_cache.dart'; // linkchan
import 'messaging/preview_cache.dart'; // linkchan
import 'offline/offline_store.dart'; // offline1st
import 'dart:io' show Platform; // offline1st
import 'services/khata_offline.dart' show KhataOffline; // proof-ledger
import 'services/cashbox_offline.dart' show CashboxOffline; // proof-ledger
import 'screens/mess/mess_store.dart' show MessOutbox; // proof-ledger
import 'voice/va_wake.dart' show VaWake; // e2e-19-54: sign-out stops Hey Assisto

class AppState extends ChangeNotifier {
  ApiClient api = ApiClient(); // non-final so tests/previews can inject a fake
  final LocalDb db = LocalDb.instance;

  bool loading = true;
  bool syncing = false;
  bool online = true;
  String? lastError;

  // --- app-wide preferences (theme + language) ---
  ThemeMode themeMode = ThemeMode.system;
  Locale? locale; // null => first-launch not chosen yet / follow default
  bool onboarded = true; // shown once on first login

  void markOnboarded() {
    onboarded = true;
    notifyListeners();
  }

  Future<void> setThemeMode(ThemeMode m) async {
    themeMode = m;
    await Settings.setString('theme_mode', m.name);
    notifyListeners();
  }

  // Why the first-run language gate could come back on every launch: the
  // choice lived ONLY in SharedPreferences, and every read/write failure was
  // swallowed. If that store fails on a device (the login token, in secure
  // storage, survived), locale stayed null at each cold start → gate again.
  // Now the choice is kept in THREE places — SharedPreferences, secure storage
  // and the user's server profile — and any one of them is enough.
  static const _localeKey = 'locale';
  static const _ioTimeout = Duration(seconds: 3);

  /// Last local-storage failure (sent once as a diagnostic when logged in).
  String? prefsError;

  Future<void> setLocale(Locale? l, {bool syncServer = true}) async {
    locale = l;
    api.lang = l?.languageCode;
    // Advance the UI IMMEDIATELY. The chosen language is already live in memory,
    // so the first-run gate (locale == null) clears right away and "Continue"
    // always works — even offline or if local storage is slow/unavailable.
    // Persistence is best-effort and must NEVER block or throw past this point;
    // a hung/failing SharedPreferences write used to freeze the language screen
    // (notifyListeners sat behind the await, so the tap did nothing).
    notifyListeners();
    final code = l?.languageCode ?? '';
    try {
      await Settings.setString(_localeKey, code).timeout(_ioTimeout);
    } catch (e) {
      prefsError ??= 'prefs write locale: $e';
    }
    try {
      await SecretStore.instance.write(_localeKey, code).timeout(_ioTimeout);
    } catch (e) {
      prefsError ??= 'secure write locale: $e';
    }
    if (syncServer) unawaited(_pushLanguageToServer());
  }

  /// Keep the server profile in step with the local choice (best-effort).
  Future<void> _pushLanguageToServer() async {
    final code = locale?.languageCode;
    final u = user;
    if (code == null || u == null || api.token == null) return;
    if (u.language == code) return;
    try {
      user = await api.updateProfile({'language': code});
    } catch (_) {/* offline — the next launch/login retries */}
  }

  /// After the profile loads: a phone with no saved choice (new phone,
  /// reinstall, or broken local storage) takes the server language, so a
  /// logged-in user never sees the gate. A local choice made on this phone
  /// (e.g. at the gate just before logging in) is pushed to the server.
  Future<void> reconcileLanguage() async {
    final server = user?.language;
    if (server != 'bn' && server != 'en') return;
    if (locale == null) {
      await setLocale(Locale(server!), syncServer: false);
    } else if (locale!.languageCode != server) {
      await _pushLanguageToServer();
    }
  }

  Future<String?> _readLocale() async {
    try {
      final v = await Settings.getString(_localeKey).timeout(_ioTimeout);
      if (v != null && v.isNotEmpty) return v;
    } catch (e) {
      prefsError ??= 'prefs read locale: $e';
    }
    try {
      final v = await SecretStore.instance.read(_localeKey).timeout(_ioTimeout);
      if (v != null && v.isNotEmpty) {
        // heal the primary store when it lost the value
        unawaited(Settings.setString(_localeKey, v)
            .timeout(_ioTimeout)
            .catchError((_) {}));
        return v;
      }
    } catch (e) {
      prefsError ??= 'secure read locale: $e';
    }
    return null;
  }

  Future<void> _loadPrefs() async {
    // Each read is guarded on its own: one failing key must never wipe the
    // others (the old single try/catch around all of them lost the language).
    try {
      final tm = await Settings.getString('theme_mode').timeout(_ioTimeout);
      themeMode = ThemeMode.values.firstWhere(
        (m) => m.name == tm,
        orElse: () => ThemeMode.system,
      );
    } catch (e) {
      prefsError ??= 'prefs read theme: $e';
    }
    final lc = await _readLocale();
    if (lc != null) locale = Locale(lc);
    api.lang = locale?.languageCode;
    try {
      onboarded = await Settings.getBool('onboarded', false).timeout(_ioTimeout);
    } catch (e) {
      prefsError ??= 'prefs read onboarded: $e';
    }
    // Settings never throws now; keep reporting a broken store once.
    final se = Settings.lastError;
    if (se != null) prefsError ??= 'prefs read theme: $se';
  }

  // offline1st: every profile the server gives us is also kept on THIS phone
  // (encrypted, no_backup) so the next start opens signed in with no network.
  AppUser? _user;
  AppUser? get user => _user;
  set user(AppUser? u) {
    _user = u;
    OfflineStore.instance.currentUid = u?.id;
    if (u != null) unawaited(CachedSession.writeUser(u.toJson()));
  }

  /// offline1st: true while [user] came from this phone's cache and the
  /// server has not confirmed the session yet in this run.
  bool sessionFromCache = false;
  List<MemoryItem> memory = [];

  late final SyncedRepo reminders = SyncedRepo('reminder', 'reminders', api, db);
  late final SyncedRepo notes = SyncedRepo('note', 'notes', api, db);
  late final SyncedRepo todos = SyncedRepo('todo', 'todos', api, db);
  late final SyncedRepo accounts = SyncedRepo('account', 'accounts', api, db);
  late final SyncedRepo txns = SyncedRepo('txn', 'transactions', api, db);
  late final SyncedRepo budgets = SyncedRepo('budget', 'budgets', api, db);
  late final SyncedRepo loans = SyncedRepo('loan', 'loans', api, db);
  late final SyncedRepo goals = SyncedRepo('goal', 'goals', api, db);

  List<SyncedRepo> get _repos =>
      [reminders, notes, todos, accounts, txns, budgets, loans, goals];

  AppState() {
    for (final r in _repos) {
      r.addListener(notifyListeners);
    }
    // remmeter: every change to the reminder list re-syncs the phone's
    // alarms (stable ids, exact when allowed, cancel what is gone).
    reminders.addListener(syncReminderAlarms);
  }

  /// Re-sync the OS alarms with the reminder list (coalesced; no-op until
  /// local notifications are initialised). Called on start and resume too.
  void syncReminderAlarms() {
    // remnotes: notification buttons in the app's language; Done / Snooze
    // tapped while the app was closed are applied first (guarded).
    Notifications.actionLang = locale?.languageCode == 'en' ? 'en' : 'bn';
    SyncedRepo.lang = Notifications.actionLang; // remhbar
    unawaited(ReminderActions.applyTo(reminders.items, reminders.update)
        .catchError((_) => 0));
    ReminderAlarms.request(() => reminders.items);
  }

  void _syncAll() {
    for (final r in _repos) {
      r.sync();
    }
  }

  /// proof-notif: the reminder list re-syncs while the app is open (push,
  /// resume, every 10 min in front) so reminders made elsewhere get their
  /// phone alarm without a restart. See reminder_freshness.dart.
  late final ReminderFreshness reminderFresh =
      ReminderFreshness(sync: () => reminders.sync());

  /// Re-fetch the reminder list (throttled unless [force]). Never throws.
  void refreshReminders({bool force = false}) {
    if (!loggedIn) return;
    unawaited(reminderFresh.kick(force: force));
  }

  Future<bool> undoLast() async {
    final ok = await api.undo();
    if (ok) {
      _syncAll();
    }
    return ok;
  }

  bool get loggedIn => api.token != null && user != null;

  // ---------- dl1: signed in during an account-deletion grace period ----------
  /// Set right after a sign-in when the account has a PENDING deletion: the
  /// root then shows the grace screen ("Restore account" / "Delete now and
  /// start fresh") before anything else. Null = nothing pending.
  DateTime? deletionGraceAt;

  /// Whether "Delete now and start fresh" will also ask for an SMS code
  /// (server: SMS connected + a BD mobile on the account).
  bool deletionGraceOtp = false;

  /// Best-effort: never blocks or fails a sign-in.
  Future<void> _checkDeletionGrace() async {
    deletionGraceAt = null;
    deletionGraceOtp = false;
    try {
      final st = await api
          .accountDeleteStatus()
          .timeout(const Duration(seconds: 8));
      if ('${st['state']}' == 'pending') {
        deletionGraceAt =
            DateTime.tryParse('${st['effective_at']}')?.toLocal() ??
                DateTime.now();
        deletionGraceOtp = st['otp_required'] == true;
      }
    } catch (_) {}
  }

  /// The user restored the account: leave the grace screen and continue
  /// into the app.
  void clearDeletionGrace() {
    deletionGraceAt = null;
    deletionGraceOtp = false;
    notifyListeners();
  }

  /// "Delete now and start fresh" succeeded: the old account is gone on the
  /// server, so drop its local data and adopt the new, empty account.
  Future<void> adoptFreshAccount(String token, AppUser fresh) async {
    try {
      await db.clearAll();
      for (final r in _repos) {
        await r.clear();
      }
    } catch (_) {}
    memory = [];
    deletionGraceAt = null;
    deletionGraceOtp = false;
    await adoptSession(token, fresh, checkGrace: false);
  }

  Future<void> init() async {
    // Startup must ALWAYS finish (loading=false) even if storage/db/network
    // misbehave — otherwise the app hangs on the splash spinner. Each piece is
    // guarded independently so one failure never blocks the rest.
    PerfMarks.once('init_begin'); // faststart
    try {
      await _loadPrefs();
    } catch (_) {}
    PerfMarks.once('init_prefs'); // faststart
    // feature-flags: last known visible-feature set (offline = last known;
    // first run = registry defaults), then a background refresh.
    try {
      await FeatureFlags.instance.load();
    } catch (_) {}
    PerfMarks.once('init_flags'); // faststart
    String? t;
    try {
      // hzteam: switched to a managed profile? (finishes a cut-short
      // switch back before the token is read)
      try {
        await ManagedSwitch.instance.load();
      } catch (_) {}
      t = await SecretStore.instance.read('token');
      api.token = t;
    } catch (_) {}
    PerfMarks.once('init_token'); // faststart
    try {
      // faststart: the 9 local reads run together (one wait, not nine
      // platform round trips in a row — ~100-150 ms on a 2 GB phone)
      await Future.wait<void>([
        db.allMemory().then((m) => memory = m),
        for (final r in _repos) r.load(),
      ]);
    } catch (_) {}
    PerfMarks.once('init_db'); // faststart
    _wireNetStatus(); // offline1st
    if (t != null) {
      // offline1st (owner order 10 Nov): open on THIS phone's copy of the
      // profile — never wait for the network, a token refresh or remote
      // config. /me runs in the background; only a real server "revoked"
      // (401 with the server's JSON answer) signs out, never "offline".
      final cached = await CachedSession.readUser();
      AppUser? cu;
      try {
        if (cached != null) cu = AppUser.fromJson(cached);
      } catch (_) {
        cu = null;
      }
      if (cu != null) {
        _user = cu;
        OfflineStore.instance.currentUid = cu.id;
        sessionFromCache = true;
        unawaited(_refreshSession());
      } else {
        // First start after an update from a build without the cache: one
        // SHORT bounded wait for /me (online it answers well inside it).
        await _refreshSession(timeout: const Duration(milliseconds: 1500));
        // offline2: no answer (offline, slow network, server down) is not
        // a sign-out — open Home on a MINIMAL profile and refresh quietly.
        // Only a real 401 with the server's JSON (handled above) logs out.
        if (_user == null && api.token != null) {
          _user = await minimalUser(lang: locale?.languageCode);
          final mid = _user!.id;
          OfflineStore.instance.currentUid = mid == 0 ? null : mid;
          sessionFromCache = true;
          if (!_refreshing) unawaited(_refreshSession());
        }
      }
    }
    PerfMarks.once('init_auth'); // faststart: after the /me wait (if any)
    loading = false;
    notifyListeners();
    unawaited(FeatureFlags.instance.refreshWith(api)); // feature-flags
    // proof-ledger: money typed offline (khata, cashbox, mess) goes up by
    // itself a few seconds after the app opens signed in — before, it waited
    // until the owner happened to open that one screen again.
    if (api.token != null && !Platform.environment.containsKey('FLUTTER_TEST')) {
      Timer(const Duration(seconds: 4), () => unawaited(_syncMoneyOutboxes()));
    }
    // Tell us (once per launch) when local storage misbehaves on a device, so
    // a real root cause shows up in the server log instead of being swallowed.
    final pe = prefsError;
    if (pe != null && loggedIn) {
      unawaited(api.reportStartupCrash('[prefs] $pe').catchError((_) {}));
    }
  }

  /// offline1st: confirm the session with the server and refresh the
  /// profile, quietly. Offline / server down -> keep the cached profile (the
  /// app stays usable) and retry when the network is back. Never throws.
  Future<void> _refreshSession({Duration? timeout}) async {
    if (api.token == null || _refreshing) return;
    _refreshing = true;
    try {
      final f = api.me();
      final fresh = await (timeout == null ? f : f.timeout(timeout));
      user = fresh;
      sessionFromCache = false;
      online = true;
      if (!_managed) unawaited(OwnDeviceGuard.rememberUser(fresh.id)); // grab-guard
      await reconcileLanguage();
      if (!_startedOnline) {
        _startedOnline = true;
        // perf2gb: the memory sync (pending uploads + a full server list)
        // never holds the cold start. sync() never throws.
        unawaited(sync());
        _syncAll();
        reminderFresh.startPeriodic(); // proof-notif
        // sos-numbers (P0): the family's emergency numbers on this phone
        if (!_managed) unawaited(SosNumbersSync.sync(api));
        // Background poller must never block or crash startup.
        unawaited(Background.start());
      }
    } catch (e) {
      if (isRevoked(e)) {
        await _clearSession();
      } else {
        SosNumbersSync.noteOffline(); // sos-numbers
        online = false;
      }
    } finally {
      _refreshing = false;
    }
    if (!loading) notifyListeners();
  }

  /// offline2: the profile used when a session token exists but this phone
  /// has no cached profile yet (first start after an app update, offline).
  /// The id is the account this phone last confirmed (grab-guard keeps it;
  /// 0 when unknown); everything else is a neutral default until /me
  /// answers. Never written to the profile cache.
  @visibleForTesting
  static Future<AppUser> minimalUser({String? lang}) async {
    var id = 0;
    try {
      final p = await SharedPreferences.getInstance().timeout(_ioTimeout);
      id = p.getInt('own_guard_uid') ?? 0;
    } catch (_) {}
    return AppUser(
        id: id, name: '', autonomyLevel: 2, language: lang == 'en' ? 'en' : 'bn');
  }

  bool _refreshing = false;
  DateTime? _authCheckAt; // linkchan
  bool _startedOnline = false;
  bool _netWired = false;
  // ignore: unused_field
  AppLifecycleListener? _netLife;

  /// offline1st: a REAL server sign-out — 401 carrying the server's own JSON
  /// answer (DRF `{"detail": ...}`: token revoked, account blocked/deleted).
  /// A 401 page from a Wi-Fi login portal or proxy is not that.
  static bool isRevoked(Object e) =>
      e is ApiException && e.status == 401 && e.body != null;

  void _wireNetStatus() {
    if (_netWired) return;
    _netWired = true;
    final ns = NetStatus.instance;
    // The tiny /health probe only runs while offline (never in unit tests:
    // a pending timer would fail them).
    if (!Platform.environment.containsKey('FLUTTER_TEST')) {
      ns.probe = () => api.health();
      // netswitch: the default network is watched for the life of the app
      // (not only in a call): a new network drops every HTTP pool's old
      // sockets and re-sends a safety request (SOS) caught in flight
      try {
        NetSwitch.instance.attach(CallNative.networkChanges());
      } catch (_) {}
      try {
        // probe only while the app is on screen (no background data/battery)
        _netLife = AppLifecycleListener(onResume: ns.resume, onPause: ns.pause);
      } catch (_) {}
    }
    ns.online.addListener(() {
      final on = ns.online.value;
      if (online == on) return;
      online = on;
      notifyListeners();
    });
    // linkchan (row 50): a 401 on ANY call with this session's token (the
    // My Circle poll runs every few seconds) -> confirm with /me; a server
    // "revoked" signs this phone out NOW (e.g. the main phone logged this
    // linked phone out) instead of at the next app start. At most one
    // check per 10 s; a 401 for an old / other token is ignored.
    ns.onAuthRejected = (auth) {
      final tok = api.token;
      if (tok == null || auth != 'Token $tok') return;
      final now = DateTime.now();
      final last = _authCheckAt;
      if (last != null && now.difference(last) < const Duration(seconds: 10)) return;
      _authCheckAt = now;
      unawaited(_refreshSession());
    };
    ns.onBackOnline(() {
      // back online: confirm the session (a revoked one signs out NOW) and
      // sync what waited.
      if (api.token != null) unawaited(_refreshSession());
      unawaited(_syncMoneyOutboxes()); // proof-ledger
    });
  }

  /// proof-ledger: send what waited on the phone. Each outbox is
  /// single-flight and idempotent on its client_id (the server books an id
  /// at most once), so a call racing a screen's own sync is harmless. Reads
  /// local prefs only when nothing is pending — no network at all.
  bool _moneySyncing = false;
  Future<void> _syncMoneyOutboxes() async {
    if (_moneySyncing || api.token == null) return;
    _moneySyncing = true;
    try {
      try {
        if ((await KhataOffline.all()).any((o) => o.isPending)) await KhataOffline.sync(api);
      } catch (e) {
        reportNonFatal('money.sync.khata', e);
      }
      try {
        if ((await CashboxOffline.all()).any((o) => o.isPending)) {
          await CashboxOffline.sync(api);
        }
      } catch (e) {
        reportNonFatal('money.sync.cashbox', e);
      }
      try {
        if (await MessOutbox.pending() > 0) await MessOutbox.flush(api);
      } catch (e) {
        reportNonFatal('money.sync.mess', e);
      }
    } finally {
      _moneySyncing = false;
    }
  }

  /// speed359: completes once [initLite] has read the session token from
  /// secure storage (before GET /me) — the bubble then fetches its chat
  /// (identity + Circle row) side by side with /me instead of after it.
  final Completer<void> _liteTokenRead = Completer<void>();
  Future<void> get liteTokenRead => _liteTokenRead.future;

  /// bubbles (owner 2 Nov): the floating chat window's OWN engine needs only
  /// language/theme prefs, the session token and who is signed in. No local
  /// db, no sync, no background poller, never clears the session on a 401
  /// (the main app owns all of that). Always finishes (loading=false).
  Future<void> initLite() async {
    try {
      await _loadPrefs();
    } catch (_) {}
    try {
      api.token = await SecretStore.instance.read('token');
    } catch (_) {}
    // speed359: the bubble starts fetching its chat now, while GET /me runs
    if (!_liteTokenRead.isCompleted) _liteTokenRead.complete();
    if (api.token != null) {
      try {
        user = await api.me();
      } catch (_) {
        online = false;
      }
    }
    loading = false;
    notifyListeners();
  }

  // ---------- auth ----------
  Future<void> register({
    required String name,
    String? phone,
    String? email,
    required String password,
    String? otpProof,
  }) async {
    final res = await api.register(
        name: name,
        phone: phone,
        email: email,
        password: password,
        otpProof: otpProof);
    await _finishSignIn(res.token, res.user);
  }

  Future<void> login(
      {required String identifier, required String password}) async {
    final res = await api.login(identifier: identifier, password: password);
    await _finishSignIn(res.token, res.user);
  }

  /// recovery: the server rotated THIS phone's session (password change /
  /// "sign out of all other devices" from an older-build token).
  Future<void> replaceToken(String token) async {
    if (token.isEmpty) return;
    api.token = token;
    if (!await SecretStore.instance.write('token', token)) {
      reportNonFatal('auth.token_write', SecretStore.instance.lastError);
    }
  }

  /// o1-otp: adopt a session issued by a non-password sign-in (OTP login).
  /// [checkGrace] false = the start-fresh flow (dl1), already decided.
  Future<void> adoptSession(String token, AppUser signedIn,
          {bool checkGrace = true}) =>
      _finishSignIn(token, signedIn, checkGrace: checkGrace);

  /// Shared post-sign-in steps. The token goes to the app-sandbox
  /// [SecretStore] (never fails because of the Keystore), and sign-in is not
  /// done until our E2E public key is on the server (owner rule 22 Oct).
  Future<void> _finishSignIn(String token, AppUser signedIn,
      {bool checkGrace = true}) async {
    api.token = token;
    user = signedIn;
    sessionFromCache = false; // offline1st
    _startedOnline = true; // offline1st: the steps below start sync + poller
    // hzteam: while acting as a managed profile, this phone's anti-theft
    // guard and SOS numbers stay the PERSONAL account's (never the team's)
    if (!_managed) unawaited(OwnDeviceGuard.rememberUser(signedIn.id)); // grab-guard
    if (!await SecretStore.instance.write('token', token)) {
      reportNonFatal('auth.token_write', SecretStore.instance.lastError);
    }
    if (checkGrace) await _checkDeletionGrace();
    // feature-flags: this account's set (owner / tester preview included).
    unawaited(FeatureFlags.instance.refreshWith(api, force: true));
    // sos-numbers (P0): SOS call / SMS has the family's numbers right away
    if (!_managed) unawaited(SosNumbersSync.sync(api));
    await _publishIdentityKey();
    await reconcileLanguage();
    unawaited(Background.start());
    await sync();
    _syncAll();
    reminderFresh.startPeriodic(); // proof-notif
    notifyListeners();
  }

  /// Create (if needed) and upload the E2E public key, with retry. If the
  /// network keeps failing, the key service carries on with its backoff and
  /// every app start publishes again — never a silent empty identity.
  Future<void> _publishIdentityKey() async {
    const waits = [Duration(seconds: 1), Duration(seconds: 2), Duration(seconds: 4)];
    for (var attempt = 0; attempt <= waits.length; attempt++) {
      try {
        final id = await IdentityVault.instance.get();
        await api.postJson('/circle/keys', {
          'public_key': id.publicKeyB64,
          'key_id': id.keyId,
          'scheme': SoftwareE2E().scheme,
        }).timeout(const Duration(seconds: 8));
        return;
      } catch (e) {
        reportNonFatal('auth.key_publish', e);
        if (attempt < waits.length) await Future<void>.delayed(waits[attempt]);
      }
    }
    unawaited(KeyService.instance
        .publish((p, b) => api.postJson(p, b), reason: 'login'));
  }

  /// Local sign-out ALWAYS completes and the login screen shows at once —
  /// on every phone, even when the network or the Keystore hangs (owner bug:
  /// logout did nothing on OPPO). Server + push cleanup run afterwards in the
  /// background, each step time-boxed and independent.
  Future<void> logout() async {
    // hzteam: "sign out" while acting as a managed profile = switch back
    if (_managed && await switchBackFromManaged()) return;
    final oldToken = api.token;
    await _signOutLocally();
    unawaited(_serverSignOut(oldToken));
  }

  /// Uses its OWN client carrying the old token, so the app's shared client
  /// never gets a signed-out token back.
  Future<void> _serverSignOut(String? oldToken) async {
    if (oldToken == null) return;
    final cleanup = ApiClient.detached(oldToken);
    try {
      await PushService.instance
          .onLogout(api: cleanup)
          .timeout(const Duration(seconds: 8));
    } catch (e) {
      reportNonFatal('logout.push', e);
    }
    try {
      await cleanup.logout().timeout(const Duration(seconds: 8));
    } catch (e) {
      reportNonFatal('logout.server', e);
    }
  }

  /// Clear this phone's session + local data. Every step is independent and
  /// time-boxed; the UI is told first so the login screen appears at once.
  Future<void> _signOutLocally() async {
    final oldUid = _user?.id; // offline1st
    api.token = null;
    _user = null;
    sessionFromCache = false;
    _startedOnline = false;
    unawaited(OwnDeviceGuard.forget()); // grab-guard
    deletionGraceAt = null;
    deletionGraceOtp = false;
    memory = [];
    FeatureFlags.instance.forgetUser(); // feature-flags
    notifyListeners();
    await _step('logout.token', SecretStore.instance.delete('token'));
    // sos-numbers: the next account never texts this account's family
    await _step('logout.sos_numbers', SosNumbersSync.clear());
    // offline1st: the cached profile + this account's offline copies go too
    await _step('logout.offline_me', CachedSession.clear());
    await _step('logout.offline', OfflineStore.instance.clearAccount(oldUid));
    await _step('logout.background', Background.stop());
    await _step('logout.aireply', AiReplyNotifService.signOut()); // ai-reply-notif
    // e2e-19-54 (privacy): "Hey Assisto" never keeps the mic on after sign-out
    await _step('logout.wake', VaWake.signOut());
    // rel-39: the vault's document key leaves memory, this account's offline
    // copies (titles, numbers, files) never show to the next account on this
    // phone, and no plaintext share/view copy is left in the cache
    VaultE2E.instance.lock();
    await _step('logout.vault', VaultOffline.instance.removeAll());
    VaultOffline.instance.resetCache();
    await _step('logout.vault_tmp', VaultTemp.sweep());
    await _step('logout.db', db.clearAll());
    await _step('logout.local', Settings.removePrefixed(kAccountLocalPrefixes));
    for (final r in _repos) {
      await _step('logout.repo', r.clear());
    }
    notifyListeners();
  }

  Future<void> _step(String where, Future<void> f) async {
    try {
      await f.timeout(const Duration(seconds: 2));
    } catch (e) {
      reportNonFatal(where, e);
    }
  }

  Future<void> _clearSession() async {
    // hzteam: the managed session ended (4 h expiry / removed) -> back to the
    // personal account on this phone, never a full sign-out.
    if (_managed && await switchBackFromManaged()) return;
    final oldUid = _user?.id;
    await _signOutLocally();
    // linkchan (row 50): the SERVER ended this sign-in (e.g. the main phone
    // logged this linked phone out) -> no decrypted message text stays on
    // the phone (the chat pages went with _signOutLocally).
    await _step('revoked.plain', PlainCache.instance.forget(oldUid));
    await _step('revoked.preview', PreviewCache.instance.clearAll());
  }

  // ------------------------------------------------ hzteam: account switch
  bool get _managed => ManagedSwitch.instance.isActive;

  /// Act as the managed official profile [profileId] (server-checked).
  /// False (nothing changed) when refused or offline.
  Future<bool> switchToManaged(int profileId, String name) async {
    final personal = api.token;
    if (personal == null || _managed) return false;
    final ms = ManagedSwitch.instance;
    final res = await ms.requestSwitch(api, profileId);
    if (res == null) return false;
    await ms.enter(
        personalToken: personal,
        profileId: profileId,
        profileName: res.user.name.isNotEmpty ? res.user.name : name,
        expiresAt: res.expiresAt);
    await _swapLocally(res.token, res.user);
    return true;
  }

  /// One tap back to the personal account. False when nothing was parked.
  Future<bool> switchBackFromManaged() async {
    final managedToken = api.token;
    final personal = await ManagedSwitch.instance.leave();
    if (personal == null) return false;
    unawaited(ManagedSwitch.revokeOnServer(managedToken));
    AppUser? me;
    try {
      me = await ApiClient.detached(personal)
          .me()
          .timeout(const Duration(seconds: 8));
    } catch (_) {
      me = null;
    }
    me ??= await minimalUser(lang: locale?.languageCode);
    await _swapLocally(personal, me);
    return true;
  }

  /// Change the signed-in account on THIS phone without a server sign-out:
  /// this account's local copies go (like sign-out), the other is adopted.
  Future<void> _swapLocally(String token, AppUser next) async {
    final oldUid = _user?.id;
    memory = [];
    FeatureFlags.instance.forgetUser();
    await _step('swap.offline_me', CachedSession.clear());
    await _step('swap.offline', OfflineStore.instance.clearAccount(oldUid));
    await _step('swap.background', Background.stop());
    await _step('swap.aireply', AiReplyNotifService.signOut());
    await _step('swap.db', db.clearAll());
    await _step('swap.local', Settings.removePrefixed(kAccountLocalPrefixes));
    for (final r in _repos) {
      await _step('swap.repo', r.clear());
    }
    await _finishSignIn(token, next, checkGrace: false);
  }

  Future<void> deleteAccount() async {
    // The server must accept the deletion first (that can fail — the caller
    // shows the honest error); after that the local wipe always completes.
    await api.deleteAccount().timeout(const Duration(seconds: 20));
    await _signOutLocally();
  }


  /// Patch profile fields (safety settings, elderly mode, etc.) via /me.
  /// Returns false when the server did not take the change (q1-seams: callers
  /// that show a setting as saved must check this — it used to be swallowed).
  Future<bool> saveProfile(Map<String, dynamic> fields) async {
    try {
      user = await api.updateProfile(fields);
      notifyListeners();
      return true;
    } catch (_) {
      return false;
    }
  }

  /// Adopt an authoritative user returned by the backend (e.g. after the
  /// profile editor saves) so every surface that reads [user] — the Settings
  /// profile card, avatars — refreshes immediately without a second upload.
  void setUser(AppUser u) {
    user = u;
    notifyListeners();
  }

  Future<void> setAutonomy(int level) async {
    final prev = user;
    if (prev == null) return;
    try {
      user = await api.updateProfile({'autonomy_level': level});
    } catch (_) {
      // keep local optimistic value offline
      user = AppUser(
          id: prev.id,
          name: prev.name,
          phone: prev.phone,
          email: prev.email,
          autonomyLevel: level,
          language: prev.language,
          photoUrl: prev.photoUrl,
          isFounder: prev.isFounder,
          founderSince: prev.founderSince,
          founderPremiumUntil: prev.founderPremiumUntil);
    }
    notifyListeners();
  }

  // ---------- memory (offline-first) ----------
  String _newId() =>
      '${DateTime.now().microsecondsSinceEpoch}-${Random().nextInt(1 << 32)}';

  Future<void> addMemory(
      {required String title, String category = '', String detail = ''}) async {
    final m = MemoryItem(
      localId: _newId(),
      title: title,
      category: category,
      detail: detail,
      source: 'manual',
      updatedAt: DateTime.now(),
      pendingOp: 'create',
    );
    await db.upsert(m);
    memory = await db.allMemory();
    notifyListeners();
    await sync();
  }

  Future<void> editMemory(MemoryItem m,
      {required String title, String category = '', String detail = ''}) async {
    m.title = title;
    m.category = category;
    m.detail = detail;
    m.updatedAt = DateTime.now();
    m.pendingOp = m.pendingOp == 'create' ? 'create' : 'update';
    await db.upsert(m);
    memory = await db.allMemory();
    notifyListeners();
    await sync();
  }

  Future<void> removeMemory(MemoryItem m) async {
    if (m.serverId == null) {
      // never synced — just drop it
      await db.hardDelete(m.localId);
    } else {
      m.pendingOp = 'delete';
      await db.upsert(m);
    }
    memory = await db.allMemory();
    notifyListeners();
    await sync();
  }

  /// Push local pending changes, then pull the server set. Best-effort; silently
  /// stays offline-capable if the network is down.
  Future<void> sync() async {
    if (api.token == null || syncing) return;
    syncing = true;
    notifyListeners();
    try {
      for (final m in await db.pendingMemory()) {
        if (m.pendingOp == 'create') {
          final j = await api.createMemory(m.toServerJson());
          m.serverId = j['id'] as int;
          m.pendingOp = 'none';
          await db.upsert(m);
        } else if (m.pendingOp == 'update' && m.serverId != null) {
          await api.updateMemory(m.serverId!, m.toServerJson());
          m.pendingOp = 'none';
          await db.upsert(m);
        } else if (m.pendingOp == 'delete' && m.serverId != null) {
          await api.deleteMemory(m.serverId!);
          await db.hardDelete(m.localId);
        }
      }
      final server = await api.listMemory();
      final items = server
          .map((j) => MemoryItem(
                localId: 'srv-${j['id']}',
                serverId: j['id'] as int,
                category: (j['category'] ?? '') as String,
                title: (j['title'] ?? '') as String,
                detail: (j['detail'] ?? '') as String,
                source: (j['source'] ?? 'manual') as String,
                needsReview: (j['needs_review'] ?? false) as bool,
                updatedAt: DateTime.tryParse(
                        (j['updated_at'] ?? '') as String) ??
                    DateTime.now(),
                pendingOp: 'none',
              ))
          .toList();
      await db.replaceSynced(items);
      memory = await db.allMemory();
      online = true;
      lastError = null;
    } catch (e) {
      online = false;
      lastError = e.toString();
    } finally {
      syncing = false;
      notifyListeners();
    }
  }
}

/// Simple settings store (shared_preferences) for non-sensitive prefs.
///
/// m3-circle (owner bug "Phone Safety Check-up spins forever"): on real
/// release builds SharedPreferences.getInstance() THROWS (client crash log:
/// `PlatformException ... NoSuchMethodError ... SharedPreferencesApiRegistrar
/// .getAll`), and every screen that awaited a Settings read without its own
/// try/catch (Phone Safety's `_load`) never left its spinner. Settings now
/// NEVER throws and NEVER hangs: each call has a short timeout and falls back
/// to an in-memory copy for this app session. [degraded] says honestly that
/// values will not survive an app restart; [lastError] is reported once.
class Settings {
  /// Swappable for tests (simulate the device's broken / hanging store).
  @visibleForTesting
  static Future<SharedPreferences> Function() prefsProvider =
      SharedPreferences.getInstance;

  static const Duration _timeout = Duration(seconds: 3);
  static final Map<String, Object> _memory = {};

  /// True once the persistent store failed in this session.
  static bool degraded = false;

  /// The first storage error seen (for the startup crash report).
  static String? lastError;

  @visibleForTesting
  static void resetForTest() {
    _memory.clear();
    degraded = false;
    lastError = null;
    prefsProvider = SharedPreferences.getInstance;
    _hungCall = null;
    _hungFor = null;
  }

  // rel-55 (cold start): a store that HANGS used to cost the full timeout on
  // EVERY call — AppState.init alone reads theme, language, onboarded and the
  // feature flags one after another, so a hung store held the splash for
  // 12 s+. Once a call has timed out, later calls do not wait for that same
  // still-pending call again: they use the in-memory copy at once, and the
  // store is used again as soon as that call finally answers.
  static Future<SharedPreferences>? _hungCall;
  static Future<SharedPreferences> Function()? _hungFor;

  static Future<SharedPreferences?> _prefs() async {
    if (_hungCall != null && identical(_hungFor, prefsProvider)) {
      degraded = true;
      return null;
    }
    final provider = prefsProvider;
    final call = provider();
    try {
      return await call.timeout(_timeout);
    } catch (e) {
      if (e is TimeoutException) {
        _hungCall = call;
        _hungFor = provider;
        void clear() {
          if (identical(_hungCall, call)) {
            _hungCall = null;
            _hungFor = null;
          }
        }
        unawaited(call.then((_) => clear(), onError: (Object _) => clear()));
      }
      degraded = true;
      if (lastError == null) {
        // Release builds too: the CI launch smoke fails on this marker, so a
        // broken settings store can never ship silently again.
        // ignore: avoid_print
        print('ASSISTO_PREFS_FAIL $e');
      }
      lastError ??= '$e';
      return null;
    }
  }

  // The in-memory copy is ONLY a fallback for a store that failed; a healthy
  // store is always the source of truth (so a cleared store reads as empty).
  static Future<bool> getBool(String k, bool def) async {
    final p = await _prefs();
    if (p != null) {
      try {
        return p.getBool(k) ?? def;
      } catch (e) {
        lastError ??= '$e';
      }
    }
    final m = _memory[k];
    return m is bool ? m : def;
  }

  static Future<void> setBool(String k, bool v) async {
    _memory[k] = v;
    final p = await _prefs();
    if (p == null) return;
    try {
      await p.setBool(k, v).timeout(_timeout);
    } catch (e) {
      degraded = true;
      lastError ??= '$e';
    }
  }

  static Future<String?> getString(String k) async {
    final p = await _prefs();
    if (p != null) {
      try {
        return p.getString(k);
      } catch (e) {
        lastError ??= '$e';
      }
    }
    final m = _memory[k];
    return m is String ? m : null;
  }

  static Future<void> setString(String k, String v) async {
    _memory[k] = v;
    final p = await _prefs();
    if (p == null) return;
    try {
      await p.setString(k, v).timeout(_timeout);
    } catch (e) {
      degraded = true;
      lastError ??= '$e';
    }
  }

  /// h3-rel row 1: remove exactly one key (memory + store) — e.g. the
  /// phone's offline copy of a chat the user deleted.
  static Future<void> remove(String k) async {
    _memory.remove(k);
    final p = await _prefs();
    if (p == null) return;
    try {
      await p.remove(k).timeout(_timeout);
    } catch (e) {
      lastError ??= '$e';
    }
  }

  /// Remove every key that starts with one of [prefixes] (memory + store).
  static Future<void> removePrefixed(List<String> prefixes) async {
    bool hit(String k) => prefixes.any(k.startsWith);
    _memory.removeWhere((k, _) => hit(k));
    final p = await _prefs();
    if (p == null) return;
    try {
      for (final k in p.getKeys().where(hit).toList()) {
        await p.remove(k).timeout(_timeout);
      }
    } catch (e) {
      lastError ??= '$e';
    }
  }
}

/// small-features (privacy): this account's own copies kept on the phone by
/// Ride & food, the Life diaries (food orders, wedding, travel) and Unseen
/// World. They used global keys and survived sign-out, so the NEXT account on
/// the same phone saw the previous person's saved Home/Work addresses, recent
/// trips and (offline) food orders / guest lists. Wiped on sign-out and on an
/// account swap.
const List<String> kAccountLocalPrefixes = [
  // h3-rel row 1: the offline copies of this account's AI chats
  'aichat_cache_v1_',
  'life_cache_v1:',
  'food_budget_poisha_v1',
  'ride_places_v1',
  'ride_recent_trips_v1',
  'ride_cravings_v1',
  'unseen_wishlist',
  'unseen_saved_cache',
];
