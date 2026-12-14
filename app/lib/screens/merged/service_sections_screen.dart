import 'package:flutter/material.dart';

import '../../theme.dart';
import '../../widgets/app_sheet.dart' show withNavBarInset;

/// svcclean (owner order 10 Nov 00:45): ONE tile in All Services for ONE job;
/// related jobs are SECTIONS inside it. This is the shared body of such a
/// tile (Lost phone, Phone safety): a short intro, then one big card per
/// section that opens the full, real screen of that section.
///
/// [open]: an OLD deep link / route / notification / saved shortcut of a
/// section (e.g. `my_lost_phone`) lands HERE and then opens that section on
/// top at once — Back returns to this one place, so the user learns where it
/// lives now. Nothing is lost and nothing is a stub: every section is the
/// complete screen it always was.
class ServiceSection {
  /// The old ChatNav route key of this section (also the RouteSettings name,
  /// so feedback / ScreenTracker / ad rules see the same name as before).
  final String id;
  final IconData icon;
  final String title;
  final String subtitle;
  final WidgetBuilder builder;

  /// design-1214: the "act now" section of an emergency tile (e.g. "Phone
  /// lost: act now") — drawn in the error container colours so a panicked
  /// user finds it first.
  final bool urgent;
  const ServiceSection({
    required this.id,
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.builder,
    this.urgent = false,
  });
}

class ServiceSectionsScreen extends StatefulWidget {
  final String title;
  final String intro;
  final List<ServiceSection> sections;
  final String? open;

  /// Optional accent for the section icons (Emergency-style red etc.).
  final Color? accent;

  /// design-1214: an optional live status line above the sections (e.g.
  /// "Protection is on" on the Lost phone tile).
  final Widget? header;
  const ServiceSectionsScreen({
    super.key,
    required this.title,
    required this.intro,
    required this.sections,
    this.open,
    this.accent,
    this.header,
  });

  @override
  State<ServiceSectionsScreen> createState() => _ServiceSectionsScreenState();
}

class _ServiceSectionsScreenState extends State<ServiceSectionsScreen> {
  @override
  void initState() {
    super.initState();
    final open = widget.open;
    if (open != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!mounted) return;
        for (final s in widget.sections) {
          if (s.id == open) {
            _go(s);
            break;
          }
        }
      });
    }
  }

  Future<void> _go(ServiceSection s) =>
      Navigator.of(context).push(MaterialPageRoute(
          builder: s.builder, settings: RouteSettings(name: s.id)));

  Widget _card(ServiceSection s) {
    final scheme = Theme.of(context).colorScheme;
    return Card(
      key: ValueKey('svc-card-${s.id}'),
      margin: const EdgeInsets.only(bottom: Gap.sm),
      clipBehavior: Clip.antiAlias,
      color: s.urgent ? scheme.errorContainer : null,
      child: ListTile(
        key: ValueKey('svc-${s.id}'),
        minTileHeight: s.urgent ? 88 : 64,
        contentPadding:
            const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.xs),
        leading: CircleAvatar(
          backgroundColor: s.urgent
              ? scheme.error
              : widget.accent?.withValues(alpha: 0.14) ??
                  scheme.secondaryContainer,
          foregroundColor: s.urgent
              ? scheme.onError
              : widget.accent ?? scheme.onSecondaryContainer,
          child: Icon(s.icon),
        ),
        title: Text(s.title,
            style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                fontWeight: FontWeight.w700,
                color: s.urgent ? scheme.onErrorContainer : null)),
        subtitle: Text(s.subtitle,
            style: s.urgent
                ? Theme.of(context).textTheme.bodyMedium?.copyWith(color: scheme.onErrorContainer)
                : null),
        trailing: Icon(Icons.chevron_right_rounded,
            color: s.urgent ? scheme.onErrorContainer : null),
        onTap: () => _go(s),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: Text(widget.title)),
      body: ListView(
        key: const ValueKey('svc-sections'),
        padding: withNavBarInset(context, const EdgeInsets.all(Gap.lg)),
        children: [
          Text(widget.intro,
              key: const ValueKey('svc-intro'),
              style: AType.bodyMedium.copyWith(color: scheme.onSurfaceVariant)),
          const SizedBox(height: Gap.md),
          // design-1214: the "act now" section first, then the live status,
          // then the rest (a panicked user must not scroll past a status).
          for (final s in widget.sections.where((x) => x.urgent)) _card(s),
          if (widget.header != null) ...[
            const SizedBox(height: Gap.xs),
            widget.header!,
            const SizedBox(height: Gap.md),
          ],
          for (final s in widget.sections.where((x) => !x.urgent)) _card(s),
        ],
      ),
    );
  }
}

/// svcclean: an old route of a feature that is now a SECTION of another tile
/// (e.g. `nominee` inside Family). Shows the tile's screen ([home]) and opens
/// the section ([open]) on top of it at once, so Back lands in the one place
/// where it lives now.
class LandThenOpen extends StatefulWidget {
  final Widget home;
  final WidgetBuilder open;
  final String name;
  const LandThenOpen(
      {super.key, required this.home, required this.open, required this.name});

  @override
  State<LandThenOpen> createState() => _LandThenOpenState();
}

class _LandThenOpenState extends State<LandThenOpen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      Navigator.of(context).push(MaterialPageRoute(
          builder: widget.open, settings: RouteSettings(name: widget.name)));
    });
  }

  @override
  Widget build(BuildContext context) => widget.home;
}
