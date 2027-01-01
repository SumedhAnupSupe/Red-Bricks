import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';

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

abstract interface class SecureStore {
  Future<String?> read(String key);
  Future<void> write(String key, String value);
  Future<void> delete(String key);
}

class FlutterSecureStore implements SecureStore {
  FlutterSecureStore([FlutterSecureStorage? storage])
      : _storage = storage ?? const FlutterSecureStorage();

  final FlutterSecureStorage _storage;

  @override
  Future<String?> read(String key) => _storage.read(key: key);

  @override
  Future<void> write(String key, String value) =>
      _storage.write(key: key, value: value);

  @override
  Future<void> delete(String key) => _storage.delete(key: key);
}

class ApiClient {
  ApiClient({http.Client? client, SecureStore? storage})
      : _client = client ?? http.Client(),
        _storage = storage ?? FlutterSecureStore();

  static const _pendingQueueKey = 'pending_submissions_v1';
  final http.Client _client;
  final SecureStore _storage;
  String? _accessToken;
  String? _userId;
  Future<bool>? _refreshInFlight;
  Future<void> _queueLock = Future<void>.value();

  Future<void> restore() async {
    _accessToken = await _storage.read('access_token');
    _userId = await _storage.read('user_id');
  }

  Future<void> saveTokens(Map<String, dynamic> data) async {
    _accessToken = data['access_token'] as String;
    await _storage.write('access_token', _accessToken!);
    await _storage.write('refresh_token', data['refresh_token'] as String);
  }

  Future<void> clearSession() async {
    _accessToken = null;
    _userId = null;
    await _storage.delete('access_token');
    await _storage.delete('refresh_token');
    await _storage.delete('user_id');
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

  Future<Map<String, dynamic>> googleConfig() async =>
      await _send('GET', '/api/v1/auth/google/config', authenticated: false)
          as Map<String, dynamic>;

  Future<void> googleLogin(String token) async {
    final response = await _send('POST', '/api/v1/auth/google',
        body: {'id_token': token}, authenticated: false);
    await saveTokens(response);
  }

  Future<void> linkGoogle(String token, String password) async {
    await _send('POST', '/api/v1/auth/google/link',
        body: {'id_token': token, 'password': password});
  }

  Future<Map<String, dynamic>> me() async {
    final profile =
        await _send('GET', '/api/v1/auth/me') as Map<String, dynamic>;
    final userId = profile['id'] as String?;
    if (userId == null || userId.isEmpty) {
      throw const ApiException('Could not load your account.');
    }
    _userId = userId;
    await _storage.write('user_id', userId);
    return profile;
  }

  Future<List<dynamic>> activeCustomers() async =>
      (await _send('GET', '/api/v1/customers/active')) as List<dynamic>;

  Future<Map<String, dynamic>> submit(
    String path,
    Map<String, dynamic> payload,
  ) async {
    try {
      return await _send('POST', path, body: payload) as Map<String, dynamic>;
    } on ApiException catch (error) {
      // Queue only transport failures. Validation/auth/server responses must
      // remain visible to the employee rather than being silently deferred.
      if (error.statusCode != null) rethrow;
      await _enqueue(path, payload);
      return {
        'queued_offline': true,
        'pending_count': await pendingSubmissionCount(),
      };
    }
  }

  /// Downloads an authorized photo for preview or native Android sharing.
  Future<Map<String, dynamic>> downloadPhoto(String photoId) async {
    if (_accessToken == null) {
      throw const ApiException('Please sign in again.', statusCode: 401);
    }

    Future<http.Response> performDownload() => _client.get(
          Uri.parse('$apiBaseUrl/api/v1/photos/$photoId/content'),
          headers: {'Authorization': 'Bearer $_accessToken'},
        ).timeout(const Duration(seconds: 45));

    http.Response response;
    try {
      response = await performDownload();
      if (response.statusCode == 401) {
        if (!await _refresh()) {
          await clearSession();
          throw const ApiException(
              'Your session expired. Please sign in again.',
              statusCode: 401);
        }
        response = await performDownload();
      }
    } on ApiException {
      rethrow;
    } on Exception {
      throw const ApiException(
          'Could not load the photo. Check your connection and retry.');
    }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw ApiException(
        'Could not load the photo.',
        statusCode: response.statusCode,
      );
    }
    return {
      'bytes': response.bodyBytes,
      'mime_type': response.headers['content-type'] ?? 'image/jpeg',
    };
  }

  /// Uploads a compressed employee photograph before its form submission.
  /// Uploads are idempotent but deliberately are not queued as JSON because
  /// binary photo bytes must not be placed in the secure-storage submission queue.
  Future<Map<String, dynamic>> uploadPhoto(
    String submissionType,
    String idempotencyKey,
    Uint8List bytes,
  ) async {
    if (_accessToken == null) {
      throw const ApiException('Please sign in again.', statusCode: 401);
    }

    Future<http.Response> performUpload() async {
      final request = http.MultipartRequest(
        'POST',
        Uri.parse('$apiBaseUrl/api/v1/photos'),
      );
      request.headers['Authorization'] = 'Bearer $_accessToken';
      request.fields['submission_type'] = submissionType;
      request.fields['idempotency_key'] = idempotencyKey;
      request.files.add(
        http.MultipartFile.fromBytes(
          'file',
          bytes,
          filename: 'submission-photo.jpg',
          contentType: MediaType('image', 'jpeg'),
        ),
      );
      final streamed = await _client.send(request).timeout(
            const Duration(seconds: 45),
          );
      return http.Response.fromStream(streamed);
    }

    http.Response response;
    try {
      response = await performUpload();
      if (response.statusCode == 401) {
        if (!await _refresh()) {
          await clearSession();
          throw const ApiException(
              'Your session expired. Please sign in again.',
              statusCode: 401);
        }
        response = await performUpload();
      }
    } on ApiException {
      rethrow;
    } on Exception {
      throw const ApiException(
          'Could not upload the photo. Check your connection and retry.');
    }

    if (response.statusCode < 200 || response.statusCode >= 300) {
      var message = 'Could not upload the photo.';
      try {
        final decoded = jsonDecode(response.body);
        if (decoded is Map && decoded['detail'] is String) {
          message = decoded['detail'] as String;
        }
      } catch (_) {
        // Keep the safe English fallback for non-JSON server errors.
      }
      throw ApiException(message, statusCode: response.statusCode);
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  Future<List<Map<String, dynamic>>> _readQueue() async {
    final raw = await _storage.read(_pendingQueueKey);
    if (raw == null || raw.isEmpty) return [];
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! List) {
        throw const FormatException('Pending submission queue is not a list');
      }
      if (decoded.any((item) => item is! Map)) {
        throw const FormatException(
            'Pending submission queue contains an invalid entry');
      }
      final queue = decoded
          .map((item) => Map<String, dynamic>.from(item as Map))
          .toList();
      for (final item in queue) {
        final path = item['path'];
        final payload = item['payload'];
        final queuedAt = item['queued_at'];
        if ((item['user_id'] != null && item['user_id'] is! String) ||
            path is! String ||
            !path.startsWith('/api/v1/') ||
            payload is! Map ||
            queuedAt is! String) {
          throw const FormatException(
              'Pending submission queue entry is malformed');
        }
        if (payload['idempotency_key'] is! String ||
            (payload['idempotency_key'] as String).isEmpty) {
          throw const FormatException(
              'Pending submission is missing its idempotency key');
        }
      }
      return queue;
    } on FormatException {
      // Fail closed: never overwrite an unreadable queue with an empty one.
      throw const ApiException(
          'Could not read pending entries. Contact your administrator.');
    }
  }

  Future<void> _writeQueue(List<Map<String, dynamic>> queue) async {
    if (queue.isEmpty) {
      await _storage.delete(_pendingQueueKey);
    } else {
      await _storage.write(_pendingQueueKey, jsonEncode(queue));
    }
  }

  Future<void> _enqueue(String path, Map<String, dynamic> payload) async {
    final previous = _queueLock;
    final completer = Completer<void>();
    _queueLock = completer.future;
    await previous;
    try {
      final queue = await _readQueue();
      if (_userId == null) {
        throw const ApiException(
            'Load your account before saving an offline entry.');
      }
      queue.add({
        'user_id': _userId,
        'path': path,
        'payload': payload,
        'queued_at': DateTime.now().toUtc().toIso8601String(),
      });
      await _writeQueue(queue);
    } finally {
      completer.complete();
    }
  }

  Future<int> pendingSubmissionCount() async => (await _readQueue()).length;

  /// Counts only this signed-in employee's queued records.
  Future<int> pendingSubmissionCountForCurrentUser() async {
    if (_userId == null) return 0;
    final queue = await _readQueue();
    return queue.where((item) => item['user_id'] == _userId).length;
  }

  /// Sends queued submissions in order after authentication is restored.
  /// Each payload retains its original idempotency key, making a retry safe
  /// when the server accepted a request but the client lost its response.
  Future<int> syncPendingSubmissions() async {
    if (_accessToken == null || _userId == null)
      return pendingSubmissionCount();
    final previous = _queueLock;
    final completer = Completer<void>();
    _queueLock = completer.future;
    await previous;
    try {
      final queue = await _readQueue();
      var completed = 0;
      while (completed < queue.length) {
        final item = queue[completed];
        if (item['user_id'] != _userId) break;
        try {
          await _send(
            'POST',
            item['path'] as String,
            body: Map<String, dynamic>.from(item['payload'] as Map),
          );
          completed++;
        } on ApiException {
          break;
        }
      }
      if (completed > 0) {
        await _writeQueue(queue.sublist(completed));
      }
      return queue.length - completed;
    } finally {
      completer.complete();
    }
  }

  Future<List<dynamic>> adminEmployees() async =>
      await _send('GET', '/api/v1/admin/employees') as List<dynamic>;

  Future<Map<String, dynamic>> createEmployee(
          Map<String, dynamic> payload) async =>
      await _send('POST', '/api/v1/admin/employees', body: payload)
          as Map<String, dynamic>;

  Future<Map<String, dynamic>> updateEmployee(
          String id, Map<String, dynamic> payload) async =>
      await _send('PATCH', '/api/v1/admin/employees/$id', body: payload)
          as Map<String, dynamic>;

  Future<void> resetEmployeePassword(String id, String password) async {
    await _send('POST', '/api/v1/admin/employees/$id/reset-password',
        body: {'temporary_password': password});
  }

  Future<List<dynamic>> adminCustomers() async =>
      await _send('GET', '/api/v1/admin/customers') as List<dynamic>;

  Future<Map<String, dynamic>> createCustomer(String name) async =>
      await _send('POST', '/api/v1/admin/customers', body: {'name': name})
          as Map<String, dynamic>;

  Future<Map<String, dynamic>> updateCustomer(
          String id, Map<String, dynamic> payload) async =>
      await _send('PATCH', '/api/v1/admin/customers/$id', body: payload)
          as Map<String, dynamic>;

  Future<List<dynamic>> customerSites(String id,
          {bool activeOnly = false}) async =>
      await _send(
          'GET',
          activeOnly
              ? '/api/v1/customers/$id/sites/active'
              : '/api/v1/admin/customers/$id/sites') as List<dynamic>;

  Future<Map<String, dynamic>> createSite(
          String customerId, String name) async =>
      await _send('POST', '/api/v1/admin/customers/$customerId/sites',
          body: {'name': name}) as Map<String, dynamic>;

  Future<Map<String, dynamic>> updateSite(String customerId, String siteId,
          Map<String, dynamic> payload) async =>
      await _send('PATCH', '/api/v1/admin/customers/$customerId/sites/$siteId',
          body: payload) as Map<String, dynamic>;

  Future<List<dynamic>> siteRates(String customerId, String siteId) async =>
      await _send(
              'GET', '/api/v1/admin/customers/$customerId/sites/$siteId/rates')
          as List<dynamic>;

  Future<Map<String, dynamic>> createSiteRate(String customerId, String siteId,
          Map<String, dynamic> payload) async =>
      await _send(
          'POST', '/api/v1/admin/customers/$customerId/sites/$siteId/rates',
          body: payload) as Map<String, dynamic>;

  Future<List<dynamic>> customerRates(String id) async =>
      await _send('GET', '/api/v1/admin/customers/$id/rates') as List<dynamic>;

  Future<Map<String, dynamic>> createCustomerRate(
          String id, Map<String, dynamic> payload) async =>
      await _send('POST', '/api/v1/admin/customers/$id/rates', body: payload)
          as Map<String, dynamic>;

  Future<Map<String, dynamic>> correctSubmission(
    String type,
    String id,
    Map<String, dynamic> changes,
    String reason,
  ) async =>
      await _send(
        'PATCH',
        '/api/v1/admin/corrections/$type/$id',
        body: {'changes': changes, 'reason': reason},
      ) as Map<String, dynamic>;

  Future<Map<String, dynamic>> decideReview(
          String type, String id, String status, String reason) async =>
      await _send('PATCH', '/api/v1/admin/reviews/$type/$id',
          body: {'status': status, 'reason': reason}) as Map<String, dynamic>;

  Future<List<dynamic>> reviewHistory(String type, String id) async =>
      await _send('GET', '/api/v1/admin/reviews/$type/$id/history')
          as List<dynamic>;

  Future<List<dynamic>> adminProduction() async =>
      await _send('GET', '/api/v1/admin/production') as List<dynamic>;

  Future<List<dynamic>> adminSales() async =>
      await _send('GET', '/api/v1/admin/sales') as List<dynamic>;

  Future<List<dynamic>> adminWorkerPayments() async =>
      await _send('GET', '/api/v1/admin/worker-payments') as List<dynamic>;

  Future<List<dynamic>> syncJobs() async =>
      await _send('GET', '/api/v1/admin/sync-jobs?limit=100') as List<dynamic>;

  Future<Map<String, dynamic>> retrySyncJob(String id) async =>
      await _send('POST', '/api/v1/admin/sync-jobs/$id/retry')
          as Map<String, dynamic>;

  Future<Map<String, dynamic>> resolveSyncJob(
    String id, {
    required String action,
    required String reason,
    String? spreadsheetRow,
    bool verifiedNoRemoteRow = false,
  }) async =>
      await _send(
        'POST',
        '/api/v1/admin/sync-jobs/$id/resolve',
        body: {
          'action': action,
          'reason': reason,
          'spreadsheet_row': spreadsheetRow,
          'verified_no_remote_row': verifiedNoRemoteRow,
        },
      ) as Map<String, dynamic>;

  Future<void> logout() async {
    final refresh = await _storage.read('refresh_token');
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
          response =
              await _client.post(uri, headers: headers, body: jsonEncode(body));
          break;
        case 'PATCH':
          response = await _client.patch(uri,
              headers: headers, body: jsonEncode(body));
          break;
        default:
          response = await _client.get(uri, headers: headers);
          break;
      }
    } on Exception {
      throw const ApiException(
          'Could not reach the server. Check your connection.');
    }

    if (response.statusCode == 401 && authenticated && retryRefresh) {
      final refreshed = await _refresh();
      if (refreshed) {
        return _send(method, path,
            body: body, authenticated: true, retryRefresh: false);
      }
      await clearSession();
    }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      var message = 'The request could not be completed.';
      try {
        final decoded = jsonDecode(response.body);
        if (decoded is Map && decoded['detail'] is String) {
          message = decoded['detail'] as String;
        }
      } catch (_) {
        // Keep the safe English fallback for non-JSON server errors.
      }
      throw ApiException(message, statusCode: response.statusCode);
    }
    if (response.statusCode == 204 || response.body.isEmpty)
      return <String, dynamic>{};
    return jsonDecode(response.body);
  }

  Future<bool> _refresh() => _refreshInFlight ??=
      _performRefresh().whenComplete(() => _refreshInFlight = null);

  Future<bool> _performRefresh() async {
    final refresh = await _storage.read('refresh_token');
    if (refresh == null) return false;
    try {
      final response = await _client.post(
        Uri.parse('$apiBaseUrl/api/v1/auth/refresh'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'refresh_token': refresh}),
      );
      if (response.statusCode == 401) return false;
      if (response.statusCode != 200) {
        throw const ApiException('Could not renew your session. Please retry.');
      }
      await saveTokens(jsonDecode(response.body) as Map<String, dynamic>);
      return true;
    } on ApiException {
      rethrow;
    } catch (_) {
      throw const ApiException(
          'Could not renew your session. Check your connection and retry.');
    }
  }
}
