import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend_mobile/widgets/purchase_support.dart';
import 'package:frontend_mobile/widgets/lime_explanation.dart';

Map example({bool insufficient = false}) {
  final cases = jsonDecode(
    File('../frontend-web/tests/fixtures/purchase-cases.json')
        .readAsStringSync(),
  ) as Map;
  return cases[insufficient ? 'synthetic_10_of_2000' : 'synthetic_1000'] as Map;
}

void main() {
  testWidgets(
    'synthetic support shows sixty with sample disclaimer, not accuracy',
    (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: PurchaseSupport(data: example()),
            ),
          ),
        ),
      );
      expect(find.textContaining('60/100'), findsOneWidget);
      expect(find.textContaining('DỮ LIỆU TỔNG HỢP'), findsOneWidget);
      expect(find.textContaining('Có thể cân nhắc mua'), findsOneWidget);
      expect(find.textContaining('Accuracy'), findsNothing);
    },
  );
  testWidgets(
    'insufficient evidence does not display zero as a negative product score',
    (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: PurchaseSupport(data: example(insufficient: true)),
            ),
          ),
        ),
      );
      expect(find.text('CHƯA ĐỦ DỮ LIỆU'), findsOneWidget);
      expect(find.textContaining('ĐIỂM HỖ TRỢ CÂN NHẮC MUA:'), findsNothing);
    },
  );
  testWidgets(
    'actual Reader summary preserves five collected and four eligible',
    (tester) async {
      final cases = jsonDecode(
        File('../frontend-web/tests/fixtures/purchase-cases.json')
            .readAsStringSync(),
      ) as Map;
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: PurchaseSupport(data: cases['real_reader_5'] as Map),
            ),
          ),
        ),
      );
      expect(find.textContaining('Đã lưu trong mẫu: 5'), findsOneWidget);
      expect(find.textContaining('Có nội dung kiểm tra: 4'), findsOneWidget);
      expect(find.text('CHƯA ĐỦ DỮ LIỆU'), findsOneWidget);
    },
  );
  testWidgets('LIME preview states original task without claiming fraud', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: LimeExplanation(content: 'SYNTHETIC English example'),
        ),
      ),
    );
    expect(find.textContaining('OR/CG tiếng Anh'), findsOneWidget);
  });
}
