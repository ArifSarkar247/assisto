import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import '../growth/branded_share.dart'; // p5-growth
import '../chat_vision/chat_photo.dart';
import '../api.dart';
import '../state.dart';
import '../ds/ds.dart';
import '../theme.dart';
import '../l10n/app_localizations.dart';
import '../payments/credits_out_sheet.dart'; // credout
import '../widgets/ai_action_buttons.dart';
import '../widgets/ai_generated_label.dart';
import '../widgets/ai_level_picker.dart';
import '../widgets/ai_markdown.dart';
import '../widgets/chat_cards.dart';
import '../widgets/chat_session_actions.dart'; // h3-rel row 1
import '../widgets/ladder_common.dart' show fmtInt;
import '../widgets/voice_input.dart';
import 'package:assisto/widgets/app_sheet.dart';
import '../widgets/ai_report.dart'; // ai-report
import '../services/action_feedback.dart'; // db1
import '../services/error_kind.dart' show honestFailText; // qa2
import '../voice/reply_speaker.dart'; // aivoice
import '../voice/voice_loop.dart'; // aivoice
import '../widgets/ai_turn_meta.dart'; // aibar

/// Part 3 — Assisto AI: the ChatGPT-like full-history chat.
///
/// This is the RICHER sibling of the home [AgentThreadScreen]: it adds
/// persistent sessions (history drawer with search, pin, rename, delete),
/// per-assistant-message actions (Copy / Share / Regenerate), edit-and-resend
/// of the last user message, and live token streaming with a Stop control.
///
/// REUSE: the rich reply cards are rendered by the SHARED [ChatCard] widget
/// (the same renderer the home chat uses — not duplicated here), and voice
/// input uses the SAME speech_to_text pattern as the home chat (tap mic →
/// dictate into the box; the plugin listens in the app's active language).
///
/// HONESTY: with no AI key the backend answers via Assisto Brain. Every reply
/// carries `meta.source`; a Brain answer shows a small "offline answer" chip
/// and we never claim AI/streaming for it.

class _Msg {
  String? id;
  final bool user;
  String text;
  final List<Map<String, dynamic>> cards;

  /// `meta.source` from the backend (e.g. 'brain' when answered without a key).
  final String? source;

  /// Transient: a streamed assistant message still receiving tokens.
  bool streaming;

  /// h1-home: an attached photo turn (this device only; never saved).
  final ChatPhotoRequest? photo;

  /// aibar: the server's reply meta (credits taken, balance after, flags).
  Map<String, dynamic> meta;

  /// aibar: a user turn's idempotency id (reused by "Send again"; a NEW id
  /// when the text is edited).
  String? clientId;

  /// aibar: this user turn did not go out; [failCause] says why.
  bool failed = false;
  Object? failCause;

  // aivoice: [cards] is always a GROWABLE list — the reply paths fill it with
  // `cards..clear()..addAll(...)`, which threw on the old `const []` default
  // (every non-streamed reply failed into "Couldn't get a reply").
  _Msg({
    this.id,
    required this.user,
    required this.text,
    List<Map<String, dynamic>>? cards,
    this.source,
    this.streaming = false,
    this.photo,
    Map<String, dynamic>? meta,
    this.clientId,
  })  : cards = [...?cards],
        meta = {...?meta};

  bool get isBrain {
    final s = (source ?? '').toLowerCase();
    return s == 'brain' || s == 'offline' || s == 'assisto_brain';
  }

  /// aivoice: the key the read-aloud control tracks for this message.
  String get speakKey => id ?? 'm${identityHashCode(this)}';

  /// aivoice: offline copy (this phone only; photos are never saved).
  Map<String, dynamic> toJson() => {
        if (id != null) 'id': id,
        'role': user ? 'user' : 'assistant',
        'text': text,
        'meta': {
          if (source != null) 'source': source,
          if (cards.isNotEmpty) 'cards': cards,
          // aibar: the credit line survives in the offline copy
          for (final k in const ['credits', 'balance', 'free_quota'])
            if (meta.containsKey(k)) k: meta[k],
        },
      };
}

class _Session {
  final String id;
  String title;
  bool pinned;
  String snippet;
  String updated;
  _Session(this.id, this.title, this.pinned, this.snippet, this.updated);

  factory _Session.fromJson(Map<String, dynamic> j) => _Session(
        '${j['id']}',
        (j['title'] ?? '').toString(),
        j['pinned'] == true,
        (j['snippet'] ?? '').toString(),
        (j['updated'] ?? j['updated_at'] ?? '').toString(),
      );
}

class AiChatScreen extends StatefulWidget {
  /// A saved Assisto AI chat to open directly (sidebar history row JSON).
  final Map<String, dynamic>? initialSession;

  /// aivoice (tests / gallery only): render the voice-conversation bar in
  /// this phase without starting the mic.
  final LoopPhase? debugLoopPhase;
  /// tracker-wizard: text placed in the input box (NOT sent) — e.g. the
  /// tracker help screen's "Ask in chat" with the model / SIM / status
  /// already written; the user reads it and taps Send himself.
  final String? initialDraft;
  const AiChatScreen({super.key, this.initialSession, this.debugLoopPhase, this.initialDraft});
  @override
  State<AiChatScreen> createState() => _AiChatScreenState();
}

class _AiChatScreenState extends State<AiChatScreen>
    with WidgetsBindingObserver {
  final _input = TextEditingController();
  final _scroll = ScrollController();
  final _inputFocus = FocusNode();

  final List<_Msg> _msgs = [];
  _Session? _active;

  bool _loadingThread = false;
  bool _threadError = false;
  bool _sending = false;

  // Streaming control: a live subscription we can cancel with Stop.
  StreamSubscription<Map<String, dynamic>>? _streamSub;

  // Voice input (shared with the home chat): hold-to-talk, automatic language.
  late final VoiceDictation _voice = VoiceDictation();

  // aivoice: read-aloud of answers (existing lazy TTS channel).
  final ReplySpeaker _speaker = ReplySpeaker();

  // aivoice: hands-free voice conversation (listen -> send -> read -> listen).
  late final VoiceLoop _loop = VoiceLoop(
      hear: _loopHear, ask: _loopAsk, say: _loopSay, cancel: _loopCancel);
  bool _loopExplained = false;

  // aivoice: the question in the box came from the mic (its answer is read
  // aloud when "Spoken replies" is on).
  bool _dictated = false;

  // aivoice: GET chat/status — null = unknown (then no banner is shown).
  Map<String, dynamic>? _aiStatus;
  bool _noKeyOpen = false;

  // aivoice: the thread on screen is this phone's offline copy.
  bool _offlineCopy = false;

  // gallery/test only: End on a debugLoopPhase bar hides it (no mic involved).
  bool _debugLoopEnded = false;

  /// aivoice: offline copies kept per chat (last N messages).
  static const offlineKeep = 60;
  static String offlineKey(String sessionId) =>
      ChatSessionActions.offlineKey(sessionId);

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _voice.addListener(() {
      if (!mounted) return;
      if (_voice.listening) _dictated = true;
      setState(() {});
    });
    _speaker.addListener(() {
      if (mounted) setState(() {});
    });
    _loop.addListener(_onLoop);
    final draft = widget.initialDraft;
    if (draft != null && draft.isNotEmpty) _input.text = draft;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      _voice.loadMode();
      _loadAiStatus();
      final init = widget.initialSession;
      if (init != null) _openSession(_Session.fromJson(init));
    });
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    // aivoice: never keep the mic or the voice going behind another app.
    if (state == AppLifecycleState.paused ||
        state == AppLifecycleState.hidden ||
        state == AppLifecycleState.detached) {
      _loop.stop();
      _speaker.stop();
    }
  }

  Future<void> _loadAiStatus() async {
    try {
      final st = await _api.chatStatus();
      if (mounted && st['ai_available'] is bool) {
        setState(() => _aiStatus = st);
      }
    } catch (_) {
      // unknown: say nothing rather than guess
    }
  }

  bool get _noKey => _aiStatus?['ai_available'] == false;

  AppLocalizations get t => AppLocalizations.of(context);
  ApiClient get _api => context.read<AppState>().api;

  /// aifinal PART 3: the answer level the user picked (null = levels off).
  String? _level;

  /// gap-aichat: 'continue' | 'more' for the next turn only (Continue after a
  /// cut answer is free on the server; More detail is a normal turn).
  String? _follow;

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _loop.removeListener(_onLoop);
    _loop.dispose();
    _speaker.dispose();
    _streamSub?.cancel();
    _voice.dispose();
    _input.dispose();
    _scroll.dispose();
    _inputFocus.dispose();
    super.dispose();
  }

  void _toBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) {
        _scroll.animateTo(_scroll.position.maxScrollExtent,
            duration: Motion.base, curve: Curves.easeOut);
      }
    });
  }

  // ---------------- sessions ----------------
  Future<void> _openHistory() async {
    final picked = await showAppSheet<_Session?>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _HistorySheet(
          activeId: _active?.id,
          // h3-rel row 1: the open chat was deleted -> nothing of it stays
          // on screen (a next message would have gone to a deleted chat)
          onDeleted: (id) {
            if (mounted && _active?.id == id) _newChat();
          }),
    );
    // A null result means "dismissed"; a sentinel with empty id means New chat.
    if (picked == null || !mounted) return;
    if (picked.id.isEmpty) {
      _newChat();
    } else {
      _openSession(picked);
    }
  }

  void _newChat() {
    _streamSub?.cancel();
    _speaker.stop();
    setState(() {
      _offlineCopy = false;
      _active = null;
      _msgs.clear();
      _sending = false;
      _threadError = false;
      _loadingThread = false;
    });
    _input.clear();
    _inputFocus.requestFocus();
  }

  Future<void> _openSession(_Session s) async {
    _streamSub?.cancel();
    _speaker.stop();
    setState(() {
      _offlineCopy = false;
      _active = s;
      _msgs.clear();
      _loadingThread = true;
      _threadError = false;
      _sending = false;
    });
    try {
      final rows = await _api.chatMessages(s.id);
      if (!mounted) return;
      setState(() {
        _loadingThread = false;
        for (final m in rows) {
          final role = (m['role'] ?? '').toString();
          final meta = m['meta'];
          _msgs.add(_Msg(
            id: m['id'] == null ? null : '${m['id']}',
            user: role == 'user',
            text: (m['text'] ?? '').toString(),
            cards: ((m['cards'] ?? (meta is Map ? meta['cards'] : null) ?? [])
                    as List)
                .cast<Map<String, dynamic>>(),
            source: meta is Map ? meta['source']?.toString() : null,
            meta: meta is Map ? meta.cast<String, dynamic>() : null,
          ));
        }
      });
      _toBottom();
      _saveOffline();
    } catch (e) {
      // h3-rel row 1: the server says this chat no longer exists (deleted on
      // another phone) -> its offline copy is deleted too, never shown
      if (e is ApiException && e.status == 404) {
        await ChatSessionActions.forgetLocalCopy(s.id);
        if (!mounted) return;
        setState(() {
          _loadingThread = false;
          _threadError = true;
        });
        return;
      }
      // aivoice: no network -> show this phone's copy of the chat, honestly
      // labelled, instead of only an error.
      final cached = await _readOffline(s.id);
      if (!mounted) return;
      setState(() {
        _loadingThread = false;
        if (cached.isEmpty) {
          _threadError = true;
        } else {
          _offlineCopy = true;
          _msgs.addAll(cached);
        }
      });
      if (cached.isNotEmpty) _toBottom();
    }
  }

  // ---------------- offline copy (aivoice) ----------------
  static _Msg _msgFromJson(Map<String, dynamic> m) {
    final meta = m['meta'];
    final rawCards = meta is Map ? meta['cards'] : null;
    return _Msg(
      id: m['id'] == null ? null : '${m['id']}',
      user: (m['role'] ?? '').toString() == 'user',
      text: (m['text'] ?? '').toString(),
      cards: rawCards is List
          ? [
              for (final c in rawCards)
                if (c is Map) c.cast<String, dynamic>()
            ]
          : null,
      source: meta is Map ? meta['source']?.toString() : null,
      meta: meta is Map ? meta.cast<String, dynamic>() : null,
    );
  }

  Future<void> _saveOffline() async {
    final s = _active;
    if (s == null) return;
    final rows = [
      for (final m in _msgs)
        if (m.photo == null && !m.streaming && m.text.trim().isNotEmpty)
          m.toJson()
    ];
    final keep =
        rows.length > offlineKeep ? rows.sublist(rows.length - offlineKeep) : rows;
    try {
      await Settings.setString(offlineKey(s.id), jsonEncode(keep));
    } catch (_) {}
  }

  static Future<List<_Msg>> _readOffline(String sessionId) async {
    try {
      final raw = await Settings.getString(offlineKey(sessionId));
      if (raw == null || raw.isEmpty) return const [];
      final list = jsonDecode(raw);
      if (list is! List) return const [];
      return [
        for (final m in list)
          if (m is Map) _msgFromJson(m.cast<String, dynamic>())
      ];
    } catch (_) {
      return const [];
    }
  }

  /// Ensure a backend session exists for the current thread, creating one on
  /// the first send of a brand-new chat.
  Future<_Session?> _ensureSession() async {
    if (_active != null) return _active;
    try {
      final j = await _api.chatCreateSession();
      final s = _Session.fromJson(j);
      if (mounted) setState(() => _active = s);
      return s;
    } catch (_) {
      return null;
    }
  }

  // ---------------- send / stream ----------------
  // credout: the user turn of the send in flight (removed again when the
  // server says "out of credits" — its text goes back into the box).
  _Msg? _pendingUser;
  bool _creditsRetry = false;

  Future<void> _send([String? preset]) async {
    final text = (preset ?? _input.text).trim();
    // db1: Send on an empty box is never a dead tap — it opens the keyboard.
    if (text.isEmpty && preset == null && !_sending) {
      _inputFocus.requestFocus();
      return;
    }
    if (text.isEmpty || _sending) return;
    HapticFeedback.selectionClick();
    // aivoice: asked by voice (and not inside the conversation loop, which
    // reads every answer itself) -> read the answer aloud if that is on.
    final byVoice = _dictated && !_loop.active;
    _dictated = false;
    if (_voice.listening) await _voice.stop();
    _speaker.stop();
    _input.clear();
    // aibar: one id per typed message — a resend reuses it (no double charge)
    final mine = _Msg(user: true, text: text, clientId: newChatClientId());
    _pendingUser = mine;
    setState(() {
      _msgs.add(mine);
      _sending = true;
    });
    _toBottom();
    await _deliver(mine, byVoice: byVoice);
  }

  /// aibar: "Send again" on a turn that did not go out — same text, same
  /// client id, moved to the end of the thread (where the server puts it).
  Future<void> _retry(_Msg mine) async {
    if (_sending || !mine.failed) return;
    HapticFeedback.selectionClick();
    _speaker.stop();
    setState(() {
      mine.failed = false;
      mine.failCause = null;
      _msgs.remove(mine);
      _msgs.add(mine);
      _sending = true;
    });
    _pendingUser = mine;
    _toBottom();
    await _deliver(mine);
  }

  /// aibar: the turn did not go out — the text stays in its bubble with the
  /// honest reason and "Send again"; no fake assistant notice.
  void _markFailed(_Msg mine, Object? cause) {
    if (!mounted) return;
    setState(() {
      mine.failed = true;
      mine.failCause = cause;
      _msgs.removeWhere((m) => !m.user && m.streaming);
      _sending = false;
    });
    _toBottom();
  }

  Future<void> _deliver(_Msg mine, {bool byVoice = false}) async {
    final text = mine.text;
    final session = await _ensureSession();
    if (session == null) {
      _markFailed(mine, null);
      return;
    }
    await _streamOrSend(session.id, text, mine);
    if (!mounted) return;
    _offlineCopy = false;
    final answer = _lastAnswer();
    _lastReply = answer;
    if (answer != null) {
      _saveOffline();
      if (byVoice && await ReplySpeaker.spokenRepliesOn() && mounted) {
        final r = await _speaker.speak(answer.speakKey, answer.text);
        if (mounted) ReplySpeaker.explain(context, r);
      }
    }
  }

  /// aivoice: the server answer that ended the last send (null when the send
  /// failed, was stopped empty, or ran out of credits).
  _Msg? _lastReply;
  _Msg? _lastAnswer() {
    if (_msgs.isEmpty) return null;
    final m = _msgs.last;
    if (m.user || m.streaming || m.text.trim().isEmpty) return null;
    if (m.id == null && m.source == null) return null; // a local notice
    return m;
  }

  /// Try the SSE stream first (live tokens + Stop); if the stream can't start
  /// (not available / errors immediately), fall back to the non-stream /send
  /// with a typing indicator. Either way the reply is rendered honestly.
  Future<void> _streamOrSend(String sessionId, String text, _Msg mine) async {
    // Placeholder assistant bubble we fill as tokens arrive.
    final assistant = _Msg(user: false, text: '', streaming: true);
    setState(() => _msgs.add(assistant));
    _toBottom();

    _api.chatExtra = _turnExtra();
    var gotToken = false;
    var gotDone = false;
    Object? streamErr;
    final completer = Completer<bool>(); // true = finished via stream
    try {
      _streamSub = _api.chatStream(sessionId, text, clientId: mine.clientId).listen(
        (ev) {
          if (!mounted) return;
          if (ev['kind'] == 'token') {
            gotToken = true;
            setState(() => assistant.text += (ev['chunk'] ?? '').toString());
            _toBottom();
          } else if (ev['kind'] == 'done') {
            gotDone = true;
            final cards =
                ((ev['cards'] ?? []) as List).cast<Map<String, dynamic>>();
            final doneText = (ev['text'] ?? '').toString();
            setState(() {
              assistant.streaming = false;
              // aichat-nine: the server streams guarded sentences while the
              // model writes; the done text is the final, saved answer
              // (consult line, money note, a cut tidied to a full sentence)
              // and always wins.
              if (doneText.isNotEmpty && doneText != assistant.text) {
                assistant.text = doneText;
              }
              assistant.id = ev['message_id']?.toString();
              assistant.cards
                ..clear()
                ..addAll(cards);
              final meta = ev['meta'];
              if (meta is Map) assistant.meta = meta.cast<String, dynamic>();
            });
            _applySource(assistant, ev['source'], ev['meta']);
          }
        },
        onError: (Object e) {
          streamErr = e;
          if (!completer.isCompleted) completer.complete(false);
        },
        onDone: () {
          if (!completer.isCompleted) completer.complete(true);
        },
        cancelOnError: true,
      );
      final ok = await completer.future;
      if (!mounted) return;
      if (!ok && !gotToken) {
        _msgs.remove(assistant);
        if (isOutOfCredits(streamErr)) {
          await _onCreditsOut(text);
          return;
        }
        if (isRateLimited(streamErr)) {
          _markFailed(mine, streamErr); // aibar: too fast — keep the text
          return;
        }
        // Stream never produced anything usable — fall back to /send (the
        // same client id: if the stream DID reach the server, /send replays
        // that answer instead of answering + charging twice).
        await _nonStreamSend(sessionId, text, mine);
        return;
      }
      if (!gotDone && assistant.streaming) {
        // aichat-reliab: the stream broke after the first sentences (network
        // drop, server restart) — the preview is NOT the whole answer and
        // carries no Continue / credits line. Ask /send with the same client
        // id: it replays the saved answer (charged once), waits for one
        // still being written, or answers a turn the server dropped.
        _msgs.remove(assistant);
        await _nonStreamSend(sessionId, text, mine);
        return;
      }
      setState(() {
        assistant.streaming = false;
        _sending = false;
      });
      _syncData();
    } catch (_) {
      // Stream couldn't even start — honest fallback to /send.
      if (mounted) _msgs.remove(assistant);
      await _nonStreamSend(sessionId, text, mine);
    } finally {
      _streamSub = null;
    }
  }

  Future<void> _nonStreamSend(String sessionId, String text, _Msg mine) async {
    final assistant = _Msg(user: false, text: '', streaming: true);
    setState(() => _msgs.add(assistant));
    _toBottom();
    try {
      // aibar: 409 = the server is still answering an earlier try of this
      // same message — wait for it (its answer is replayed, charged once).
      Map<String, dynamic>? got;
      var tries = 0;
      while (got == null) {
        try {
          got = await _api.chatSend(sessionId, text, clientId: mine.clientId);
        } catch (e) {
          if (!isTurnInProgress(e) || ++tries > 25 || !mounted) rethrow;
          await Future<void>.delayed(const Duration(seconds: 2));
        }
      }
      final r = got;
      if (!mounted) return;
      final cards = ((r['cards'] ?? []) as List).cast<Map<String, dynamic>>();
      setState(() {
        assistant.streaming = false;
        assistant.id = r['id']?.toString();
        assistant.text = (r['text'] ?? '').toString();
        assistant.cards
          ..clear()
          ..addAll(cards);
        final meta = r['meta'];
        if (meta is Map) assistant.meta = meta.cast<String, dynamic>();
        _sending = false;
      });
      _applySource(assistant, r['source'], r['meta']);
      _syncData();
      _toBottom();
    } catch (e) {
      if (mounted) _msgs.remove(assistant);
      if (isOutOfCredits(e)) return _onCreditsOut(text);
      _markFailed(mine, e);
    }
  }

  /// credout: the server saved nothing — the text goes back into the box
  /// (never lost), the buy-credits sheet opens at once, and after a verified
  /// purchase / reward the same text is sent again ONCE.
  Future<void> _onCreditsOut(String text) async {
    if (!mounted) return;
    final mine = _pendingUser;
    setState(() {
      if (mine != null) _msgs.remove(mine);
      if (_input.text.trim().isEmpty) _input.text = text;
      _sending = false;
      for (final m in _msgs) {
        m.streaming = false;
      }
    });
    _pendingUser = null;
    if (_creditsRetry) {
      _creditsRetry = false; // already retried once: keep the draft, stop
      return;
    }
    final ok = await CreditsOut.offer(context, screen: 'ai_chat', draftKept: true);
    if (!ok || !mounted || _input.text.trim() != text) return;
    _creditsRetry = true;
    try {
      await _send(text);
    } finally {
      _creditsRetry = false;
    }
  }

  // The _Msg.source is final, so swap in a fresh message carrying the resolved
  // source (keeps the honest "offline answer" chip accurate without a mutable
  // field just for this).
  void _applySource(_Msg assistant, dynamic source, dynamic meta) {
    final src =
        source?.toString() ?? (meta is Map ? meta['source']?.toString() : null);
    if (src == null) return;
    final idx = _msgs.indexOf(assistant);
    if (idx < 0) return;
    setState(() {
      _msgs[idx] = _Msg(
        id: assistant.id,
        user: false,
        text: assistant.text,
        cards: assistant.cards,
        source: src,
        streaming: false,
        meta: assistant.meta,
      );
    });
  }

  void _onSendError([Object? cause]) {
    if (!mounted) return;
    setState(() {
      // qa2/aivoice: our server's 5xx is named as such, not "try again".
      _msgs.add(_Msg(
          user: false,
          text: honestFailText(t, cause, otherwise: t.aichatSendFailed)));
      _sending = false;
    });
    _toBottom();
  }

  void _syncData() {
    // A reply may have logged a reminder/expense/etc. — refresh the caches the
    // home chat also refreshes, so other screens stay current.
    final app = context.read<AppState>();
    app.reminders.sync();
    app.txns.sync();
    app.loans.sync();
  }

  Future<void> _stop() async {
    // aileft: tell the server how much of the answer was on the screen —
    // it charges only that share (nothing under its minimum), and a Stop
    // before the answer arrived refunds it in full (core/chat_stop.py).
    String? cid;
    var shown = 0;
    for (var i = _msgs.length - 1; i >= 0; i--) {
      final m = _msgs[i];
      if (!m.user && m.streaming) shown = m.text.length;
      if (m.user) {
        cid = m.clientId;
        break;
      }
    }
    final wasStreaming = _streamSub != null;
    await _streamSub?.cancel();
    _streamSub = null;
    if (wasStreaming && cid != null) {
      // best-effort: the Stop already froze the answer; this only bills it
      unawaited(_api.chatStop(cid, shown).then((_) {}, onError: (_) {})); // best-effort: billing only
    }
    if (!mounted) return;
    setState(() {
      _sending = false;
      for (final m in _msgs) {
        m.streaming = false;
      }
    });
  }

  // ---------------- voice conversation (aivoice) ----------------
  Future<void> _toggleLoop() async {
    if (_loop.active) {
      await _loop.stop();
      return;
    }
    if (_sending) return;
    _loopExplained = false;
    _snack(t.aivConvStarted);
    unawaited(_loop.start());
  }

  void _onLoop() {
    if (!mounted) return;
    setState(() {});
    if (_loop.active) return;
    switch (_loop.endReason) {
      case 'silence':
        _snack(t.aivConvEndedSilence);
      case 'error':
        _snack(t.aivConvEndedError);
      case 'mic':
        // VoiceDictation already said exactly what is missing (permission,
        // engine, Bangla) with a fix button; add nothing on top of it.
        if (!_voice.lastStartListened && _loop.turns == 0) break;
        _snack(t.aivConvEndedMic);
    }
  }

  Future<String?> _loopHear() async {
    if (!mounted) return null;
    _input.clear();
    await _voice.start(context, _input,
        pauseFor: const Duration(seconds: 3), quietNoMatch: true);
    if (!_voice.lastStartListened) return null;
    if (_voice.listening) {
      final done = Completer<void>();
      void l() {
        if (!_voice.listening && !done.isCompleted) done.complete();
      }

      _voice.addListener(l);
      try {
        await done.future.timeout(const Duration(seconds: 75));
      } catch (_) {
        await _voice.stop();
      } finally {
        _voice.removeListener(l);
      }
    }
    // give the engine a moment to deliver its final words
    await Future.delayed(const Duration(milliseconds: 350));
    if (!mounted) return null;
    return _input.text.trim();
  }

  Future<String?> _loopAsk(String said) async {
    if (!mounted) return null;
    _lastReply = null;
    _dictated = false;
    await _send(said);
    final a = _lastReply;
    return a == null ? null : a.text;
  }

  Future<void> _loopSay(String answer) async {
    final a = _lastReply;
    final r = await _speaker.speak(a?.speakKey ?? 'loop', answer);
    if (!mounted) return;
    if (r != 'ok' && r != 'stopped' && !_loopExplained) {
      _loopExplained = true;
      ReplySpeaker.explain(context, r);
    }
  }

  Future<void> _loopCancel() async {
    await _voice.stop();
    await _speaker.stop();
    if (_sending) await _stop();
  }

  Future<void> _toggleRead(_Msg m) async {
    if (_speaker.isSpeaking(m.speakKey)) {
      await _speaker.stop();
      return;
    }
    final r = await _speaker.speak(m.speakKey, m.text);
    if (mounted) ReplySpeaker.explain(context, r);
  }

  // ---------------- message actions ----------------
  void _copy(_Msg m) {
    Clipboard.setData(ClipboardData(text: m.text));
    _snack(t.aichatCopied);
  }

  Future<void> _share(_Msg m) async {
    try {
      // p5-growth: branded image + text, preview first; only this answer.
      await showBrandedShare(context, body: m.text);
    } catch (e) {
      showActionFailed(context, 'aichat.share', e, open: true); // db1
    }
  }

  Future<void> _regenerate(_Msg assistant,
      {String? edit, bool creditsRetry = false}) async {
    if (_sending || _active == null) return;
    HapticFeedback.selectionClick();
    // Drop the old assistant reply (and any trailing cards) before asking again.
    final at = _msgs.indexOf(assistant);
    setState(() {
      _msgs.remove(assistant);
      _sending = true;
    });
    final assistantNew = _Msg(user: false, text: '', streaming: true);
    setState(() => _msgs.add(assistantNew));
    _toBottom();
    try {
      _api.chatExtra = {
        ..._turnExtra(), // gap-aichat: keep the picked level
        // aichat-reliab: the answer on the screen — when the server already
        // replaced it (its reply never arrived), a tap again gets that new
        // answer back instead of paying for another one
        if (assistant.id != null) 'replaces': assistant.id,
      };
      final r = await _api.chatRegenerate(_active!.id, edit: edit);
      if (!mounted) return;
      final cards = ((r['cards'] ?? []) as List).cast<Map<String, dynamic>>();
      setState(() {
        assistantNew.streaming = false;
        assistantNew.id = r['id']?.toString();
        assistantNew.text = (r['text'] ?? '').toString();
        assistantNew.cards
          ..clear()
          ..addAll(cards);
        // gap-aichat: the credit line / Continue / hint of the new answer
        final meta = r['meta'];
        if (meta is Map) assistantNew.meta = meta.cast<String, dynamic>();
        _sending = false;
      });
      _applySource(assistantNew, r['source'], r['meta']);
      _syncData();
      _toBottom();
    } catch (e) {
      if (mounted) _msgs.remove(assistantNew);
      if (isOutOfCredits(e) && mounted) {
        // credout: the server kept the old reply — show it again, offer
        // credits, then regenerate once.
        setState(() {
          _msgs.insert((at < 0 || at > _msgs.length) ? _msgs.length : at, assistant);
          _sending = false;
        });
        if (creditsRetry) return;
        final n = (e as ApiException).body?['need'];
        final ok = await CreditsOut.offer(context,
            screen: 'ai_chat', draftKept: true, need: n is num ? n.toInt() : 0);
        if (ok && mounted) {
          await _regenerate(assistant, edit: edit, creditsRetry: true);
        }
        return;
      }
      // gap-aichat: the server keeps the old answer when a regenerate fails
      // — so does the screen (before, the old answer vanished)
      if (mounted && edit == null) {
        setState(() {
          _msgs.insert((at < 0 || at > _msgs.length) ? _msgs.length : at, assistant);
        });
      }
      _onSendError(e);
    }
  }

  /// Edit the last user message, then regenerate with the edited text.
  Future<void> _editLastUser() async {
    final idx = _msgs.lastIndexWhere((m) => m.user);
    if (idx < 0) return;
    final userMsg = _msgs[idx];
    final edited = await _promptText(
      title: t.aichatEditMessage,
      initial: userMsg.text,
      hint: t.aichatInputHint,
    );
    if (edited == null || edited.trim().isEmpty || !mounted) return;
    setState(() => userMsg.text = edited.trim());
    // Regenerate against the trailing assistant reply if there is one.
    final after = idx + 1 < _msgs.length ? _msgs[idx + 1] : null;
    if (after != null && !after.user) {
      await _regenerate(after, edit: edited.trim());
    } else {
      // No assistant reply yet — just resend as a fresh turn (edited text =
      // a new message, so a new idempotency id).
      setState(() {
        userMsg.clientId = newChatClientId();
        userMsg.failed = false;
        userMsg.failCause = null;
        _sending = true;
      });
      await _streamOrSend(_active!.id, edited.trim(), userMsg);
    }
  }

  /// aifinal: extra fields for this turn. photo_job = the latest answered
  /// photo of this chat (within its last 12 turns) so a follow-up question
  /// can be about that photo without re-sending it.
  Map<String, Object?> _turnExtra() {
    final out = <String, Object?>{
      if (_level != null) 'level': _level,
      if (_follow != null) 'follow': _follow,
    };
    _follow = null; // gap-aichat: one turn only
    final recent = _msgs.length > 12 ? _msgs.sublist(_msgs.length - 12) : _msgs;
    for (final m in recent.reversed) {
      final id = m.photo?.answeredJobId;
      if (id != null) {
        out['photo_job'] = id;
        break;
      }
    }
    return out;
  }

  // h1-home: attach a photo and ask about it (typed text = the question).
  Future<void> _attachPhoto(Uint8List bytes) async {
    final q = _input.text.trim();
    _input.clear();
    // round 2: the photo belongs to this chat (saved there as text)
    final session = await _ensureSession();
    if (!mounted) return;
    setState(() => _msgs.add(_Msg(
        user: true,
        text: q,
        photo: ChatPhotoRequest(bytes, q)..sessionId = session?.id)));
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) {
        _scroll.animateTo(_scroll.position.maxScrollExtent,
            duration: Motion.base, curve: Curves.easeOut);
      }
    });
  }

  // ---------------- helpers ----------------
  void _snack(String msg) {
    final m = ScaffoldMessenger.of(context);
    m.clearSnackBars();
    m.showSnackBar(SnackBar(content: Text(msg)));
  }

  Future<String?> _promptText(
      {required String title, String initial = '', String? hint}) async {
    final ctrl = TextEditingController(text: initial);
    return showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(title),
        content: TextField(
          controller: ctrl,
          autofocus: true,
          minLines: 1,
          maxLines: 5,
          decoration: InputDecoration(hintText: hint),
        ),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx), child: Text(t.aichatCancel)),
          FilledButton(
              onPressed: () => Navigator.pop(ctx, ctrl.text),
              child: Text(t.aichatSave)),
        ],
      ),
    );
  }

  // ---------------- build ----------------
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(_active == null
            ? t.aichatTitle
            : (_active!.title.isEmpty ? t.aichatUntitled : _active!.title)),
        actions: [
          IconButton(
            key: const ValueKey('aichat_conv_start'),
            tooltip: _loop.active ? t.aivConvEnd : t.aivConvStart,
            isSelected: _loop.active,
            icon: Icon(_loop.active
                ? Icons.stop_circle_rounded
                : Icons.record_voice_over_rounded),
            onPressed: (_sending && !_loop.active) ? null : _toggleLoop,
          ),
          IconButton(
            tooltip: t.aichatHistory,
            icon: const Icon(Icons.history_rounded),
            onPressed: _openHistory,
          ),
          IconButton(
            tooltip: t.aichatNewChat,
            icon: const Icon(Icons.add_comment_rounded),
            onPressed: _newChat,
          ),
        ],
      ),
      body: Column(children: [
        if (_offlineCopy) _offlineStrip(),
        Expanded(child: _body()),
        if (_loop.active ||
            (widget.debugLoopPhase != null && !_debugLoopEnded))
          _loopBar(),
        // aifinal PART 3: answer level picker (hidden while the owner switch is off)
        AiLevelPicker(
            load: () => _api.getJson('/chat/levels'),
            welcome: () => _api.postJson('/chat/welcome-credits', {}),
            onChanged: (l) => _level = l),
        _inputBar(),
      ]),
    );
  }

  Widget _body() {
    if (_loadingThread) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_threadError) {
      return Center(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Text(t.aichatLoadFailed, textAlign: TextAlign.center),
          const SizedBox(height: Gap.md),
          FilledButton(
            onPressed: () => _active == null ? null : _openSession(_active!),
            child: Text(t.aichatRetry),
          ),
        ]),
      );
    }
    if (_msgs.isEmpty) return _welcome();
    // aivoice: the no-key strip is the thread's first row (it scrolls away,
    // so at 200% font it can never push the input off the screen).
    final lead = _noKey ? 1 : 0;
    return ListView.builder(
      controller: _scroll,
      padding: const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, Gap.sm),
      itemCount: _msgs.length + lead,
      itemBuilder: (_, i) => i < lead
          ? Padding(
              padding: const EdgeInsets.only(bottom: Gap.sm),
              child: ClipRRect(
                  borderRadius: BorderRadius.circular(Radii.md),
                  child: _noKeyStrip()))
          : _bubble(_msgs[i - lead], i - lead),
    );
  }

  Widget _welcome() {
    final scheme = Theme.of(context).colorScheme;
    // designv2: a short page — build it all (the no-key note under the
    // starting points stays in the tree for TalkBack / tests)
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.xl, Gap.lg, Gap.md),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Center(
          child: Container(
            width: 76,
            height: 76,
            decoration: BoxDecoration(
              gradient: Brand.gradient,
              borderRadius: BorderRadius.circular(20),
            ),
            child:
                const Icon(Icons.auto_awesome_rounded, color: Colors.white, size: 38),
          ),
        ),
        const SizedBox(height: Gap.lg),
        Text(t.aichatWelcomeHeadline,
            textAlign: TextAlign.center,
            style: Theme.of(context)
                .textTheme
                .headlineSmall
                ?.copyWith(fontWeight: FontWeight.w800)),
        const SizedBox(height: Gap.sm),
        Text(t.aichatWelcomeBody,
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: scheme.onSurfaceVariant)),
        const SizedBox(height: Gap.xl),
        // Premium QA: welcome state offers real starting points (tap = send).
        for (final (icon, text) in [
          (Icons.edit_note_rounded, t.a1AiSugLeave),
          (Icons.summarize_rounded, t.a1AiSugWeek),
          (Icons.campaign_rounded, t.a1AiSugShop),
          (Icons.receipt_long_rounded, t.a1AiSugBill),
        ])
          // designv2: the starting points come first (the action), as
          // "alive" V2 cards; the no-key note follows, calm and flat.
          Padding(
            padding: const EdgeInsets.only(bottom: Gap.sm),
            child: DsSurface(
              onTap: _sending ? null : () => _send(text),
              padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.md),
              child: Row(children: [
                Container(
                  width: 36,
                  height: 36,
                  decoration: BoxDecoration(
                    color: DsTokens.of(context).primarySoft,
                    borderRadius: BorderRadius.circular(DsRadius.button),
                  ),
                  child: Icon(icon, size: 20, color: scheme.primary),
                ),
                const SizedBox(width: Gap.md),
                Expanded(
                    child: Text(text, style: Theme.of(context).textTheme.bodyLarge)),
                Icon(Icons.north_east_rounded, size: 18, color: scheme.onSurfaceVariant),
              ]),
            ),
          ),
        if (_noKey) ...[
          const SizedBox(height: Gap.md),
          _noKeyCard(scheme),
        ],
      ]),
    );
  }

  // ---------------- bubble ----------------
  Widget _bubble(_Msg m, int i) {
    final photo = m.photo;
    if (photo != null) {
      return ChatPhotoTurn(request: photo, direct: true, sessionId: photo.sessionId);
    }
    final scheme = Theme.of(context).colorScheme;
    final isLastAssistant = !m.user && i == _msgs.length - 1 && !m.streaming;
    final isLastUserEditable = m.user &&
        !_sending &&
        _msgs.skip(i + 1).every((x) => !x.user); // last user turn

    final bubble = Container(
      constraints:
          BoxConstraints(maxWidth: MediaQuery.of(context).size.width * 0.80),
      padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.md),
      decoration: BoxDecoration(
        // designv2: assistant turns sit on a white V2 card with a hairline
        // border; the user's turns are the primary blue.
        color: m.user ? scheme.primary : DsTokens.of(context).card,
        border: m.user ? null : Border.all(color: DsTokens.of(context).border),
        borderRadius: BorderRadius.only(
          topLeft: const Radius.circular(18),
          topRight: const Radius.circular(18),
          bottomLeft: Radius.circular(m.user ? 18 : 4),
          bottomRight: Radius.circular(m.user ? 4 : 18),
        ),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        if (m.streaming && m.text.isEmpty)
          _TypingDots(color: scheme.onSurfaceVariant)
        else
          _assistantText(m, scheme),
        for (final c in m.cards) ChatCard(c),
        if (!m.user && m.isBrain && !m.streaming) _offlineChip(scheme),
      ]),
    );

    if (m.user) {
      return Align(
        alignment: Alignment.centerRight,
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: Gap.xs),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              bubble,
              if (m.failed)
                FailedSendRow(
                    cause: m.failCause,
                    onRetry: _sending ? null : () => _retry(m)),
              if (isLastUserEditable && !m.failed)
                TextButton.icon(
                  onPressed: _editLastUser,
                  icon: const Icon(Icons.edit_rounded, size: 15),
                  label: Text(t.aichatEdit),
                  // aivoice: 48dp touch target (was compact = 40dp)
                  style: TextButton.styleFrom(
                      minimumSize: const Size(48, 48),
                      foregroundColor: scheme.onSurfaceVariant),
                ),
            ],
          ),
        ),
      );
    }
    // ai-report: every finished server answer can be reported (long-press
    // menu + flag). Local notices ("send failed") have no id/source.
    final report = !m.streaming &&
            m.text.trim().isNotEmpty &&
            (m.id != null || m.source != null)
        ? AiReportTarget(
            surface: 'chat',
            text: m.text,
            messageId: m.id,
            sessionId: _active?.id)
        : null;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: Gap.xs),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        _avatar(scheme),
        const SizedBox(width: Gap.sm),
        Flexible(
          child:
              Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            report == null
                ? bubble
                : AiAnswerLongPress(target: report, child: bubble),
            // aibar: what this answer really cost (credits + balance after)
            // aifinal PART 6: every AI answer is labelled "AI generated"
            if (!m.streaming && AiGeneratedLabel.shows(m.meta, m.source))
              const AiGeneratedLabel(),
            if (!m.streaming && AiCreditLine.shows(m.meta)) AiCreditLine(m.meta),
            if (!m.streaming && AiBetterHint.shows(m.meta)) AiBetterHint(m.meta),
            if (!m.streaming && AiActionButtons.shows(m.meta)) AiActionButtons(m.meta),
            // gap-aichat: Continue after a cut answer / More detail
            if (isLastAssistant && m.text.isNotEmpty) _followRow(m),
            if (isLastAssistant && m.text.isNotEmpty) _assistantActions(m),
          ]),
        ),
        if (report != null) AiReportButton(target: report),
      ]),
    );
  }

  Widget _avatar(ColorScheme scheme) => Container(
        width: 28,
        height: 28,
        decoration: BoxDecoration(
          gradient: Brand.gradient,
          borderRadius: BorderRadius.circular(Radii.sm),
        ),
        child: const Icon(Icons.auto_awesome_rounded, color: Colors.white, size: 16),
      );

  Widget _offlineChip(ColorScheme scheme) => Padding(
        padding: const EdgeInsets.only(top: Gap.sm),
        child: Tooltip(
          message: t.aichatOfflineAnswerHint,
          child: Container(
            padding:
                const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: 3),
            decoration: BoxDecoration(
              color: scheme.secondaryContainer,
              borderRadius: BorderRadius.circular(Radii.pill),
            ),
            child: Row(mainAxisSize: MainAxisSize.min, children: [
              Icon(Icons.cloud_off_rounded,
                  size: 13, color: scheme.onSecondaryContainer),
              const SizedBox(width: Gap.xs),
              // aivoice: 200% font — wraps instead of overflowing
              Flexible(
                child: Text(t.aichatOfflineAnswer,
                    style: AType.labelSmall.copyWith(
                        fontWeight: FontWeight.w600,
                        color: scheme.onSecondaryContainer)),
              ),
            ]),
          ),
        ),
      );

  /// gap-aichat (owner AI answer rule): an answer cut at its length limit
  /// ends at a full sentence and offers Continue from the cut point (free on
  /// the server while `continue_free`); a finished AI answer offers More
  /// detail. Before, only the home chat had these — Assisto AI had none.
  Widget _followRow(_Msg m) {
    final cut = m.meta['cut'] == true;
    final ai = m.meta['source'] == 'ai' || m.source == 'ai';
    if (!cut && !ai) return const SizedBox.shrink();
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.only(top: Gap.xs),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        if (cut)
          Padding(
            padding: const EdgeInsets.only(left: Gap.xs, bottom: Gap.xs),
            child: Text(
              m.meta['continue_free'] == false
                  ? t.gapAichatCutHintPaid
                  : t.gapAichatCutHint,
              key: const ValueKey('aichat_cut_hint'),
              style: AType.labelSmall.copyWith(color: scheme.onSurfaceVariant),
            ),
          ),
        if (cut)
          FilledButton.tonalIcon(
            key: const ValueKey('aichat_continue'),
            style: FilledButton.styleFrom(minimumSize: const Size(48, 48)),
            onPressed: _sending ? null : () => _sendFollow('continue', t.aiContinue),
            icon: const Icon(Icons.play_arrow_rounded, size: 18),
            label: Text(t.aiContinue),
          )
        else
          TextButton.icon(
            key: const ValueKey('aichat_more'),
            style: TextButton.styleFrom(
                minimumSize: const Size(48, 48),
                foregroundColor: scheme.primary,
                padding: const EdgeInsets.symmetric(horizontal: Gap.sm)),
            onPressed: _sending ? null : () => _sendFollow('more', t.aiMoreDetail),
            icon: const Icon(Icons.unfold_more_rounded, size: 18),
            label: Text(t.aiMoreDetail),
          ),
      ]),
    );
  }

  Future<void> _sendFollow(String kind, String label) async {
    if (_sending) return;
    _follow = kind;
    await _send(label);
    _follow = null;
  }

  Widget _assistantActions(_Msg m) {
    final scheme = Theme.of(context).colorScheme;
    // aivoice: 48dp touch targets (was compact = 40dp).
    final style = TextButton.styleFrom(
        minimumSize: const Size(48, 48),
        foregroundColor: scheme.onSurfaceVariant,
        padding: const EdgeInsets.symmetric(horizontal: Gap.sm));
    return Wrap(children: [
      TextButton.icon(
          onPressed: () => _copy(m),
          icon: const Icon(Icons.copy_rounded, size: 15),
          label: Text(t.aichatCopy),
          style: style),
      TextButton.icon(
          onPressed: () => _share(m),
          icon: const Icon(Icons.ios_share_rounded, size: 15),
          label: Text(t.aichatShare),
          style: style),
      TextButton.icon(
          onPressed: _sending ? null : () => _regenerate(m),
          icon: const Icon(Icons.refresh_rounded, size: 15),
          label: Text(t.aichatRegenerate),
          style: style),
      // aivoice: read this answer aloud (ChatGPT "Read aloud").
      TextButton.icon(
          key: const ValueKey('aichat_listen'),
          onPressed: () => _toggleRead(m),
          icon: Icon(
              _speaker.isSpeaking(m.speakKey)
                  ? Icons.stop_rounded
                  : Icons.volume_up_rounded,
              size: 15),
          label: Text(_speaker.isSpeaking(m.speakKey)
              ? t.aivStopReading
              : t.aivListen),
          style: style),
    ]);
  }

  // ---------------- aivoice: honest state strips ----------------
  List<String> _freeLines() {
    final codes = (_aiStatus?['free'] is List)
        ? (_aiStatus!['free'] as List).map((e) => '$e').toList()
        : const ['own_data', 'app_help', 'phone_commands', 'voice_input'];
    return [for (final c in codes) _freeLine(c)]
        .where((l) => l.isNotEmpty)
        .toList();
  }

  String _freeLine(String code) => switch (code) {
        'own_data' => t.aivFreeOwnData,
        'app_help' => t.aivFreeAppHelp,
        'phone_commands' => t.aivFreePhoneCommands,
        'voice_input' => t.aivFreeVoiceInput,
        _ => '',
      };

  bool get _paused => _aiStatus?['reason'] == 'paused';

  Widget _noKeyCard(ColorScheme scheme) {
    return Container(
      key: const ValueKey('aichat_nokey_card'),
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(
        color: DsTokens.of(context).cardAlt,
        border: Border.all(color: DsTokens.of(context).border),
        borderRadius: BorderRadius.circular(DsRadius.card),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(Icons.key_off_rounded,
              size: 20, color: scheme.onSecondaryContainer),
          const SizedBox(width: Gap.sm),
          Expanded(
            child: Semantics(
              header: true,
              container: true, // TalkBack reads the title alone as a heading
              child: Text(_paused ? t.aivPausedTitle : t.aivNoKeyTitle,
                  style: Theme.of(context).textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w800,
                      color: scheme.onSecondaryContainer)),
            ),
          ),
        ]),
        const SizedBox(height: Gap.xs),
        Text(_paused ? t.aivPausedBody : t.aivNoKeyBody,
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onSecondaryContainer)),
        const SizedBox(height: Gap.xs),
        for (final line in _freeLines())
          Padding(
            padding: const EdgeInsets.only(top: Gap.xs),
            child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Icon(Icons.check_circle_rounded,
                  size: 16, color: scheme.onSecondaryContainer),
              const SizedBox(width: Gap.sm),
              Expanded(
                  child: Text(line,
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                          color: scheme.onSecondaryContainer))),
            ]),
          ),
      ]),
    );
  }

  /// In a thread: one line; tap opens the full card (what still works).
  Widget _noKeyStrip() {
    final scheme = Theme.of(context).colorScheme;
    return Material(
      color: scheme.secondaryContainer,
      child: InkWell(
        key: const ValueKey('aichat_nokey_strip'),
        onTap: () => setState(() => _noKeyOpen = !_noKeyOpen),
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: 48),
          child: Padding(
            padding: const EdgeInsets.symmetric(
                horizontal: Gap.md, vertical: Gap.sm),
            child: _noKeyOpen
                ? _noKeyCard(scheme)
                : Row(children: [
                    Icon(Icons.key_off_rounded,
                        size: 18, color: scheme.onSecondaryContainer),
                    const SizedBox(width: Gap.sm),
                    Expanded(
                        child: Text(
                            _paused ? t.aivPausedTitle : t.aivNoKeyTitle,
                            style: TextStyle(
                                fontWeight: FontWeight.w700,
                                color: scheme.onSecondaryContainer))),
                    Icon(Icons.expand_more_rounded,
                        color: scheme.onSecondaryContainer),
                  ]),
          ),
        ),
      ),
    );
  }

  Widget _offlineStrip() {
    final scheme = Theme.of(context).colorScheme;
    return Material(
      key: const ValueKey('aichat_offline_strip'),
      color: scheme.tertiaryContainer,
      child: Padding(
        padding:
            const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.xs),
        child: Row(children: [
          Icon(Icons.cloud_off_rounded,
              size: 18, color: scheme.onTertiaryContainer),
          const SizedBox(width: Gap.sm),
          Expanded(
              child: Text(t.aivOfflineCopy,
                  style: TextStyle(color: scheme.onTertiaryContainer))),
          TextButton(
            style: TextButton.styleFrom(
                minimumSize: const Size(48, 48),
                foregroundColor: scheme.onTertiaryContainer),
            onPressed: _active == null ? null : () => _openSession(_active!),
            child: Text(t.aichatRetry),
          ),
        ]),
      ),
    );
  }

  /// The live state of the voice conversation: what Assisto is doing now,
  /// and the End control (always one tap away).
  Widget _loopBar() {
    final scheme = Theme.of(context).colorScheme;
    final phase = widget.debugLoopPhase ?? _loop.phase;
    final (icon, label) = switch (phase) {
      LoopPhase.listening => (Icons.mic_rounded, t.aivConvListening),
      LoopPhase.thinking => (Icons.more_horiz_rounded, t.aivConvThinking),
      LoopPhase.speaking => (Icons.volume_up_rounded, t.aivConvSpeaking),
      LoopPhase.off => (Icons.mic_off_rounded, ''),
    };
    final live = phase == LoopPhase.listening;
    return Container(
      key: const ValueKey('aichat_conv_bar'),
      margin: const EdgeInsets.fromLTRB(Gap.md, Gap.xs, Gap.md, 0),
      padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.xs),
      decoration: BoxDecoration(
        color: live ? scheme.errorContainer : scheme.primaryContainer,
        borderRadius: BorderRadius.circular(Radii.md),
      ),
      child: Row(children: [
        Icon(icon,
            color: live ? scheme.onErrorContainer : scheme.onPrimaryContainer),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Semantics(
            liveRegion: true,
            child: Text(label,
                style: TextStyle(
                    fontWeight: FontWeight.w700,
                    color: live
                        ? scheme.onErrorContainer
                        : scheme.onPrimaryContainer)),
          ),
        ),
        FilledButton.tonal(
          key: const ValueKey('aichat_conv_end'),
          style: FilledButton.styleFrom(minimumSize: const Size(48, 48)),
          onPressed: () {
            if (widget.debugLoopPhase != null) {
              setState(() => _debugLoopEnded = true);
            }
            _loop.stop();
          },
          child: Text(t.aivConvEnd),
        ),
      ]),
    );
  }

  // Markdown/code: flutter_markdown is NOT a dependency (confirmed in
  // pubspec), so we render plain text with a light fenced-code-block style
  // rather than adding a native/heavy plugin. Fenced ``` blocks become a
  // monospace surface; everything else is plain body text.
  Widget _assistantText(_Msg m, ColorScheme scheme) {
    if (m.text.isEmpty && !m.user) return const SizedBox.shrink();
    if (m.user) {
      return Text(m.text,
          style: TextStyle(color: scheme.onPrimary, height: 1.45));
    }
    // aifinal PART 1b: assistant prose renders as safe markdown.
    Widget md(String s) => AiMarkdown(
        text: s, color: scheme.onSurface, linkColor: scheme.primary);
    if (!m.text.contains('```')) return md(m.text);
    // Split on fenced code blocks (``` ... ```), keeping text segments plain
    // and code segments in a mono surface.
    final parts = m.text.split('```');
    final widgets = <Widget>[];
    for (var i = 0; i < parts.length; i++) {
      final seg = parts[i];
      if (seg.isEmpty) continue;
      final isCode = i.isOdd;
      if (isCode) {
        // Drop a leading language token (e.g. "dart\n...").
        var code = seg;
        final nl = code.indexOf('\n');
        if (nl > 0 && !code.substring(0, nl).contains(' ')) {
          code = code.substring(nl + 1);
        }
        widgets.add(Container(
          width: double.infinity,
          margin: const EdgeInsets.symmetric(vertical: Gap.xs),
          padding: const EdgeInsets.all(Gap.sm),
          decoration: BoxDecoration(
            color: scheme.surface,
            borderRadius: BorderRadius.circular(Radii.sm),
            border:
                Border.all(color: scheme.outlineVariant.withValues(alpha: 0.6)),
          ),
          child: SelectableText(code.trimRight(),
              style: AType.bodyMedium.copyWith(fontFamily: 'monospace', height: 1.4)),
        ));
      } else {
        widgets.add(md(seg.trim()));
      }
    }
    return Column(
        crossAxisAlignment: CrossAxisAlignment.start, children: widgets);
  }

  // ---------------- input ----------------
  Widget _inputBar() {
    final scheme = Theme.of(context).colorScheme;
    return SafeArea(
      top: false,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(Gap.md, Gap.xs, Gap.md, Gap.sm),
        child: Row(children: [
          Expanded(
            child: TextField(
              controller: _input,
              focusNode: _inputFocus,
              textInputAction: TextInputAction.send,
              onSubmitted: (_) => _send(),
              minLines: 1,
              maxLines: 5,
              keyboardType: TextInputType.multiline,
              decoration: InputDecoration(
                hintText:
                    _voice.listening ? t.aichatListening : t.aichatInputHint,
                filled: true,
                fillColor: DsTokens.of(context).card,
                contentPadding: const EdgeInsets.symmetric(
                    horizontal: Gap.lg, vertical: Gap.md),
                border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(Radii.pill),
                    borderSide: BorderSide(color: DsTokens.of(context).border)),
                enabledBorder: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(Radii.pill),
                    borderSide: BorderSide(color: DsTokens.of(context).border)),
              ),
            ),
          ),
          ChatPhotoAttachButton(onPicked: _attachPhoto, enabled: !_sending),
          VoiceMicButton(voice: _voice, input: _input),
          // While a reply is in flight, the send button becomes a Stop control.
          _sending
              ? IconButton.filled(
                  onPressed: _stop,
                  tooltip: t.aichatStop,
                  icon: const Icon(Icons.stop_rounded),
                )
              : IconButton.filled(
                  onPressed: () => _send(),
                  tooltip: t.aichatSend,
                  icon: const Icon(Icons.arrow_upward_rounded)),
        ]),
      ),
    );
  }
}

/// Animated "typing" dots shown while a streamed reply has no text yet.
class _TypingDots extends StatefulWidget {
  final Color color;
  const _TypingDots({required this.color});
  @override
  State<_TypingDots> createState() => _TypingDotsState();
}

class _TypingDotsState extends State<_TypingDots>
    with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
      vsync: this, duration: const Duration(milliseconds: 1000))
    ..repeat();

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _c,
      builder: (_, __) {
        return Row(mainAxisSize: MainAxisSize.min, children: [
          for (var i = 0; i < 3; i++)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: Gap.xxs),
              child: Opacity(
                opacity:
                    0.3 + 0.7 * ((((_c.value + i / 3) % 1) - 0.5).abs() * 2),
                child: Container(
                  width: 7,
                  height: 7,
                  decoration: BoxDecoration(
                      color: widget.color, shape: BoxShape.circle),
                ),
              ),
            ),
        ]);
      },
    );
  }
}

/// The sessions history sheet: search, New chat, and per-session rename / pin /
/// delete. Returns the chosen [_Session] (empty id = New chat), or null.
class _HistorySheet extends StatefulWidget {
  final String? activeId;

  /// h3-rel row 1: told the id of each chat deleted from this sheet.
  final void Function(String id)? onDeleted;
  const _HistorySheet({this.activeId, this.onDeleted});
  @override
  State<_HistorySheet> createState() => _HistorySheetState();
}

class _HistorySheetState extends State<_HistorySheet> {
  final _searchCtrl = TextEditingController();
  List<_Session> _sessions = [];
  bool _loading = true;
  bool _error = false;
  Object? _failCause; // qa2: why it failed (5xx = our server, not the internet)
  String _q = '';
  Timer? _debounce;

  AppLocalizations get t => AppLocalizations.of(context);
  ApiClient get _api => context.read<AppState>().api;

  /// aifinal PART 3: the answer level the user picked (null = levels off).
  String? _level;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = false;
    });
    try {
      final rows = await _api.chatSessions(query: _q.isEmpty ? null : _q);
      // Home-chat threads reopen on home (sidebar), not inside AI chat.
      final list = rows
          .where((r) => r['source'] != 'home')
          .map(_Session.fromJson)
          .toList();
      // Pinned first, then as the server ordered them.
      list.sort((a, b) => (b.pinned ? 1 : 0).compareTo(a.pinned ? 1 : 0));
      if (mounted) {
        setState(() {
          _sessions = list;
          _loading = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _loading = false;
          _error = true;
          _failCause = e;
        });
      }
    }
  }

  void _onSearch(String v) {
    _q = v;
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 300), _load);
  }

  Future<void> _rename(_Session s) async {
    final ctrl = TextEditingController(text: s.title);
    final name = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(t.aichatRename),
        content: TextField(
          controller: ctrl,
          autofocus: true,
          decoration: InputDecoration(hintText: t.aichatRenameHint),
        ),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx), child: Text(t.aichatCancel)),
          FilledButton(
              onPressed: () => Navigator.pop(ctx, ctrl.text),
              child: Text(t.aichatSave)),
        ],
      ),
    );
    if (name == null || name.trim().isEmpty) return;
    try {
      await _api.chatUpdateSession(s.id, title: name.trim());
      if (mounted) setState(() => s.title = name.trim());
    } catch (e) {
      showActionFailed(context, 'aichat.rename', e); // db1
    }
  }

  Future<void> _togglePin(_Session s) async {
    try {
      await _api.chatUpdateSession(s.id, pinned: !s.pinned);
      if (mounted) {
        setState(() {
          s.pinned = !s.pinned;
          _sessions
              .sort((a, b) => (b.pinned ? 1 : 0).compareTo(a.pinned ? 1 : 0));
        });
      }
    } catch (e) {
      showActionFailed(context, 'aichat.pin', e); // db1
    }
  }

  Future<void> _delete(_Session s) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        content: Text(t.aichatDeleteConfirm),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: Text(t.aichatCancel)),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: Brand.dangerButton(),
            child: Text(t.aichatDelete),
          ),
        ],
      ),
    );
    if (ok != true) return;
    try {
      await _api.chatDeleteSession(s.id);
      await ChatSessionActions.forgetLocalCopy(s.id); // h3-rel row 1
      widget.onDeleted?.call(s.id);
      if (mounted) setState(() => _sessions.remove(s));
    } catch (e) {
      showActionFailed(context, 'aichat.delete', e); // db1
    }
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return SafeArea(
      child: SizedBox(
        height: MediaQuery.of(context).size.height * 0.8,
        child: Column(children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.sm),
            child: Row(children: [
              Expanded(
                  child: Text(t.aichatHistory,
                      style: Theme.of(context).textTheme.titleLarge)),
              FilledButton.tonalIcon(
                onPressed: () =>
                    Navigator.pop(context, _Session('', '', false, '', '')),
                icon: const Icon(Icons.add_comment_rounded, size: 18),
                label: Text(t.aichatNewChat),
              ),
            ]),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: Gap.lg),
            child: TextField(
              controller: _searchCtrl,
              onChanged: _onSearch,
              decoration: InputDecoration(
                isDense: true,
                prefixIcon: const Icon(Icons.search_rounded, size: 20),
                hintText: t.aichatSearchHint,
              ),
            ),
          ),
          const SizedBox(height: Gap.sm),
          Expanded(child: _list(scheme)),
        ]),
      ),
    );
  }

  Widget _list(ColorScheme scheme) {
    if (_loading) return const Center(child: CircularProgressIndicator());
    if (_error) {
      return Center(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Text(honestFailText(t, _failCause, otherwise: t.aichatLoadFailed), textAlign: TextAlign.center),
          const SizedBox(height: Gap.md),
          FilledButton(onPressed: _load, child: Text(t.aichatRetry)),
        ]),
      );
    }
    if (_sessions.isEmpty) {
      final searching = _q.trim().isNotEmpty;
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(Gap.xl),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Icon(searching ? Icons.search_off_rounded : Icons.chat_bubble_outline_rounded,
                size: 40, color: scheme.onSurfaceVariant),
            const SizedBox(height: Gap.md),
            Text(searching ? t.aichatNoSearchResults : t.aichatNoChats,
                style: const TextStyle(fontWeight: FontWeight.w700)),
            if (!searching) ...[
              const SizedBox(height: Gap.xs),
              Text(t.aichatNoChatsBody,
                  textAlign: TextAlign.center,
                  style: TextStyle(color: scheme.onSurfaceVariant)),
            ],
          ]),
        ),
      );
    }
    return ListView.builder(
      itemCount: _sessions.length,
      itemBuilder: (_, i) {
        final s = _sessions[i];
        final active = s.id == widget.activeId;
        return ListTile(
          selected: active,
          selectedTileColor: scheme.secondaryContainer.withValues(alpha: 0.4),
          leading: Icon(s.pinned ? Icons.push_pin_rounded : Icons.chat_bubble_outline_rounded,
              color: s.pinned ? scheme.primary : scheme.onSurfaceVariant),
          title: Text(s.title.isEmpty ? t.aichatUntitled : s.title,
              maxLines: 1, overflow: TextOverflow.ellipsis),
          subtitle: _subtitle(s, scheme),
          onTap: () => Navigator.pop(context, s),
          trailing: PopupMenuButton<String>(
            onSelected: (v) {
              switch (v) {
                case 'rename':
                  _rename(s);
                  break;
                case 'pin':
                  _togglePin(s);
                  break;
                case 'delete':
                  _delete(s);
                  break;
              }
            },
            itemBuilder: (_) => [
              PopupMenuItem(value: 'rename', child: Text(t.aichatRename)),
              PopupMenuItem(
                  value: 'pin',
                  child: Text(s.pinned ? t.aichatUnpin : t.aichatPin)),
              PopupMenuItem(value: 'delete', child: Text(t.aichatDelete)),
            ],
          ),
        );
      },
    );
  }

  Widget? _subtitle(_Session s, ColorScheme scheme) {
    final parts = <String>[];
    if (s.snippet.isNotEmpty) parts.add(s.snippet);
    final rel = _relative(s.updated);
    if (rel.isNotEmpty) parts.add(t.aichatUpdatedRelative(rel));
    if (parts.isEmpty) return null;
    return Text(parts.join(' · '),
        maxLines: 1, overflow: TextOverflow.ellipsis);
  }

  // A compact relative time ("5m", "3h", "2d"), Bangla-digit aware.
  String _relative(String iso) {
    final d = DateTime.tryParse(iso);
    if (d == null) return '';
    final diff = DateTime.now().difference(d);
    int n;
    String unit;
    if (diff.inMinutes < 1) {
      return '';
    } else if (diff.inHours < 1) {
      n = diff.inMinutes;
      unit = 'm';
    } else if (diff.inDays < 1) {
      n = diff.inHours;
      unit = 'h';
    } else {
      n = diff.inDays;
      unit = 'd';
    }
    return '${fmtInt(context, n)}$unit';
  }
}
