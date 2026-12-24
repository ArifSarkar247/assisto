import 'dart:convert';
import 'dart:io';
import 'dart:isolate';
import 'dart:math';

import 'package:flutter/material.dart';
import '../ds/ds.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';

import '../crypto/e2e.dart';
import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../services/action_feedback.dart'; // db1

/// ENCRYPTED BACKUP & PHONE TRANSFER (#197, SPEC v2.1 §21, ADVANCED).
///
/// WHAT WORKS NOW, WITH NO KEY:
///  - BACKUP: pull the EXISTING export (AppState.api.exportRaw → GET /export),
///    encrypt it ON-DEVICE under a user passphrase using the app's OWN audited
///    primitives in crypto/e2e.dart — [Pbkdf2] (PBKDF2-HMAC-SHA256, 120k iters,
///    the same cost as [KeyBackup]) stretches the passphrase into a 32-byte key
///    and [ChaCha20Poly1305] AEAD seals it — then wrap it in a small base64
///    bundle with a PLAINTEXT manifest (format/version/salt/nonce/checksum, no
///    secrets) and let the user SAVE or SHARE the bundle file plus a recovery
///    note. A loud "keep your passphrase safe — without it the backup can't be
///    opened" warning is always shown. No AI, no key needed.
///  - RESTORE: paste a bundle (or load the last saved one), enter the
///    passphrase → decrypt → verify the plaintext checksum. WRONG PASSPHRASE or
///    a tampered bundle = an HONEST error (AEAD auth fails / checksum mismatch),
///    never a silent partial restore.
///  - PHONE TRANSFER: honest device-to-device handoff. The SAME encrypted
///    bundle is shared as a file by whatever channel the user already has
///    (share sheet / cable / Nearby Share / messaging app); a short TRANSFER
///    CODE (derived from the bundle checksum — NOT the key) is read out-of-band
///    so the receiving phone can confirm it imported the exact same bundle, and
///    the passphrase is spoken separately. No fake magic cloud sync.
///  - CLOUD BACKUP (Google Drive): a DOCUMENTED, KEY-GATED seam. Drive OAuth is
///    not configured, so the card honestly offers "connect Google Drive for
///    automatic cloud backup" and stays disabled; the LOCAL backup above needs
///    no key and is the shipped path.
///
/// The deterministic manifest / checksum / chunk / transfer-code RULES mirror
/// backend/core/logic/backup_transfer.py exactly so client and server agree.
class EncryptedBackupScreen extends StatefulWidget {
  const EncryptedBackupScreen({super.key});
  @override
  State<EncryptedBackupScreen> createState() => _EncryptedBackupScreenState();
}

// Format constants — MUST match backend/core/logic/backup_transfer.py.
const String _kFmt = 'assisto-backup';
const int _kFmtVersion = 1;
const String _kKdf = 'pbkdf2-hmac-sha256';
const String _kAead = 'chacha20-poly1305';
const int _kKdfIters = 120000; // same cost as KeyBackup.seal in crypto/e2e.dart
const String _kCodeAlphabet = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';
const int _kCodeGroups = 3;
const int _kCodeGroupLen = 4;

class _EncryptedBackupScreenState extends State<EncryptedBackupScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tabs = TabController(length: 3, vsync: this);
  AppLocalizations get t => AppLocalizations.of(context);

  // ---- backup state
  final _pass1 = TextEditingController();
  final _pass2 = TextEditingController();
  bool _show1 = false;
  bool _busy = false;
  String? _error;
  _Backup? _result; // the produced bundle (this session)

  // ---- restore state
  final _restoreInput = TextEditingController();
  final _restorePass = TextEditingController();
  bool _showRestorePass = false;
  bool _rBusy = false;
  String? _rError;
  String? _rSuccess; // decrypted preview (truncated)
  int? _rItems;

  @override
  void dispose() {
    _tabs.dispose();
    _pass1.dispose();
    _pass2.dispose();
    _restoreInput.dispose();
    _restorePass.dispose();
    super.dispose();
  }

  // =====================================================================
  // CRYPTO — reuses crypto/e2e.dart (Pbkdf2, ChaCha20Poly1305, Sha256).
  // The passphrase is NEVER logged and NEVER sent to the server.
  // speed4252: the heavy work runs in a background isolate (below the
  // class: _sealBackupJob / _openBackupJob) — same primitives, same cost.
  // =====================================================================

  Uint8List _randomBytes(int n) {
    final r = Random.secure();
    final out = Uint8List(n);
    for (var i = 0; i < n; i++) {
      out[i] = r.nextInt(256);
    }
    return out;
  }

  Future<void> _createBackup() async {
    FocusScope.of(context).unfocus();
    final app = context.read<AppState>();
    final p1 = _pass1.text;
    final p2 = _pass2.text;
    setState(() {
      _error = null;
      _result = null;
    });
    if (p1.length < 8) {
      setState(() => _error = t.bkErrPassShort);
      return;
    }
    if (p1 != p2) {
      setState(() => _error = t.bkErrPassMismatch);
      return;
    }
    setState(() => _busy = true);
    try {
      // 1) the EXISTING export (GET /export) — reused, no new endpoint.
      final raw = await app.api.exportRaw();

      // 2)-4) stretch passphrase -> key, seal with ChaCha20-Poly1305
      // (crypto/e2e), manifest + bundle + transfer code. speed4252: in a
      // background isolate — PBKDF2 at 120k iterations froze the screen for
      // seconds on a 2 GB phone. Same parameters, same bytes.
      final salt = _randomBytes(16);
      final nonce = _randomBytes(12);
      final createdAt = DateTime.now().toUtc().toIso8601String();
      final sealed = await _sealBackupOffUi(raw, p1, salt, nonce, createdAt);
      final bundleText = sealed.bundleText;
      final code = sealed.code;
      final items = sealed.items;
      final cipherLen = sealed.cipherLen;

      if (!mounted) return;
      setState(() {
        _result = _Backup(
          bundleText: bundleText,
          code: code,
          createdAt: createdAt,
          items: items,
          bytes: cipherLen,
        );
        _busy = false;
      });
      // passphrase is done its job; clear the confirm field from memory view.
      _pass2.clear();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = t.bkErrExport;
      });
    }
  }

  Future<File> _writeBundleFile(String bundleText) async {
    final dir = await getApplicationDocumentsDirectory();
    final stamp = DateTime.now().millisecondsSinceEpoch;
    final f = File('${dir.path}/assisto-backup-$stamp.asbk');
    await f.writeAsString(bundleText);
    return f;
  }

  Future<void> _saveBundle() async {
    final r = _result;
    if (r == null) return;
    final messenger = ScaffoldMessenger.of(context);
    try {
      final f = await _writeBundleFile(r.bundleText);
      messenger.showSnackBar(SnackBar(content: Text(t.bkSavedTo(f.path))));
    } catch (_) {
      messenger.showSnackBar(SnackBar(content: Text(t.bkErrSave)));
    }
  }

  Future<void> _shareBundle() async {
    final r = _result;
    if (r == null) return;
    try {
      final f = await _writeBundleFile(r.bundleText);
      // Share the ENCRYPTED file only. The code + passphrase go out-of-band.
      await Share.shareXFiles([XFile(f.path)], text: t.bkShareNote);
    } catch (e) {
      showActionFailed(context, 'backup.share', e, open: true); // db1
    }
  }

  // =====================================================================
  // RESTORE
  // =====================================================================

  Future<void> _loadLastSaved() async {
    final messenger = ScaffoldMessenger.of(context);
    try {
      final dir = await getApplicationDocumentsDirectory();
      final files = dir
          .listSync()
          .whereType<File>()
          .where((f) => f.path.endsWith('.asbk'))
          .toList()
        ..sort((a, b) => b.path.compareTo(a.path));
      if (files.isEmpty) {
        messenger.showSnackBar(SnackBar(content: Text(t.bkNoSavedBundle)));
        return;
      }
      final text = await files.first.readAsString();
      setState(() => _restoreInput.text = text);
    } catch (_) {
      messenger.showSnackBar(SnackBar(content: Text(t.bkNoSavedBundle)));
    }
  }

  Future<void> _restore() async {
    FocusScope.of(context).unfocus();
    setState(() {
      _rError = null;
      _rSuccess = null;
      _rItems = null;
    });
    final input = _restoreInput.text.trim();
    final pass = _restorePass.text;
    if (input.isEmpty) {
      setState(() => _rError = t.bkErrNoBundle);
      return;
    }
    if (pass.isEmpty) {
      setState(() => _rError = t.bkErrNoPass);
      return;
    }
    setState(() => _rBusy = true);
    try {
      // parse -> PBKDF2 -> AEAD open -> checksum, in a background isolate
      // (speed4252: the key derivation froze the screen on the UI thread)
      final res = await _openBackupOffUi(input, pass);
      if (res.error != null) throw _RestoreError(res.error!);
      if (!mounted) return;
      setState(() {
        _rBusy = false;
        _rItems = res.items;
        _rSuccess = res.preview;
      });
    } on _RestoreError catch (e) {
      if (!mounted) return;
      setState(() {
        _rBusy = false;
        _rError = switch (e.code) {
          'wrong_pass' => t.bkErrWrongPass,
          'integrity' => t.bkErrIntegrity,
          _ => t.bkErrBadBundle,
        };
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _rBusy = false;
        _rError = t.bkErrBadBundle;
      });
    }
  }

  // =====================================================================
  // UI
  // =====================================================================

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(t.bkTitle),
        bottom: TabBar(
          controller: _tabs,
          isScrollable: true,
          tabs: [
            Tab(text: t.bkTabBackup),
            Tab(text: t.bkTabRestore),
            Tab(text: t.bkTabTransfer),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tabs,
        children: [
          _backupTab(),
          _restoreTab(),
          _transferTab(),
        ],
      ),
    );
  }

  Widget _passphraseWarning() {
    final cs = Theme.of(context).colorScheme;
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: Gap.lg),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: cs.ds.dangerBg.withValues(alpha: 0.55),
        borderRadius: BorderRadius.circular(Radii.md),
        border: Border.all(color: cs.error.withValues(alpha: 0.5)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.warning_amber_rounded, color: cs.error),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              t.bkPassWarning,
              style: AType.bodyMedium.copyWith(
                  color: cs.ds.dangerInk, fontWeight: FontWeight.w600),
            ),
          ),
        ],
      ),
    );
  }

  // --------------------------------------------------------- BACKUP tab
  Widget _backupTab() {
    final result = _result;
    return ListView(
      padding: const EdgeInsets.all(Gap.lg),
      children: [
        _heroCard(
          icon: Icons.lock_outline_rounded,
          title: t.bkBackupHeroTitle,
          body: t.bkBackupHeroBody,
        ),
        const SizedBox(height: Gap.lg),
        _passphraseWarning(),
        if (result == null) ...[
          Text(t.bkChoosePass, style: _sectionStyle()),
          const SizedBox(height: Gap.sm),
          TextField(
            controller: _pass1,
            obscureText: !_show1,
            decoration: InputDecoration(
              labelText: t.bkPassLabel,
              helperText: t.bkPassHelper,
              helperMaxLines: 2,
              suffixIcon: IconButton(tooltip: _show1 ? AppLocalizations.of(context).pwHide : AppLocalizations.of(context).pwShow,
                icon: Icon(_show1 ? Icons.visibility_off_rounded : Icons.visibility_rounded),
                onPressed: () => setState(() => _show1 = !_show1),
              ),
            ),
          ),
          const SizedBox(height: Gap.md),
          TextField(
            controller: _pass2,
            obscureText: !_show1,
            decoration: InputDecoration(labelText: t.bkPassConfirmLabel),
          ),
          if (_error != null) ...[
            const SizedBox(height: Gap.md),
            _errorLine(_error!),
          ],
          const SizedBox(height: 20),
          FilledButton.icon(
            onPressed: _busy ? null : _createBackup,
            icon: _busy
                ? const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.enhanced_encryption_rounded),
            label: Text(_busy ? t.bkEncrypting : t.bkCreateBtn),
          ),
        ] else
          _backupResultCard(result),
      ],
    );
  }

  Widget _backupResultCard(_Backup r) {
    final cs = Theme.of(context).colorScheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        DsHeroCard(padding: const EdgeInsets.all(Gap.lg), child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(children: [
                Icon(Icons.verified_user_rounded, color: Theme.of(context).colorScheme.ds.primaryInk),
                const SizedBox(width: Gap.sm),
                Expanded(
                  child: Text(t.bkReadyTitle,
                      style: AType.titleLarge.copyWith(color: Theme.of(context).colorScheme.ds.text,
                          fontWeight: FontWeight.bold)),
                ),
              ]),
              const SizedBox(height: Gap.sm),
              Text(
                r.items != null
                    ? t.bkReadyMetaItems(r.items!, _fmtBytes(r.bytes))
                    : t.bkReadyMeta(_fmtBytes(r.bytes)),
                style: AType.bodyMedium.copyWith(color: Theme.of(context).colorScheme.ds.text),
              ),
            ],
          )),
        const SizedBox(height: Gap.lg),
        Text(t.bkTransferCodeLabel, style: _sectionStyle()),
        const SizedBox(height: 6),
        Row(
          children: [
            Expanded(
              child: SelectableText(
                r.code,
                style: AType.headlineSmall.copyWith(fontWeight: FontWeight.bold,
                    letterSpacing: 2,
                    fontFamily: 'monospace'),
              ),
            ),
            IconButton(
              tooltip: t.bkCopy,
              icon: const Icon(Icons.copy_rounded),
              onPressed: () {
                Clipboard.setData(ClipboardData(text: r.code));
                ScaffoldMessenger.of(context)
                    .showSnackBar(SnackBar(content: Text(t.bkCopied)));
              },
            ),
          ],
        ),
        Text(t.bkTransferCodeHint,
            style: AType.bodyMedium.copyWith(color: cs.ds.muted)),
        const SizedBox(height: 20),
        Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            DsButton.secondary(onPressed: _saveBundle, icon: Icons.save_alt_rounded, label: t.bkSaveBtn),
            DsButton.secondary(onPressed: _shareBundle, icon: Icons.ios_share_rounded, label: t.bkShareBtn),
          ],
        ),
        const SizedBox(height: Gap.lg),
        TextButton.icon(
          onPressed: () => setState(() {
            _result = null;
            _pass1.clear();
            _pass2.clear();
          }),
          icon: const Icon(Icons.refresh_rounded),
          label: Text(t.bkMakeAnother),
        ),
      ],
    );
  }

  // -------------------------------------------------------- RESTORE tab
  Widget _restoreTab() {
    return ListView(
      padding: const EdgeInsets.all(Gap.lg),
      children: [
        _heroCard(
          icon: Icons.restore_rounded,
          title: t.bkRestoreHeroTitle,
          body: t.bkRestoreHeroBody,
        ),
        const SizedBox(height: Gap.lg),
        Row(
          children: [
            Expanded(child: Text(t.bkPasteBundle, style: _sectionStyle())),
            TextButton.icon(
              onPressed: _loadLastSaved,
              icon: const Icon(Icons.folder_open_rounded, size: 18),
              label: Text(t.bkLoadLast),
            ),
          ],
        ),
        const SizedBox(height: Gap.sm),
        TextField(
          controller: _restoreInput,
          minLines: 3,
          maxLines: 6,
          decoration: InputDecoration(
            hintText: t.bkBundleHint,
          ),
          style: AType.bodySmall.copyWith(fontFamily: 'monospace'),
        ),
        const SizedBox(height: Gap.md),
        TextField(
          controller: _restorePass,
          obscureText: !_showRestorePass,
          decoration: InputDecoration(
            labelText: t.bkPassLabel,
            suffixIcon: IconButton(tooltip: _showRestorePass ? AppLocalizations.of(context).pwHide : AppLocalizations.of(context).pwShow,
              icon: Icon(
                  _showRestorePass ? Icons.visibility_off_rounded : Icons.visibility_rounded),
              onPressed: () =>
                  setState(() => _showRestorePass = !_showRestorePass),
            ),
          ),
        ),
        if (_rError != null) ...[
          const SizedBox(height: Gap.md),
          _errorLine(_rError!),
        ],
        const SizedBox(height: 20),
        FilledButton.icon(
          onPressed: _rBusy ? null : _restore,
          icon: _rBusy
              ? const SizedBox(
                  width: 18,
                  height: 18,
                  child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.lock_open_rounded),
          label: Text(_rBusy ? t.bkDecrypting : t.bkRestoreBtn),
        ),
        if (_rSuccess != null) ...[
          const SizedBox(height: 20),
          _restoreSuccessCard(_rSuccess!, _rItems),
        ],
      ],
    );
  }

  Widget _restoreSuccessCard(String preview, int? items) {
    final cs = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(Gap.lg),
      decoration: BoxDecoration(
        color: cs.ds.primarySoft.withValues(alpha: 0.5),
        borderRadius: BorderRadius.circular(Radii.lg),
        border: Border.all(color: cs.secondary.withValues(alpha: 0.4)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(children: [
            Icon(Icons.check_circle_rounded, color: cs.secondary),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: Text(
                items != null
                    ? t.bkRestoreOkItems(items)
                    : t.bkRestoreOk,
                style: AType.bodyMedium.copyWith(
                    fontWeight: FontWeight.bold,
                    color: cs.ds.primaryInk),
              ),
            ),
          ]),
          const SizedBox(height: 10),
          Text(t.bkRestorePreview,
              style: AType.bodyMedium.copyWith(
                  fontWeight: FontWeight.w600, color: cs.ds.primaryInk)),
          const SizedBox(height: 6),
          Container(
            constraints: const BoxConstraints(maxHeight: 220),
            width: double.infinity,
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: cs.surface,
              borderRadius: BorderRadius.circular(10),
            ),
            child: SingleChildScrollView(
              child: SelectableText(
                preview,
                style: AType.labelSmall.copyWith(fontFamily: 'monospace'),
              ),
            ),
          ),
        ],
      ),
    );
  }

  // ------------------------------------------------------- TRANSFER tab
  Widget _transferTab() {
    final cs = Theme.of(context).colorScheme;
    return ListView(
      padding: const EdgeInsets.all(Gap.lg),
      children: [
        _heroCard(
          icon: Icons.phonelink_ring_rounded,
          title: t.bkTransferHeroTitle,
          body: t.bkTransferHeroBody,
        ),
        const SizedBox(height: Gap.lg),
        Text(t.bkTransferHowTitle, style: _sectionStyle()),
        const SizedBox(height: Gap.sm),
        _step(1, t.bkTransferStep1),
        _step(2, t.bkTransferStep2),
        _step(3, t.bkTransferStep3),
        _step(4, t.bkTransferStep4),
        const SizedBox(height: Gap.lg),
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: cs.ds.cardHighest.withValues(alpha: 0.5),
            borderRadius: BorderRadius.circular(Radii.md),
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(Icons.info_outline_rounded, color: cs.primary),
              const SizedBox(width: 10),
              Expanded(child: Text(t.bkTransferHonest)),
            ],
          ),
        ),
        // NO SHOWPIECES: the Google Drive cloud-backup card (a Connect button
        // that could only say "not enabled yet") is hidden until a Drive
        // connection really exists. Local encrypted backup above works fully.
      ],
    );
  }

  // ---------------------------------------------------------- shared UI
  Widget _heroCard(
      {required IconData icon, required String title, required String body}) {
    final cs = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(Gap.lg),
      decoration: BoxDecoration(
        color: cs.ds.primarySoft.withValues(alpha: 0.4),
        borderRadius: BorderRadius.circular(Radii.lg),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: cs.primary, size: 30),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title,
                    style: AType.titleMedium.copyWith(fontWeight: FontWeight.bold)),
                const SizedBox(height: 6),
                Text(body, style: AType.bodyMedium.copyWith(color: cs.ds.muted)),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _step(int n, String text) {
    final cs = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          CircleAvatar(
            radius: 13,
            backgroundColor: cs.primary,
            child: Text('$n',
                style: AType.titleSmall.copyWith(color: Colors.white,
                    fontWeight: FontWeight.bold)),
          ),
          const SizedBox(width: Gap.md),
          Expanded(child: Text(text)),
        ],
      ),
    );
  }

  Widget _errorLine(String msg) {
    final cs = Theme.of(context).colorScheme;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(Icons.error_outline_rounded, color: cs.error, size: 20),
        const SizedBox(width: Gap.sm),
        Expanded(
            child: Text(msg, style: AType.bodyMedium.copyWith(color: cs.error))),
      ],
    );
  }

  TextStyle _sectionStyle() =>
      AType.titleMedium.copyWith(fontWeight: FontWeight.bold);

  String _fmtBytes(int b) {
    if (b < 1024) return t.bkBytes(b);
    if (b < 1024 * 1024) return t.bkKib((b / 1024).toStringAsFixed(1));
    return t.bkMib((b / (1024 * 1024)).toStringAsFixed(1));
  }
}

class _Backup {
  final String bundleText;
  final String code;
  final String createdAt;
  final int? items;
  final int bytes;
  const _Backup({
    required this.bundleText,
    required this.code,
    required this.createdAt,
    required this.items,
    required this.bytes,
  });
}

class _RestoreError implements Exception {
  final String code;
  const _RestoreError(this.code);
}

// =====================================================================
// speed4252 — the backup's heavy work, off the UI thread. Top-level (no
// screen state captured) so it can run in Isolate.run. The primitives and
// parameters are the same as before (PBKDF2-HMAC-SHA256 x 120k, 32-byte
// key, ChaCha20-Poly1305) and the bundle bytes are built the same way.
// =====================================================================

String _sha256Hex(List<int> bytes) {
  final h = Sha256.hash(bytes);
  final sb = StringBuffer();
  for (final b in h) {
    sb.write(b.toRadixString(16).padLeft(2, '0'));
  }
  return sb.toString();
}

/// Deterministic transfer code from the bundle text — mirrors
/// backup_transfer.make_transfer_code (domain-tagged SHA-256 → alphabet).
String _transferCode(String bundleText) {
  final bundleSum = _sha256Hex(utf8.encode(bundleText));
  final tagged = Sha256.hash(utf8.encode('assisto-transfer-code:$bundleSum'));
  final chars = <String>[];
  for (var i = 0; i < _kCodeGroups * _kCodeGroupLen; i++) {
    chars.add(_kCodeAlphabet[tagged[i] % _kCodeAlphabet.length]);
  }
  final groups = <String>[];
  for (var g = 0; g < _kCodeGroups; g++) {
    groups.add(chars.sublist(g * _kCodeGroupLen, (g + 1) * _kCodeGroupLen).join());
  }
  return groups.join('-');
}

int? _countItems(String exportJson) {
  try {
    final decoded = jsonDecode(exportJson);
    if (decoded is Map) {
      var n = 0;
      decoded.forEach((_, v) {
        if (v is List) n += v.length;
      });
      return n;
    }
  } catch (_) {}
  return null;
}

typedef _Sealed = ({String bundleText, String code, int cipherLen, int? items});

/// export text + passphrase -> the shareable bundle (pure; any isolate).
_Sealed _sealBackupJob(
    String raw, String pass, Uint8List salt, Uint8List nonce, String createdAt) {
  final plainBytes = Uint8List.fromList(utf8.encode(raw));
  final plainSum = _sha256Hex(plainBytes);
  final items = _countItems(raw);
  final key = Pbkdf2.derive(utf8.encode(pass), salt, _kKdfIters, 32);
  final cipher = ChaCha20Poly1305.encrypt(key, nonce, plainBytes);
  // manifest (plaintext header, NO secrets) — mirrors build_manifest().
  final manifest = <String, dynamic>{
    'format': _kFmt,
    'version': _kFmtVersion,
    'kdf': _kKdf,
    'kdf_iters': _kKdfIters,
    'aead': _kAead,
    'salt': base64Encode(salt),
    'nonce': base64Encode(nonce),
    'cipher_len': cipher.length,
    'plaintext_sha256': plainSum,
    'source': 'assisto-export',
    'created_at': createdAt,
    if (items != null) 'item_count': items,
  };
  // the bundle = base64(JSON{manifest, ct}). Opaque, shareable text.
  final bundleObj = <String, dynamic>{
    'manifest': manifest,
    'ct': base64Encode(cipher),
  };
  final bundleText = base64Encode(utf8.encode(jsonEncode(bundleObj)));
  return (
    bundleText: bundleText,
    code: _transferCode(bundleText),
    cipherLen: cipher.length,
    items: items,
  );
}

Future<_Sealed> _sealBackupOffUi(
        String raw, String pass, Uint8List salt, Uint8List nonce, String createdAt) =>
    Isolate.run(() => _sealBackupJob(raw, pass, salt, nonce, createdAt));

typedef _Opened = ({String? error, String preview, int? items});

/// bundle + passphrase -> the decrypted preview, or an error code
/// (bad_format | wrong_pass | integrity | bad) — never a partial restore.
_Opened _openBackupJob(String input, String pass) {
  try {
    // parse bundle → manifest + ciphertext
    final obj = jsonDecode(utf8.decode(base64Decode(input))) as Map<String, dynamic>;
    final manifest = obj['manifest'] as Map<String, dynamic>;
    final ct = base64Decode(obj['ct'] as String);
    if (manifest['format'] != _kFmt) {
      return (error: 'bad_format', preview: '', items: null);
    }
    final iters = (manifest['kdf_iters'] as int?) ?? _kKdfIters;
    if ((manifest['kdf'] as String?) != _kKdf || iters < 100000) {
      return (error: 'bad_format', preview: '', items: null);
    }
    final salt = base64Decode(manifest['salt'] as String);
    final nonce = base64Decode(manifest['nonce'] as String);
    final expectSum = (manifest['plaintext_sha256'] as String?)?.toLowerCase();
    final key = Pbkdf2.derive(utf8.encode(pass), salt, iters, 32);
    final plain = ChaCha20Poly1305.decrypt(key, nonce, ct);
    if (plain == null) {
      // AEAD auth failed → wrong passphrase or tampered bundle. HONEST error.
      return (error: 'wrong_pass', preview: '', items: null);
    }
    // belt-and-braces integrity check against the manifest commitment.
    if (expectSum != null && _sha256Hex(plain) != expectSum) {
      return (error: 'integrity', preview: '', items: null);
    }
    final text = utf8.decode(plain);
    return (
      error: null,
      preview: text.length > 2000 ? '${text.substring(0, 2000)}…' : text,
      items: (manifest['item_count'] as int?) ?? _countItems(text),
    );
  } catch (_) {
    return (error: 'bad', preview: '', items: null);
  }
}

Future<_Opened> _openBackupOffUi(String input, String pass) =>
    Isolate.run(() => _openBackupJob(input, pass));

/// Tests only: the same off-UI-thread seal / open the screen uses.
@visibleForTesting
Future<({String bundleText, String code, int cipherLen, int? items})> debugSealBackup(
        String raw, String pass, Uint8List salt, Uint8List nonce, String createdAt) =>
    _sealBackupOffUi(raw, pass, salt, nonce, createdAt);

@visibleForTesting
Future<({String? error, String preview, int? items})> debugOpenBackup(String input, String pass) =>
    _openBackupOffUi(input, pass);
