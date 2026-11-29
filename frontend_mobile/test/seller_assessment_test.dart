import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend_mobile/widgets/seller_assessment.dart';

void main() {
  testWidgets(
    'missing seller evidence never displays a product-based seller score',
    (tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: SellerAssessment(
              data: {
                'seller_assessment': {
                  'status': 'INSUFFICIENT_EVIDENCE',
                  'score': null,
                },
              },
            ),
          ),
        ),
      );
      expect(find.textContaining('CHƯA ĐỦ DỮ LIỆU ĐÁNH GIÁ'), findsOneWidget);
      expect(find.textContaining('100/100'), findsNothing);
    },
  );
  testWidgets('unverified imported score does not become seller trust', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: SellerAssessment(
            data: {
              'seller_assessment': {'score': 100},
            },
          ),
        ),
      ),
    );
    expect(find.textContaining('CHƯA ĐỦ DỮ LIỆU ĐÁNH GIÁ'), findsOneWidget);
    expect(find.text('100'), findsNothing);
  });
}
