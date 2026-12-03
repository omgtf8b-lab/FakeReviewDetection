import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:frontend_mobile/models/user.dart';
import 'package:frontend_mobile/screens/product_inspector_screen.dart';
import 'package:frontend_mobile/services/auth_state.dart';
import 'package:frontend_mobile/services/workspace_api.dart';

void main() {
  setUp(() {
    AuthState.instance.setSessionForTesting(
      token: 'fixture-token',
      user: const User(
        id: 1,
        email: 'fixture@example.com',
        role: 'buyer',
        isActive: true,
      ),
    );
  });
  tearDown(() {
    AuthState.instance.setSessionForTesting(token: null, user: null);
  });
  testWidgets(
    'FRD verification hides external collectors and rejects external links',
    (tester) async {
      var posted = false;
      WorkspaceApi.clientFactory = () => MockClient((request) async {
        if (request.method == 'POST') posted = true;
        return http.Response(
          '[]',
          200,
          headers: {'content-type': 'application/json'},
        );
      });
      await tester.pumpWidget(
        const MaterialApp(home: ProductInspectorScreen()),
      );
      await tester.pumpAndSettle();
      expect(find.textContaining('Ngưỡng tham chiếu'), findsNothing);
      expect(find.byType(Slider), findsNothing);
      expect(find.textContaining('Chrome Reader'), findsNothing);
      await tester.enterText(
        find.byType(TextField),
        'https://shopee.vn/product/123/456',
      );
      await tester.tap(find.text('Kiểm tra link'));
      await tester.pumpAndSettle();
      expect(posted, isFalse);
      expect(
        find.text('Vui lòng dán link sản phẩm trên FRD Market.'),
        findsOneWidget,
      );
      expect(find.text('Tải ảnh'), findsOneWidget);
      expect(find.text('Tải video'), findsOneWidget);
      await tester.pumpWidget(const SizedBox());
    },
  );
  testWidgets('History screen does not show purchase controls', (tester) async {
    WorkspaceApi.clientFactory = () =>
        MockClient((request) async => http.Response('[]', 200));
    await tester.pumpWidget(
      const MaterialApp(home: ProductInspectorScreen(historyOnly: true)),
    );
    await tester.pumpAndSettle();
    expect(find.text('Lịch sử của tôi'), findsOneWidget);
    expect(find.text('Đặt mua'), findsNothing);
    expect(find.text('Kiểm tra link'), findsNothing);
    await tester.pumpWidget(const SizedBox());
  });
}
