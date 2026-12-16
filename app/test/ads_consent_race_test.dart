// e2e-19-54 (board row 54): Google's consent form is never skipped because a
// Settings status probe was running. The Settings page carries a banner AND
// the "Ads privacy" row; the row's probe (no form) used to share the in-flight
// consent gather, so the banner's request took the no-form answer and an EEA
// user never saw the form there.
import 'dart:async';

import 'package:assisto/ads/consent.dart';
import 'package:flutter_test/flutter_test.dart';

const _realAppId = 'ca-app-pub-1111111111111111~2222222222';

class _Ump implements ConsentBridge {
  final calls = <String>[];
  final gate = Completer<void>();
  UmpConsentStatus status = UmpConsentStatus.required;
  bool can = false;

  @override
  bool get linked => true;
  @override
  Future<bool> requestUpdate({required bool debugEea, required List<String> testDeviceIds}) async {
    calls.add('update');
    await gate.future; // slow network: the probe is still running
    return true;
  }

  @override
  Future<void> loadAndShowIfRequired() async {
    calls.add('loadAndShow');
    if (status == UmpConsentStatus.required) {
      calls.add('FORM');
      status = UmpConsentStatus.obtained;
      can = true;
    }
  }

  @override
  Future<bool> canRequestAds() async => can;
  @override
  Future<PrivacyOptionsStatus> privacyOptionsStatus() async => PrivacyOptionsStatus.required;
  @override
  Future<bool> showPrivacyOptionsForm() async => true;
  @override
  Future<UmpConsentStatus> consentStatus() async => status;
}

void main() {
  test('an ad request during the Settings status probe still shows the form', () async {
    final ump = _Ump();
    final c = AdConsent.instance..resetForTest(appId: _realAppId, bridge: ump);
    final probe = c.refreshPrivacyStatus(); // the Settings row (no form)
    final ad = c.allowsAds(); // the Settings banner, at the same moment
    ump.gate.complete();
    await probe;
    expect(await ad, isTrue, reason: 'the user answered the form: ads (non-personalised)');
    expect(ump.calls.where((x) => x == 'FORM').length, 1, reason: '${ump.calls}');
    expect(c.canServe, isTrue);
    expect(c.mayPersonalise, isFalse, reason: 'EEA answer = non-personalised');
    expect(c.privacyOptionsRequired.value, isTrue);
  });

  test('a probe while the form gather runs reuses it (no second update)', () async {
    final ump = _Ump();
    final c = AdConsent.instance..resetForTest(appId: _realAppId, bridge: ump);
    final ad = c.allowsAds();
    final probe = c.refreshPrivacyStatus();
    ump.gate.complete();
    expect(await ad, isTrue);
    await probe;
    expect(ump.calls.where((x) => x == 'update').length, 1, reason: '${ump.calls}');
    expect(ump.calls.where((x) => x == 'FORM').length, 1);
  });
}
