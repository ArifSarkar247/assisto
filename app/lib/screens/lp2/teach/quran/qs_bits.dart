/// quranshikhi — shared pieces of the Quran Shikhi screens:
///  * [QsMeaning]: the Bangla AND English meaning of an ayah, shown VERBATIM
///    from QuranEnc (Abu Bakr Zakaria / Saheeh International) with publisher,
///    source and version under each — the course itself carries no meaning.
///  * [QsListen]: the licensed Quran Foundation per-ayah recitation, normal
///    and slow (the same recording at 0.6x). Streamed, never saved. Letters
///    and syllables have no licensed recording yet, so the row says so — it
///    never plays a machine voice for Quran letters.
/// No ads anywhere here. No AI is called from here, ever.
library;

import 'dart:async';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../../audio/audio_route_service.dart';
import '../../../../ds/ds.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../quran/quran_ayah_audio.dart' show qvBannedAudio;
import '../../../../quran/quran_bilingual_api.dart';
import '../../../../state.dart';
import '../../../../theme.dart';
import '../../../../widgets/local_digits.dart';
import '../teach_api.dart';
import 'qs_trace.dart' show kQsArabicFont;

/// Tests replace the ayah player: (url, rate) -> 'ok' | 'failed'.
@visibleForTesting
Future<String> Function(String url, double rate)? debugQsPlay;

/// Tests replace the server GET used for meaning / audio lookups.
@visibleForTesting
Future<Map<String, dynamic>> Function(String path)? debugQsGet;

QuranBilingualApi qsQuranApi(BuildContext context) {
  final g = debugQsGet;
  if (g != null) return QuranBilingualApi(g);
  final api = context.read<AppState>().api;
  return QuranBilingualApi((p) => api.getJson(p));
}

/// Arabic text style for Quran Shikhi (Amiri Quran: full harakat + Uthmani marks).
TextStyle qsArabicStyle(BuildContext context, String type) {
  final t = Theme.of(context).colorScheme.ds;
  final size = switch (type) {
    'letter' => 84.0,
    'sound' => 64.0,
    'word' => 46.0,
    _ => 32.0,
  };
  return AType.bodyLarge.copyWith(
    fontFamily: kQsArabicFont,
    fontSize: size,
    height: type == 'ayah' ? 2.1 : 1.6,
    color: t.text,
  );
}

/// "Surah 112 · Ayah 1" style reference label (Bangla digits in Bangla).
String qsRefLabel(BuildContext context, Map<String, dynamic> ref) {
  final tr = AppLocalizations.of(context);
  return tr.qsRef(ld(context, '${ref['s']}'), ld(context, '${ref['a']}'));
}

/// The licensed recitation for one ayah: Listen / Slow buttons, or an honest
/// line when there is no licensed audio for this card.
class QsListen extends StatefulWidget {
  final Map<String, dynamic> audio;
  final VoidCallback? onListened;
  const QsListen({super.key, required this.audio, this.onListened});
  @override
  State<QsListen> createState() => _QsListenState();
}

class _QsListenState extends State<QsListen> {
  AudioPlayer? _player;
  bool _busy = false;
  double? _playing;

  @override
  void dispose() {
    _player?.dispose();
    super.dispose();
  }

  Future<void> _play(double rate) async {
    final tr = AppLocalizations.of(context);
    final s = tInt(widget.audio['s']), a = tInt(widget.audio['a']);
    setState(() => _busy = true);
    String? url;
    try {
      final qf = await qsQuranApi(context).qf(s, a);
      if (qf != null && qf['enabled'] == true) url = '${qf['audio_url'] ?? ''}';
    } catch (_) {
      url = null; // the honest "not switched on yet / failed" line below tells the learner
    }
    if (!mounted) return;
    if (url == null || url.isEmpty || qvBannedAudio(url)) {
      setState(() => _busy = false);
      ScaffoldMessenger.of(context)
        ..clearSnackBars()
        ..showSnackBar(SnackBar(content: Text(tr.qsAudioNotYet)));
      return;
    }
    var r = 'ok';
    try {
      final f = debugQsPlay;
      if (f != null) {
        r = await f(url, rate);
      } else {
        await AudioRouteService.instance.preparePlayback(AudioUse.media);
        final p = _player ??= AudioPlayer()..setReleaseMode(ReleaseMode.stop);
        await p.stop();
        await p.setPlaybackRate(rate);
        await p.play(UrlSource(url));
      }
    } catch (_) {
      r = 'failed';
    }
    if (!mounted) return;
    setState(() {
      _busy = false;
      _playing = r == 'ok' ? rate : null;
    });
    if (r == 'ok') {
      widget.onListened?.call();
    } else {
      ScaffoldMessenger.of(context)
        ..clearSnackBars()
        ..showSnackBar(SnackBar(content: Text(tr.qsAudioFailed)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    if (widget.audio['kind'] != 'qf_ayah') {
      return Row(
        key: const Key('qs-no-audio'),
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.volume_off_outlined, size: 20, color: t.muted),
          const SizedBox(width: Gap.xs),
          Expanded(
            child: Text(tr.qsNoLetterAudio, style: AType.bodySmall.copyWith(color: t.muted)),
          ),
        ],
      );
    }
    return Row(
      children: [
        Expanded(
          child: DsButton.secondary(
            key: const Key('qs-listen'),
            label: tr.ltListen,
            icon: _playing == 1.0 ? Icons.graphic_eq_rounded : Icons.volume_up_rounded,
            busy: _busy && _playing == null,
            onPressed: _busy ? null : () => _play(1.0),
          ),
        ),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: DsButton.secondary(
            key: const Key('qs-slow'),
            label: tr.ltSlow,
            icon: Icons.slow_motion_video_rounded,
            onPressed: _busy ? null : () => _play(0.6),
          ),
        ),
      ],
    );
  }
}

/// The publisher's name without a repeated "QuranEnc.com" (the source line
/// already names QuranEnc.com once: "publisher · QuranEnc.com · version").
String qsPublisher(String p) {
  var s = p.replaceAll(RegExp(r'\s*·\s*QuranEnc\.com\s*'), '').trim();
  final m = RegExp(r'^QuranEnc\.com\s*\((.*)\)$').firstMatch(s);
  if (m != null) s = m.group(1)!.trim();
  return s.isEmpty ? p : s;
}

/// Bangla + English meaning of one ayah from QuranEnc (both languages always —
/// the owner's Quran language rule), verbatim, with the source line.
class QsMeaning extends StatefulWidget {
  final int surah;
  final int ayah;
  const QsMeaning({super.key, required this.surah, required this.ayah});
  @override
  State<QsMeaning> createState() => _QsMeaningState();
}

class _QsMeaningState extends State<QsMeaning> {
  Map<String, dynamic>? _m;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void didUpdateWidget(covariant QsMeaning old) {
    super.didUpdateWidget(old);
    if (old.surah != widget.surah || old.ayah != widget.ayah) _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    Map<String, dynamic>? m;
    try {
      m = await qsQuranApi(context).meaning(widget.surah);
    } catch (_) {
      m = null;
    }
    if (mounted) {
      setState(() {
        _m = m;
        _loading = false;
      });
    }
  }

  Widget _one(BuildContext context, String lang) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final block = tMap(_m?[lang]);
    final it = qvItem(block, widget.ayah);
    final text = '${it?['text'] ?? ''}';
    if (text.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(bottom: Gap.sm),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            lang == 'bn' ? tr.qvLineBn : tr.qvLineEn,
            style: AType.labelMedium.copyWith(color: t.muted, fontWeight: FontWeight.w700),
          ),
          Text(
            text,
            key: Key('qs-meaning-$lang'),
            style: AType.bodyLarge.copyWith(color: t.text, height: 1.5),
          ),
          Text(
            tr.qvSourceQe(qsPublisher('${block['publisher'] ?? ''}'), ld(context, '${block['version'] ?? ''}')),
            style: AType.bodySmall.copyWith(color: t.muted),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    if (_loading) {
      return const Padding(padding: EdgeInsets.all(Gap.sm), child: LinearProgressIndicator(minHeight: 3));
    }
    final bn = qvItem(tMap(_m?['bn']), widget.ayah);
    final en = qvItem(tMap(_m?['en']), widget.ayah);
    if (bn == null && en == null) {
      return Row(
        key: const Key('qs-meaning-failed'),
        children: [
          Expanded(
            child: Text(tr.qsMeaningFailed, style: AType.bodyMedium.copyWith(color: t.muted)),
          ),
          TextButton(key: const Key('qs-meaning-retry'), onPressed: _load, child: Text(tr.ltRetry)),
        ],
      );
    }
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [_one(context, 'bn'), _one(context, 'en')]);
  }
}

/// The "under review" chip next to the Bangla pronunciation.
class QsPronReviewChip extends StatelessWidget {
  final bool human;
  const QsPronReviewChip({super.key, this.human = false});
  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final c = human ? Brand.success : Brand.warning;
    return Tooltip(
      message: human ? tr.qsPronReviewed : tr.qsPronUnderReviewNote,
      child: Container(
        key: const Key('qs-under-review'),
        padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xxs),
        decoration: BoxDecoration(color: c.withValues(alpha: 0.15), borderRadius: BorderRadius.circular(10)),
        child: Text(
          human ? tr.qsPronReviewedShort : tr.qsPronUnderReview,
          style: AType.labelMedium.copyWith(fontWeight: FontWeight.w700, color: Brand.onTint(context, c)),
        ),
      ),
    );
  }
}

/// Both languages of a {bn, en} pair (the Quran language rule): Bangla first.
class QsBoth extends StatelessWidget {
  final Object? pair;
  final TextStyle? style;
  final bool strongBangla;
  const QsBoth({super.key, required this.pair, this.style, this.strongBangla = false});
  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context).colorScheme.ds;
    final m = tMap(pair);
    final bn = '${m['bn'] ?? ''}'.trim();
    final en = '${m['en'] ?? ''}'.trim();
    final base = style ?? AType.bodyLarge;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (bn.isNotEmpty)
          Text(
            bn,
            style: base.copyWith(color: t.text, fontWeight: strongBangla ? FontWeight.w700 : null),
          ),
        if (en.isNotEmpty && en != bn) Text(en, style: base.copyWith(color: t.muted)),
      ],
    );
  }
}
