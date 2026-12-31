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
