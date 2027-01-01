import 'package:google_sign_in/google_sign_in.dart';
import 'api_client.dart';

class EmployeeGoogleLogin {
  static Future<void>? _initialization;
  static Future<String> token(ApiClient api) async {
    final config = await api.googleConfig();
    final clientId = config['client_id'] as String?;
    if (config['enabled'] != true || clientId == null || clientId.isEmpty) {
      throw const ApiException(
          'Google sign-in setup is not finished. Use your employee password for now.');
    }
    try {
      _initialization ??=
          GoogleSignIn.instance.initialize(serverClientId: clientId);
      await _initialization;
      await GoogleSignIn.instance.signOut();
      final account = await GoogleSignIn.instance.authenticate();
      final token = account.authentication.idToken;
      if (token == null)
        throw const ApiException('Google did not return a sign-in token.');
      return token;
    } on GoogleSignInException catch (e) {
      if (e.code == GoogleSignInExceptionCode.canceled) {
        throw const ApiException('Google sign-in was cancelled.');
      }
      throw const ApiException(
          'Google sign-in could not complete. Check your connection and Google account setup.');
    }
  }
}
