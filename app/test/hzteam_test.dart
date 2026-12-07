// hzteam (owner order 6 Dec): account switch to a managed official profile
// keeps each account's OWN E2E key (never mixed, never lost), finishes a
// cut-short switch back, and the HalalAdz Help bot / switch UI is labelled.
// Sample data only.
import 'package:assisto/crypto/identity_vault.dart';
import 'package:assisto/halaladz/managed_switch.dart';
import 'package:assisto/halaladz/managed_ui.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/security/secret_store.dart';
import 'package:assisto/widgets/circle_group_member_tile.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

class _Mem extends SecretStore {
  _Mem() : super();
  final Map<String, String> m = {};
  @override
  Future<String?> read(String name) async => m[name];
  @override
  Future<bool> write(String name, String value) async {
    m[name] = value;
    return true;
  }

  @override
  Future<void> delete(String name) async => m.remove(name);
}

Widget _app(Widget child, {Locale locale = const Locale('en')}) => MaterialApp(
      locale: locale,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: Scaffold(body: child),
    );

void main() {
  group('managed switch keeps each account its own key', () {
    late _Mem mem;
    late IdentityVault vault;
    late ManagedSwitch ms;

    setUp(() {
      mem = _Mem();
      vault = IdentityVault(store: mem);
      ms = ManagedSwitch(store: mem, vault: vault);
      mem.m['token'] = 'personal-token';
    });

    test('enter -> new profile key, personal key parked; leave restores', () async {
      final personal = await vault.get();
      await IdentityVault.backgroundIdle();
      await ms.enter(
          personalToken: 'personal-token', profileId: 61, profileName: 'Team');
      mem.m['token'] = 'managed-token';
      expect(ms.isActive, isTrue);
      final team = await vault.get();
      await IdentityVault.backgroundIdle();
      expect(team.keyId, isNot(personal.keyId), reason: 'never the personal key');
      // the team ring holds ONLY the team key (no personal key mixed in)
      expect((await vault.ring()).map((k) => k.keyId), [team.keyId]);

      final tok = await ms.leave();
      expect(tok, 'personal-token');
      expect(mem.m['token'], 'personal-token');
      expect(ms.isActive, isFalse);
      expect((await vault.get()).keyId, personal.keyId);
      expect(mem.m.keys.where((k) => k.contains('@park')), isEmpty);

      // second switch: the SAME team key comes back (peers see no change)
      await ms.enter(
          personalToken: 'personal-token', profileId: 61, profileName: 'Team');
      expect((await vault.get()).keyId, team.keyId);
      await ms.leave();
      expect((await vault.get()).keyId, personal.keyId);
    });

    test('a cut-short switch back is finished on the next start', () async {
      final personal = await vault.get();
      await IdentityVault.backgroundIdle();
      await ms.enter(
          personalToken: 'personal-token', profileId: 61, profileName: 'Team');
      mem.m['token'] = 'managed-token';
      await vault.get();
      await IdentityVault.backgroundIdle();
      // crash after the personal identity was restored, before the token
      mem.m[IdentityVault.slot] = mem.m['${IdentityVault.slot}@park']!;
      final again = ManagedSwitch(store: mem, vault: IdentityVault(store: mem));
      expect(await again.load(), isTrue);
      expect(again.isActive, isFalse);
      expect(mem.m['token'], 'personal-token');
      expect(mem.m.containsKey(ManagedSwitch.kActive), isFalse);
      expect((await IdentityVault(store: mem).get()).keyId, personal.keyId);
    });

    test('a normal restart while switched stays switched', () async {
      await vault.get();
      await IdentityVault.backgroundIdle();
      await ms.enter(
          personalToken: 'personal-token', profileId: 61, profileName: 'Team');
      mem.m['token'] = 'managed-token';
      await vault.get();
      await IdentityVault.backgroundIdle();
      final again = ManagedSwitch(store: mem, vault: IdentityVault(store: mem));
      expect(await again.load(), isFalse);
      expect(again.active.value?.name, 'Team');
      expect(mem.m['token'], 'managed-token');
    });
  });

  testWidgets('bot member is labelled as a bot', (tester) async {
    await tester.pumpWidget(_app(CircleGroupMemberTile(
      member: const {
        'name': 'HalalAdz Help',
        'role': 'member',
        'is_bot': true,
        'is_self': false
      },
      viewerIsAdmin: false,
      adminCount: 1,
      onPromote: () {},
      onDemote: () {},
      onRemove: () {},
    )));
    expect(find.text('HalalAdz Help · bot'), findsOneWidget);
    expect(find.text('Answers questions · HalalAdz'), findsOneWidget);
  });

  testWidgets('switch banner + drawer tile (bn)', (tester) async {
    await tester.pumpWidget(_app(
        const SizedBox(
          height: 400,
          child: ManagedBannerHost(
            debugActive: ManagedActive(profileId: 61, name: 'HalalAdz Team'),
            child: SizedBox.expand(),
          ),
        ),
        locale: const Locale('bn')));
    expect(find.text('আপনি HalalAdz Team হিসেবে আছেন'), findsOneWidget);
    expect(find.text('ফিরে যান'), findsOneWidget);
    final btn = tester.getSize(find.byKey(const Key('managed-banner-back')));
    expect(btn.height, greaterThanOrEqualTo(48));

    await tester.pumpWidget(_app(const ManagedSwitchTile(key: ValueKey('with'), debugProfiles: [
      {'id': 61, 'name': 'HalalAdz Team'}
    ])));
    expect(find.text('Switch to HalalAdz Team'), findsOneWidget);
    await tester.pumpWidget(_app(
        const ManagedSwitchTile(key: ValueKey('none'), debugProfiles: [])));
    expect(find.byType(ListTile), findsNothing); // no dead tile
  });
}
