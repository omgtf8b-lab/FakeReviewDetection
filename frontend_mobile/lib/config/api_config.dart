import 'package:flutter/foundation.dart';

class ApiConfig {
  static String get baseUrl {
    const override = String.fromEnvironment('API_BASE_URL');
    if (override.isNotEmpty) return override.replaceFirst(RegExp(r'/$'), '');
    if (kIsWeb && Uri.base.path.startsWith('/mobile')) return Uri.base.origin;
    if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:5208';
    }
    return 'http://127.0.0.1:5208';
  }
}
