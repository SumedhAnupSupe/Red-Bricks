import 'package:flutter_test/flutter_test.dart';
import 'package:red_bricks/main.dart';

void main() {
  testWidgets('app shows Marathi Red Bricks title', (tester) async {
    await tester.pumpWidget(const RedBricksApp());

    expect(find.text('रेड ब्रिक्स'), findsOneWidget);
  });
}
