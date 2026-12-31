import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:red_bricks/core/api_client.dart';
import 'package:red_bricks/main.dart';

void main() {
  testWidgets('login screen renders Marathi employee login', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: LoginScreen(api: ApiClient(), onSignedIn: (_) {}),
      ),
    );

    expect(find.text('रेड ब्रिक्स'), findsOneWidget);
    expect(find.text('कर्मचारी लॉगिन'), findsOneWidget);
    expect(find.text('वापरकर्तानाव'), findsOneWidget);
    expect(find.text('लॉगिन करा'), findsOneWidget);
  });
}


class _WidgetMemoryStore implements SecureStore {
  final Map<String, String> values;
  _WidgetMemoryStore(this.values);

  @override
  Future<String?> read(String key) async => values[key];

  @override
  Future<void> write(String key, String value) async => values[key] = value;

  @override
  Future<void> delete(String key) async => values.remove(key);
  
  testWidgets('home shows the signed-in employee pending submission count', (tester) async {
    final store = _WidgetMemoryStore({
      'access_token': 'employee-token',
      'user_id': 'employee-a',
      'pending_submissions_v1': jsonEncode([
        {
          'user_id': 'employee-a',
          'path': '/api/v1/production',
          'payload': {'idempotency_key': 'key-a'},
          'queued_at': '2026-12-31T00:00:00Z',
        },
        {
          'user_id': 'employee-b',
          'path': '/api/v1/sales',
          'payload': {'idempotency_key': 'key-b'},
          'queued_at': '2026-12-31T00:00:00Z',
        },
      ]),
    });
    final api = ApiClient(
      storage: store,
      client: MockClient((request) async => http.Response('{}', 200)),
    );
    await api.restore();

    await tester.pumpWidget(MaterialApp(
      home: HomeScreen(
        api: api,
        user: {
          'username': 'worker-a',
          'display_name': 'कामगार अ',
          'permissions': ['production'],
          'is_admin': false,
        },
        onSignOut: () async {},
      ),
    ));
    await tester.pumpAndSettle();

    expect(find.text('प्रलंबित नोंदी: 1'), findsOneWidget);
    expect(find.text('आता सिंक करा'), findsOneWidget);
  });

}
