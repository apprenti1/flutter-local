import 'dart:io';

import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';

import '../theme/spot_colors.dart';

/// Image distante avec placeholder et repli d'erreur (PHOTO-09).
///
/// - Mobile : `CachedNetworkImage` (cache disque, images visibles hors ligne, OFF-02).
/// - Web : `Image.network` en élément HTML `<img>` : les images d'autres
///   domaines s'affichent même sans en-têtes CORS.
///
/// Décodage à la taille affichée : une photo de post fait 1080×1350 ; la
/// décoder entière pour un avatar de 32 px gaspille ~6 Mo de mémoire et du
/// temps de décodage à chaque défilement. [decodeSize] (ou, par défaut, la plus
/// grande de [width] et [height] quand les deux sont donnés) fixe la largeur de décodage, multipliée par la
/// densité de l'écran. Sans taille connue (plein écran), l'image reste entière.
class NetworkMedia extends StatelessWidget {
  const NetworkMedia({
    super.key,
    required this.url,
    this.fit = BoxFit.cover,
    this.width,
    this.height,
    this.fallbackIcon = Icons.image_outlined,
    this.decodeSize,
  });

  final String? url;
  final BoxFit fit;
  final double? width;
  final double? height;

  /// Icône affichée sans URL ou en cas d'erreur (ex. icône de catégorie).
  final IconData fallbackIcon;

  /// Plus grand côté affiché, en pixels logiques (ex. 48 pour une vignette).
  final double? decodeSize;

  /// Largeur de décodage en pixels physiques, ou null pour l'image entière.
  int? _cacheWidth(BuildContext context) {
    final size = decodeSize ?? _largest(width, height);
    if (size == null || !size.isFinite) return null;
    return (size * MediaQuery.devicePixelRatioOf(context)).round();
  }

  /// Seulement si les deux côtés sont connus (une hauteur seule ne dit rien
  /// de la largeur, souvent tout l'écran).
  static double? _largest(double? a, double? b) {
    if (a == null || b == null) return null;
    return a > b ? a : b;
  }

  @override
  Widget build(BuildContext context) {
    final url = this.url;
    if (url == null || url.isEmpty) return _Fallback(icon: fallbackIcon, width: width, height: height);
    // Photo d'un post encore en file d'envoi (hors ligne) : fichier local.
    if (url.startsWith('file://') && !kIsWeb) {
      return Image.file(
        File(url.substring('file://'.length)),
        fit: fit,
        width: width,
        height: height,
        cacheWidth: _cacheWidth(context),
        errorBuilder: (_, _, _) => _Fallback(icon: fallbackIcon, width: width, height: height),
      );
    }
    if (kIsWeb) {
      return Image.network(
        url,
        fit: fit,
        width: width,
        height: height,
        webHtmlElementStrategy: WebHtmlElementStrategy.prefer,
        errorBuilder: (_, _, _) => _Fallback(icon: fallbackIcon, width: width, height: height),
        loadingBuilder: (context, child, progress) =>
            progress == null ? child : _Fallback(width: width, height: height),
      );
    }
    return CachedNetworkImage(
      imageUrl: url,
      fit: fit,
      width: width,
      height: height,
      memCacheWidth: _cacheWidth(context),
      fadeInDuration: const Duration(milliseconds: 150),
      placeholder: (_, _) => _Fallback(width: width, height: height),
      errorWidget: (_, _, _) => _Fallback(icon: fallbackIcon, width: width, height: height),
    );
  }
}

class _Fallback extends StatelessWidget {
  const _Fallback({this.icon, this.width, this.height});

  final IconData? icon;
  final double? width;
  final double? height;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: width,
      height: height,
      color: context.colors.surface2,
      alignment: Alignment.center,
      child: icon == null ? null : Icon(icon, color: context.colors.muted),
    );
  }
}

/// `flightShuttleBuilder` des Hero d'images : pendant le vol on montre
/// l'image de départ, déjà décodée. Celle d'arrivée est décodée à une autre
/// taille (vignette → plein écran) et serait encore un carré gris.
Widget heroShuttleFromSource(
  BuildContext flightContext,
  Animation<double> animation,
  HeroFlightDirection direction,
  BuildContext fromHeroContext,
  BuildContext toHeroContext,
) {
  return (fromHeroContext.widget as Hero).child;
}
