import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:speech_to_text/speech_recognition_result.dart';
import 'package:speech_to_text/speech_to_text.dart';

import '../audio/audio_route_service.dart';
import '../calls/call_log.dart';

/// meet05: AI notes in a meeting — THIS phone turns only ITS OWN speaker's
/// words into text (on the phone; never audio, never anyone else's voice)
/// and sends each finished sentence to the meeting (POST .../notes). It runs
/// only while AI notes are on, everyone was told (the enter notice), and my
/// mic is on. When the phone cannot listen during a call (some phones give
/// the microphone to the call only) it says so honestly instead of
/// pretending: [available] turns false and the call shows one line.
abstract class NotesEngine {
  Future<bool> init();
  Future<void> listen(
    String localeId,
    void Function(String text) onFinal,
    void Function() onDone,
  );
  Future<void> stop();
}

class SpeechNotesEngine implements NotesEngine {
  SpeechNotesEngine([SpeechToText? s]) : _s = s ?? SpeechToText();
  final SpeechToText _s;
  void Function()? _done;

  @override
  Future<bool> init() async {
    try {
      return await _s.initialize(
        onStatus: (st) {
          if (st == 'done' || st == 'notListening') _done?.call();
        },
        onError: (_) => _done?.call(),
      );
    } catch (e) {
      callLog('meeting_notes#1', e);
      return false;
    }
  }

  @override
  Future<void> listen(
    String localeId,
    void Function(String text) onFinal,
    void Function() onDone,
  ) async {
    _done = onDone;
    await _s.listen(
      onResult: (SpeechRecognitionResult r) {
        if (r.finalResult) onFinal(r.recognizedWords);
      },
      listenOptions: SpeechListenOptions(
        localeId: localeId,
        partialResults: false,
        cancelOnError: true,
        listenMode: ListenMode.dictation,
        listenFor: const Duration(minutes: 1),
        pauseFor: const Duration(seconds: 4),
      ),
    );
  }

  @override
  Future<void> stop() async {
    _done = null;
    try {
      await _s.stop();
    } catch (e) {
      callLog('meeting_notes#2', e);
    }
  }
}

class MeetingNotesListener extends ChangeNotifier {
  MeetingNotesListener({
    required this.engine,
    required this.send,
    required this.localeId,
    bool Function()? inCall,
  }) : _inCall = inCall ?? _callHoldsRoute;

  /// The meeting's call owns the audio route (AudioRouteService lease of
  /// use `call`): notes listen ONLY then and never move audio themselves.
  static bool _callHoldsRoute() =>
      AudioRouteService.instance.activeUses.contains(AudioUse.call);
  final bool Function() _inCall;

  final NotesEngine engine;
  final Future<void> Function(String text) send;
  final String localeId;

  bool _ready = false;
  bool _on = false;
  bool _disposed = false;
  bool? available;

  /// Sentences sent (tests / the debug line).
  int sent = 0;

  Future<void> setActive(bool on) async {
    if (_disposed || on == _on) return;
    if (on && !_inCall()) return; // no live call route: never listen
    _on = on;
    if (!on) {
      await engine.stop();
      return;
    }
    if (!_ready) {
      _ready = await engine.init();
      available = _ready;
      if (!_disposed) notifyListeners();
      if (!_ready) {
        _on = false;
        return;
      }
    }
    await _loop();
  }

  Future<void> _loop() async {
    if (!_on || _disposed) return;
    try {
      await engine.listen(localeId, _final, () {
        // the recognizer stops after a pause: listen again while on
        if (_on && !_disposed) {
          Future<void>.delayed(const Duration(milliseconds: 300), _loop);
        }
      });
    } catch (e) {
      callLog('meeting_notes#3', e);
      available = false;
      _on = false;
      if (!_disposed) notifyListeners();
    }
  }

  void _final(String text) {
    final t = text.trim();
    if (t.isEmpty || !_on) return;
    sent++;
    unawaited(
      send(t).catchError((Object e) {
        callLog('meeting_notes#4', e);
      }),
    );
  }

  @override
  void dispose() {
    _disposed = true;
    _on = false;
    unawaited(engine.stop());
    super.dispose();
  }
}
