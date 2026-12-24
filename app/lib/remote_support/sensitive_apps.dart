/// remote support (mockup 04 yes, owner 24 Dec): which app in front must be
/// BLACKED OUT of the picture the helped person shares — pure Dart, unit
/// tested (test/remote_support_guard_test.dart).
///
/// The helper may only SEE her screen, DRAW arrows and TALK (permanent owner
/// rule: no phone control, no Accessibility). Money, bank, card, password
/// and OTP screens are never shown to him:
///   * any window with FLAG_SECURE is black in a MediaProjection capture by
///     Android itself (bKash, Nagad and most bank apps set it);
///   * on top of that, while she shares, [ScreenGuard] asks which app is in
///     front (Usage access) and covers every app this file calls sensitive —
///     also the ones that do NOT set FLAG_SECURE;
///   * without Usage access Assisto cannot tell which app is in front, so
///     the picture is covered whenever she leaves Assisto (see
///     [coverDecision]) — safe first, honest on her page.
library;

/// Known Bangladeshi mobile-money, bank, card, wallet and password apps
/// (package ids, lower case). Extend freely; the keyword rules below also
/// catch apps that are not listed.
const Set<String> kSensitivePackages = {
  // mobile financial services (MFS)
  'com.bkash.customerapp', // bKash
  'com.bkash.merchantapp',
  'com.bkash.businessapp',
  'com.konasl.nagad', // Nagad
  'com.konasl.nagad.merchant',
  'com.dbbl.mbs.apps.main', // Rocket (DBBL mobile banking)
  'com.ucb.upay', // Upay
  'com.upay.android',
  'com.tallykhata.app', // TallyPay wallet
  'com.surecash.android', // SureCash
  'com.mcash.ibbl', // IBBL mCash
  'com.trustaxiata.tap', // Trust Axiata Pay (tap)
  'com.okwallet.android', // OK Wallet
  'com.sslwireless.meghnapay',
  'com.ipay.wallet', // iPay
  // banks
  'com.dbbl.nexus.pay', // DBBL NexusPay
  'com.dbbl.nexus',
  'com.bracbank.astha', // BRAC Bank Astha
  'com.citybank.citytouch', // City Touch
  'com.thecitybank.citytouch',
  'com.ebl.skybanking', // EBL Skybanking
  'com.islamibankbd.cellfin', // IBBL Cellfin
  'com.ibbl.cellfin',
  'com.primebank.mybank', // Prime Bank
  'com.dhakabank.go', // Dhaka Bank GO
  'com.ific.amar.bank', // IFIC Amar Bank
  'com.mtb.smart.banking', // MTB Smart Banking
  'com.ucb.ucbplus', // UCB Plus
  'com.scb.breeze.bd', // Standard Chartered SC Mobile
  'com.sc.mobile.bd',
  'com.hsbc.hsbcbangladesh', // HSBC
  'com.sonali.esheba', // Sonali eSheba
  'com.sonalibank.sonali',
  'com.janatabank.ejanata', // Janata
  'com.agranibank.agrani', // Agrani
  'com.pubalibank.pubali', // Pubali PI Banking
  'com.southeastbank.seb', // SEBL
  'com.abbank.abdirect', // AB Direct
  'com.bankasia.smartapp', // Bank Asia SMART
  'com.jamunabank.jbl', // Jamuna
  'com.onebank.ok', // ONE Bank
  'com.premierbank.premier', // Premier
  'com.mercantilebank.mbl', // Mercantile MBL Rainbow
  'com.ncc.always', // NCC Bank
  'com.alarafah.aibl', // Al-Arafah
  'com.shahjalal.sjibl', // SJIBL
  'com.exim.ebl', // EXIM
  'com.fsibl.fsiblcloud', // FSIBL
  'com.socialislamibank.sibl', // SIBL
  'com.unionbank.ubl', // Union Bank
  'com.uttarabank.ubl', // Uttara
  'com.dutchbangla.dbbl',
  // cards, wallets, global payment
  'com.google.android.apps.walletnfcrel', // Google Wallet / Pay
  'com.google.android.apps.nbu.paisa.user',
  'com.paypal.android.p2pmobile', // PayPal
  'com.payoneer.android', // Payoneer
  'com.wise.android', // Wise
  'com.transferwise.android',
  'com.samsung.android.spay', // Samsung Wallet
  'com.samsung.android.samsungpay.gear',
  'com.visa.mobile',
  'com.mastercard.app',
  // password managers / authenticators (codes on screen)
  'com.google.android.apps.authenticator2',
  'com.azure.authenticator',
  'com.authy.authy',
  'com.x8bit.bitwarden',
  'com.lastpass.lpandroid',
  'com.agilebits.onepassword',
  'com.dashlane',
  'keepass2android.keepass2android',
};

/// Keywords in a package id that mean money or passwords. Matched on whole
/// dot / underscore separated parts or as clear substrings ([_kSubstrings]).
const Set<String> _kParts = {
  'bank',
  'banking',
  'bkash',
  'nagad',
  'rocket',
  'upay',
  'wallet',
  'pay',
  'payment',
  'payments',
  'cash',
  'mcash',
  'finance',
  'fintech',
  'card',
  'cards',
  'credit',
  'loan',
  'atm',
  'mfs',
  'remit',
  'remittance',
  'password',
  'passwords',
  'vault',
  'authenticator',
  'otp',
  'token',
  'crypto',
  'binance',
  'trading',
  'brokerage',
  'invest',
  'stock',
};
const List<String> _kSubstrings = [
  'bank',
  'bkash',
  'nagad',
  'wallet',
  'payment',
  'password',
  'authenticat',
  'cellfin',
  'citytouch',
  'skybanking',
  'nexuspay',
  'astha',
  'remit',
];

/// Apps that are never sensitive by themselves and are where help is
/// usually needed (Settings, launcher, dialer, camera, gallery, YouTube…).
/// Their package ids can contain a keyword by accident (e.g. "…token…").
const Set<String> kNeverSensitive = {
  'com.android.settings',
  'com.android.systemui',
  'com.google.android.apps.nexuslauncher',
  'com.android.launcher3',
  'com.sec.android.app.launcher',
  'com.miui.home',
  'com.oppo.launcher',
  'com.android.launcher',
  'com.google.android.dialer',
  'com.android.dialer',
  'com.google.android.youtube',
  'com.whatsapp',
  'com.facebook.katana',
  'com.facebook.orca',
  'com.android.camera',
  'com.android.chrome',
};

/// True when [pkg] (an Android package id) must be blacked out.
bool isSensitivePackage(String pkg) {
  final p = pkg.trim().toLowerCase();
  if (p.isEmpty) return false;
  if (kSensitivePackages.contains(p)) return true;
  if (kNeverSensitive.contains(p)) return false;
  for (final part in p.split(RegExp(r'[._\-]'))) {
    if (_kParts.contains(part)) return true;
  }
  for (final s in _kSubstrings) {
    if (p.contains(s)) return true;
  }
  return false;
}

/// Why the shared picture is covered right now (never shown to the helper:
/// he only learns "covered", never which app).
enum CoverReason {
  none,
  sensitiveApp, // a money / bank / password app is in front
  unknownApp, // no Usage access and she is outside Assisto
  assistoPrivate, // Assisto's own vault / PIN / app-lock screen
}

/// The ONE rule (pure): should the picture be covered now?
///   [foreground] the package in front ('' unknown, null = no Usage access)
///   [ownPackage] Assisto's package id
///   [assistoInFront] Assisto's own window is visible (lifecycle resumed)
///   [assistoPrivate] an Assisto private screen (vault, PIN, app lock) is open
CoverReason coverDecision({
  required String? foreground,
  required String ownPackage,
  required bool assistoInFront,
  bool assistoPrivate = false,
}) {
  if (assistoInFront) {
    return assistoPrivate ? CoverReason.assistoPrivate : CoverReason.none;
  }
  final fg = foreground;
  if (fg == null) return CoverReason.unknownApp; // no Usage access: safe first
  if (fg.isEmpty) return CoverReason.unknownApp;
  if (fg == ownPackage) {
    // Assisto's notification / call PiP while another window is in front:
    // only "none" when nothing private is open
    return assistoPrivate ? CoverReason.assistoPrivate : CoverReason.none;
  }
  return isSensitivePackage(fg) ? CoverReason.sensitiveApp : CoverReason.none;
}
