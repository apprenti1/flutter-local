import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../l10n/l10n.dart';
import '../offline/offline_providers.dart';
import '../theme/spot_colors.dart';

/// Bandeau hors ligne au-dessus de [child], avec le nombre d'envois en
/// attente (OFF-10). Ne prend aucune place quand on est en ligne.
///
/// Sans barre du haut, le bandeau est tout en haut de l'écran : il descend
/// sous la barre d'état, et [child] n'a alors plus à s'en écarter.
class OfflineBanner extends ConsumerWidget {
  const OfflineBanner({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final online = ref.watch(isOnlineProvider);
    return Column(
      children: [
        _Banner(online: online, top: MediaQuery.paddingOf(context).top),
        Expanded(
          child: MediaQuery.removePadding(context: context, removeTop: !online, child: child),
        ),
      ],
    );
  }
}

class _Banner extends ConsumerWidget {
  const _Banner({required this.online, required this.top});

  final bool online;
  final double top;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final pending = ref.watch(pendingOpsProvider).value?.where((op) => !op.isFailed).length ?? 0;
    return AnimatedSize(
      duration: const Duration(milliseconds: 200),
      child: online
          ? const SizedBox(width: double.infinity)
          : Container(
              width: double.infinity,
              color: context.colors.surface2,
              padding: EdgeInsets.fromLTRB(16, 8 + top, 16, 8),
              child: Row(
                children: [
                  Icon(Icons.cloud_off, size: 18, color: context.colors.muted),
                  const SizedBox(width: 8),
                  Expanded(child: Text(context.l10n.offlineBanner, style: const TextStyle(fontSize: 13))),
                  if (pending > 0)
                    Text(
                      context.l10n.offlinePending(pending),
                      style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
                    ),
                ],
              ),
            ),
    );
  }
}
