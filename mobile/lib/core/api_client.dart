import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;

const apiBaseUrl = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://10.0.2.2:8000',
);

class ApiException implements Exception {
  const ApiException(this.message, {this.statusCode});
  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

class ApiClient {
  ApiClient({http.Client? client, FlutterSecureStorage? storage})
      : _client = client ?? http.Client(),
        _storage = storage ?? const FlutterSecureStorage();

  final http.Client _client;
  final FlutterSecureStorage _storage;
  String? _accessToken;

  Future<void> restore() async {
    _accessToken = await _storage.read(key: 'access_token');
  }

  Future<void> saveTokens(Map<String, dynamic> data) async {
    _accessToken = data['access_token'] as String;
    await _storage.write(key: 'access_token', value: _accessToken);
    await _storage.write(
      key: 'refresh_token',
      value: data['refresh_token'] as String,
    );
  }

  Future<void> clearSession() async {
    _accessToken = null;
    await _storage.delete(key: 'access_token');
    await _storage.delete(key: 'refresh_token');
  }

  Future<Map<String, dynamic>> login(String username, String password) async {
    final response = await _send(
      'POST',
      '/api/v1/auth/login',
      body: {'username': username, 'password': password},
      authenticated: false,
    );
    await saveTokens(response);
    return response;
  }

  Future<Map<String, dynamic>> me() async =>
      await _send('GET', '/api/v1/auth/me') as Map<String, dynamic>;

  Future<List<dynamic>> activeCustomers() async =>
      (await _send('GET', '/api/v1/customers/active')) as List<dynamic>;

  Future<Map<String, dynamic>> submit(
    String path,
    Map<String, dynamic> payload,
  ) async =>
      await _send('POST', path, body: payload) as Map<String, dynamic>;

  Future<void> logout() async {
    final refresh = await _storage.read(key: 'refresh_token');
    try {
      if (refresh != null) {
        await _send(
          'POST',
          '/api/v1/auth/logout',
          body: {'refresh_token': refresh},
        );
      }
    } finally {
      await clearSession();
    }
  }

  Future<dynamic> _send(
    String method,
    String path, {
    Map<String, dynamic>? body,
    bool authenticated = true,
    bool retryRefresh = true,
  }) async {
    final uri = Uri.parse('$apiBaseUrl$path');
    final headers = <String, String>{'Content-Type': 'application/json'};
    if (authenticated && _accessToken != null) {
      headers['Authorization'] = 'Bearer $_accessToken';
    }
    http.Response response;
    try {
      switch (method) {
        case 'POST':
          response = await _client.post(uri, headers: headers, body: jsonEncode(body));
          break;
        case 'PATCH':
          response = await _client.patch(uri, headers: headers, body: jsonEncode(body));
          break;
        default:
          response = await _client.get(uri, headers: headers);
          break;
      }
    } on Exception {
      throw const ApiException('सर्व्हरशी संपर्क होऊ शकला नाही. इंटरनेट तपासा.');
    }

    if (response.statusCode == 401 && authenticated && retryRefresh) {
      final refreshed = await _refresh();
      if (refreshed) {
        return _send(method, path, body: body, authenticated: true, retryRefresh: false);
      }
      await clearSession();
    }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      var message = 'विनंती पूर्ण झाली नाही.';
      try {
        final decoded = jsonDecode(response.body);
        if (decoded is Map && decoded['detail'] is String) {
          message = decoded['detail'] as String;
        }
      } catch (_) {
        // Keep the safe Marathi fallback for non-JSON server errors.
      }
      throw ApiException(message, statusCode: response.statusCode);
    }
    if (response.statusCode == 204 || response.body.isEmpty) return <String, dynamic>{};
    return jsonDecode(response.body);
  }

  Future<bool> _refresh() async {
    final refresh = await _storage.read(key: 'refresh_token');
    if (refresh == null) return false;
    try {
      final response = await _client.post(
        Uri.parse('$apiBaseUrl/api/v1/auth/refresh'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'refresh_token': refresh}),
      );
      if (response.statusCode != 200) return false;
      await saveTokens(jsonDecode(response.body) as Map<String, dynamic>);
      return true;
    } catch (_) {
      return false;
    }
  }
}
