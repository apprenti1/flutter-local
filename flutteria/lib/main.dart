import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker_android/image_picker_android.dart';
import 'package:image_picker_platform_interface/image_picker_platform_interface.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'app.dart';
import 'core/firebase/firebase_init.dart';
import 'core/notifications/background_push.dart';
import 'core/theme/preferences.dart';

/// Point d'entrée : Firebase (+ émulateurs), gestionnaire des push reçus en
/// arrière-plan, préférences chargées avant le premier affichage (pas de
/// flash de thème, PREF-08), puis l'app.
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await initFirebase();
  registerBackgroundPushHandler();
  // Android : sélecteur de photos du système (pas l'explorateur de fichiers).
  final picker = ImagePickerPlatform.instance;
  if (picker is ImagePickerAndroid) picker.useAndroidPhotoPicker = true;
  final prefs = await SharedPreferences.getInstance();
  await applyOrientationLock(storedLockPortrait(prefs));
  runApp(
    ProviderScope(
      overrides: [sharedPreferencesProvider.overrideWithValue(prefs)],
      child: const SpotShareApp(),
    ),
  );
}
