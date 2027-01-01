import 'dart:convert';

// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:red_bricks/core/api_client.dart';
import 'package:red_bricks/core/form_choices.dart';
import 'package:red_bricks/main.dart';

class _WidgetMemoryStore implements SecureStore {
  _WidgetMemoryStore(this.values);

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
  test('Marathi and English digits normalize without changing text', () {
    expect(normalizedNumber(' १२३.४५ '), '123.45');
    expect(normalizedNumber('123.45'), '123.45');
    expect(normalizedNumber('कामगार Worker'), 'कामगार Worker');
  });

  testWidgets('production uses original bilingual choices and size branching',
      (tester) async {
    await tester
        .pumpWidget(MaterialApp(home: ProductionForm(api: ApiClient())));
    expect(find.text('4-inch brick quantity'), findsOneWidget);
    await tester.tap(find.byType(DropdownButtonFormField<String>).at(1));
    await tester.pumpAndSettle();
    await tester.tap(find.text('6-inch').last);
    await tester.pumpAndSettle();
    expect(find.text('6-inch brick quantity'), findsOneWidget);
    expect(find.text('6-inch cage count'), findsOneWidget);
    await tester.tap(find.byType(DropdownButtonFormField<String>).first);
    await tester.pumpAndSettle();
    expect(find.text('Chhagan / छगन').last, findsOneWidget);
  });

  testWidgets('sales branches between sizes and additional 4-inch bricks',
      (tester) async {
    final api = ApiClient(
        client: MockClient((request) async => http.Response(
            '[{"id":"customer-1","name":"Test customer"}]', 200)));
    await tester.pumpWidget(MaterialApp(home: SalesForm(api: api)));
    await tester.pumpAndSettle();
    expect(find.text('4-inch kiln number'), findsOneWidget);
    await tester.tap(find.byWidgetPredicate((w) =>
        w is DropdownButtonFormField<String> &&
        w.decoration.labelText == 'Main brick size'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('6-inch').last);
    await tester.pumpAndSettle();
    expect(find.text('6-inch kiln number'), findsOneWidget);
    expect(find.text('4-inch kiln number'), findsNothing);
    await tester.drag(find.byType(ListView), const Offset(0, -350));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(SwitchListTile));
    await tester.pumpAndSettle();
    expect(find.text('4-inch kiln number'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('changing customer clears the selected bilingual site',
      (tester) async {
    final api = ApiClient(client: MockClient((request) async {
      if (request.url.path.endsWith('/sites/active')) {
        final second = request.url.path.contains('/customer-2/');
        return http.Response(
            jsonEncode([
              {
                'id': second ? 'site-2' : 'site-1',
                'name': second ? 'Other site' : 'साइट A'
              }
            ]),
            200,
            headers: {'content-type': 'application/json; charset=utf-8'});
      }
      return http.Response(
          '[{"id":"customer-1","name":"First customer"},{"id":"customer-2","name":"Second customer"}]',
          200);
    }));
    await tester.pumpWidget(MaterialApp(home: SalesForm(api: api)));
    await tester.pumpAndSettle();
    final site = find.byWidgetPredicate((w) =>
        w is DropdownButtonFormField<String> &&
        w.decoration.labelText == 'Site');
    await tester.ensureVisible(site);
    await tester.tap(site);
    await tester.pumpAndSettle();
    await tester.tap(find.text('साइट A').last);
    await tester.pumpAndSettle();
    expect(tester.state<FormFieldState<String>>(site).value, 'site-1');
    final customer = find.byWidgetPredicate((w) =>
        w is DropdownButtonFormField<String> &&
        w.decoration.labelText == 'Customer');
    await tester.ensureVisible(customer);
    await tester.tap(customer);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Second customer').last);
    await tester.pumpAndSettle();
    expect(tester.state<FormFieldState<String>>(site).value, isNull);
    await tester.ensureVisible(site);
    await tester.tap(site);
    await tester.pumpAndSettle();
    expect(find.text('Other site'), findsWidgets);
    expect(find.text('साइट A'), findsNothing);
  });

  testWidgets(
      'payment sends original worker and bilingual text with Marathi amount',
      (tester) async {
    Map<String, dynamic>? sent;
    final api = ApiClient(client: MockClient((request) async {
      sent = jsonDecode(request.body) as Map<String, dynamic>;
      return http.Response('{}', 201);
    }));
    await tester.pumpWidget(MaterialApp(home: PaymentForm(api: api)));
    await tester.tap(find.byType(DropdownButtonFormField<String>).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Chhagan / छगन').last);
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField).first, '१२३.५०');
    await tester.enterText(
        find.byType(TextField).last, 'Weekly payment आठवड्याचा पगार');
    await tester.ensureVisible(find.text('Save entry'));
    await tester.tap(find.text('Save entry'));
    await tester.pumpAndSettle();
    expect(sent?['worker_name'], 'छगन');
    expect(sent?['amount'], '123.50');
    expect(sent?['payment_info'], 'Weekly payment आठवड्याचा पगार');
  });

  testWidgets('login screen renders English employee login', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: LoginScreen(api: ApiClient(), onSignedIn: (_) {}),
      ),
    );

    expect(find.text('Red Bricks'), findsOneWidget);
    expect(find.text('Employee login'), findsOneWidget);
    expect(find.text('Sign in with Google'), findsOneWidget);
    expect(find.text('Username'), findsOneWidget);
    expect(find.text('Sign in'), findsOneWidget);
  });

  testWidgets(
      'Google sign-in reports unfinished configuration without losing password login',
      (tester) async {
    final api = ApiClient(
        client: MockClient((request) async =>
            http.Response('{"enabled":false,"client_id":null}', 200)));
    await tester.pumpWidget(
        MaterialApp(home: LoginScreen(api: api, onSignedIn: (_) {})));
    await tester.tap(find.text('Sign in with Google'));
    await tester.pumpAndSettle();
    expect(
        find.text(
            'Google sign-in setup is not finished. Use your employee password for now.'),
        findsOneWidget);
    expect(find.text('Sign in'), findsOneWidget);
  });

  testWidgets('home shows the signed-in employee pending submission count',
      (tester) async {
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

    await tester.pumpWidget(
      MaterialApp(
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
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Pending entries: 1'), findsOneWidget);
    expect(find.text('Sync now'), findsOneWidget);
  });
}
