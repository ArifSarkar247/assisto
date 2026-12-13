// pureadz (owner order 13 Dec, ASSISTO_ANDROID_STEPS.md): PureAdz SDK test
// screen — ONLY in the "Assisto Test" app (ASSISTO_STAGING), where the native
// side exists. Demo keys + forced test mode: every ad is a labelled TEST ad,
// never billed or paid. One banner (bottom of this screen) and one
// interstitial at a natural break (leaving this screen); never during a call.
// AdMob is untouched.
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../calls/call_runtime.dart';
import '../config.dart';

class PureAdzTest {
  static const _ch = MethodChannel('com.assisto/pureadz');

  /// Only the staging (Assisto Test) Android build carries the SDK.
  static bool get available =>
      AppConfig.staging && !kIsWeb && defaultTargetPlatform == TargetPlatform.android;

  static bool get _inCall =>
      CallRuntime.instance.activeCallId != null ||
      CallRuntime.instance.ongoing.value != null;

  static Future<bool> isTestMode() async {
    try {
      return await _ch.invokeMethod<bool>('isTestMode') ?? false;
    } catch (_) {
      return false;
    }
  }

  static Future<void> preloadInterstitial() async {
    try {
      await _ch.invokeMethod('preloadInterstitial');
    } catch (_) {}
  }

  /// Shows the interstitial if one is loaded and no call is going on.
  /// Never blocks: returns at once when there is nothing to show.
  static Future<bool> showInterstitial() async {
    if (_inCall) return false;
    try {
      return await _ch.invokeMethod<bool>('showInterstitial') ?? false;
    } catch (_) {
      return false;
    }
  }
}

/// Settings entry (Assisto Test only).
class PureAdzTestTile extends StatelessWidget {
  const PureAdzTestTile({super.key});

  @override
  Widget build(BuildContext context) {
    if (!PureAdzTest.available) return const SizedBox.shrink();
    return ListTile(
      leading: const Icon(Icons.science_outlined),
      title: const Text('PureAdz test ads'),
      subtitle: const Text('Test banner + test interstitial (never paid)'),
      onTap: () => Navigator.of(context).push(
          MaterialPageRoute(builder: (_) => const PureAdzTestScreen())),
    );
  }
}

class PureAdzTestScreen extends StatefulWidget {
  const PureAdzTestScreen({super.key});

  @override
  State<PureAdzTestScreen> createState() => _PureAdzTestScreenState();
}

class _PureAdzTestScreenState extends State<PureAdzTestScreen> {
  bool? _testMode;
  bool _leaving = false;

  @override
  void initState() {
    super.initState();
    PureAdzTest.isTestMode().then((v) {
      if (mounted) setState(() => _testMode = v);
    });
    PureAdzTest.preloadInterstitial();
  }

  // Natural break: the interstitial shows as the user leaves this screen.
  Future<void> _leave() async {
    if (_leaving) return;
    _leaving = true;
    await PureAdzTest.showInterstitial();
    if (mounted) Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _leave();
      },
      child: Scaffold(
        appBar: AppBar(title: const Text('PureAdz test ads')),
        body: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text('Test mode: ${_testMode == null ? '…' : (_testMode! ? 'ON' : 'OFF')}',
                style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 12),
            const Text('Every ad here is a labelled "Test Ad" from PureAdz '
                '(demo keys, forced test mode): never billed, never paid, '
                'never counted.'),
            const SizedBox(height: 12),
            const Text('Banner: at the bottom of this screen.\n'
                'Interstitial: shows once when you leave this screen '
                '(at most one every 2 minutes, never during a call).'),
          ],
        ),
        bottomNavigationBar: const SafeArea(
          child: SizedBox(
            height: 60,
            child: AndroidView(viewType: 'com.assisto/pureadz_banner'),
          ),
        ),
      ),
    );
  }
}
