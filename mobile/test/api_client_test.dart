import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:red_bricks/core/api_client.dart';

class MemorySecureStore implements SecureStore {
  MemorySecureStore([Map<String, String>? initial]) : values = initial ?? {};

  final Map<String, String> values;

  @override
  Future<String?> read(String key) async => values[key];

  @override
  Future<void> write(String key, String value) async {
    values[key] = value;
  }

  @override
  Future<void> delete(String key) async {
    values.remove(key);
  }
}

void main() {
  test('refresh transport failure preserves session and retry rotates tokens',
      () async {
    var online = false;
    final store = MemorySecureStore({
      'access_token': 'old',
      'refresh_token': 'refresh',
      'user_id': 'worker'
    });
    final api = ApiClient(
        storage: store,
        client: MockClient((request) async {
          if (request.url.path.endsWith('/refresh')) {
            if (!online) throw http.ClientException('offline');
            return http.Response(
                jsonEncode({'access_token': 'new', 'refresh_token': 'rotated'}),
                200);
          }
          if (request.headers['Authorization'] == 'Bearer old')
            return http.Response('{}', 401);
          return http.Response(
              jsonEncode({'id': 'worker', 'display_name': 'Worker कामगार'}),
              200,
              headers: {'content-type': 'application/json; charset=utf-8'});
        }));
    await api.restore();
    await expectLater(api.me(), throwsA(isA<ApiException>()));
    expect(store.values['refresh_token'], 'refresh');
    online = true;
    expect((await api.me())['display_name'], 'Worker कामगार');
    expect(store.values['refresh_token'], 'rotated');
  });

  const payload = {
    'idempotency_key': '123e4567-e89b-12d3-a456-426614174000',
    'challan_number': 'OFFLINE-001',
  };

  test('transport failure queues a submission and successful sync removes it',
      () async {
    var online = false;
    final store = MemorySecureStore(
        {'access_token': 'test-access-token', 'user_id': 'employee-a'});
    final client = ApiClient(
      storage: store,
      client: MockClient((request) async {
        if (!online) throw http.ClientException('offline');
        return http.Response('{}', 201);
      }),
    );
    await client.restore();

    final result = await client.submit('/api/v1/production', payload);
    expect(result['queued_offline'], isTrue);
    expect(await client.pendingSubmissionCount(), 1);

    online = true;
    expect(await client.syncPendingSubmissions(), 0);
    expect(await client.pendingSubmissionCount(), 0);
    expect(store.values.containsKey('pending_submissions_v1'), isFalse);
  });

  test('HTTP validation errors are not queued', () async {
    final client = ApiClient(
      storage: MemorySecureStore({'access_token': 'test-access-token'}),
      client: MockClient(
          (request) async => http.Response('{"detail":"invalid field"}', 422)),
    );
    await client.restore();

    await expectLater(
      client.submit('/api/v1/production', payload),
      throwsA(
        isA<ApiException>()
            .having((error) => error.statusCode, 'statusCode', 422),
      ),
    );
    expect(await client.pendingSubmissionCount(), 0);
  });

  test('server failure during sync preserves the queued submission', () async {
    var online = false;
    final store = MemorySecureStore(
        {'access_token': 'test-access-token', 'user_id': 'employee-a'});
    final client = ApiClient(
      storage: store,
      client: MockClient((request) async {
        if (!online) throw http.ClientException('offline');
        return http.Response('{"detail":"temporary failure"}', 503);
      }),
    );
    await client.restore();

    await client.submit('/api/v1/production', payload);
    online = true;
    expect(await client.syncPendingSubmissions(), 1);
    expect(await client.pendingSubmissionCount(), 1);
  });

  test('malformed persisted queue fails closed', () async {
    final client = ApiClient(
      storage: MemorySecureStore({
        'pending_submissions_v1': '{"not":"a list"}',
        'access_token': 'test-access-token',
      }),
      client: MockClient((request) async => http.Response('{}', 200)),
    );
    await client.restore();

    await expectLater(
      client.pendingSubmissionCount(),
      throwsA(isA<ApiException>()),
    );
  });

  test('photo upload uses authenticated multipart and is not queued as JSON',
      () async {
    final store = MemorySecureStore({'access_token': 'test-access-token'});
    final client = ApiClient(
      storage: store,
      client: MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.url.path, '/api/v1/photos');
        expect(request.headers['authorization'], 'Bearer test-access-token');
        expect(request.headers['content-type'],
            startsWith('multipart/form-data;'));
        expect(request.bodyBytes, isNotEmpty);
        return http.Response(jsonEncode({'id': 'photo-asset-id'}), 201);
      }),
    );
    await client.restore();

    final result = await client.uploadPhoto(
      'production',
      '123e4567-e89b-12d3-a456-426614174000',
      Uint8List.fromList([0xff, 0xd8, 0xff, 0x01]),
    );
    expect(result['id'], 'photo-asset-id');
    expect(await client.pendingSubmissionCount(), 0);
  });

  test('photo transport failure is visible and never enters JSON queue',
      () async {
    final client = ApiClient(
      storage: MemorySecureStore({'access_token': 'test-access-token'}),
      client:
          MockClient((request) async => throw http.ClientException('offline')),
    );
    await client.restore();

    await expectLater(
      client.uploadPhoto(
        'production',
        '123e4567-e89b-12d3-a456-426614174000',
        Uint8List.fromList([0xff, 0xd8, 0xff]),
      ),
      throwsA(isA<ApiException>()
          .having((error) => error.statusCode, 'statusCode', isNull)),
    );
    expect(await client.pendingSubmissionCount(), 0);
  });
  test('offline submissions are never synced under another employee account',
      () async {
    var online = false;
    var requests = 0;
    final store = MemorySecureStore({
      'access_token': 'employee-a-token',
      'user_id': 'employee-a',
    });
    final client = ApiClient(
      storage: store,
      client: MockClient((request) async {
        requests++;
        if (!online) throw http.ClientException('offline');
        return http.Response('{}', 201);
      }),
    );
    await client.restore();
    await client.submit('/api/v1/production', payload);
    expect(await client.pendingSubmissionCount(), 1);

    await client.clearSession();
    await store.write('access_token', 'employee-b-token');
    await store.write('user_id', 'employee-b');
    await client.restore();
    online = true;
    expect(await client.syncPendingSubmissions(), 1);
    expect(requests, 1);

    await client.clearSession();
    await store.write('access_token', 'employee-a-token');
    await store.write('user_id', 'employee-a');
    await client.restore();
    expect(await client.syncPendingSubmissions(), 0);
    expect(requests, 2);
  });

  test(
      'manual sync reconciliation requires and sends explicit verification fields',
      () async {
    final client = ApiClient(
      storage: MemorySecureStore({'access_token': 'test-access-token'}),
      client: MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.url.path, '/api/v1/admin/sync-jobs/job-id/resolve');
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(body['action'], 'retry');
        expect(body['reason'], 'शीट तपासली');
        expect(body['verified_no_remote_row'], isTrue);
        expect(body['spreadsheet_row'], isNull);
        return http.Response(jsonEncode({'status': 'pending'}), 200);
      }),
    );
    await client.restore();

    final result = await client.resolveSyncJob(
      'job-id',
      action: 'retry',
      reason: 'शीट तपासली',
      verifiedNoRemoteRow: true,
    );
    expect(result['status'], 'pending');
  });

  test('downloadPhoto returns authenticated image bytes and content type',
      () async {
    final client = ApiClient(
      storage: MemorySecureStore({'access_token': 'test-access-token'}),
      client: MockClient((request) async {
        expect(request.method, 'GET');
        expect(request.url.path, '/api/v1/photos/photo-id/content');
        expect(request.headers['authorization'], 'Bearer test-access-token');
        return http.Response.bytes(
          [0xff, 0xd8, 0xff, 0x01],
          200,
          headers: {'content-type': 'image/jpeg'},
        );
      }),
    );
    await client.restore();

    final result = await client.downloadPhoto('photo-id');
    expect(result['mime_type'], 'image/jpeg');
    expect(result['bytes'], isA<Uint8List>());
    expect((result['bytes'] as Uint8List).first, 0xff);
  });
}
