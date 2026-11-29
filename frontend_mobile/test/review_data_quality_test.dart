import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend_mobile/widgets/review_data_quality.dart';

void main() {
  testWidgets(
    'shows missing metadata and extraction limits without fabricated scores',
    (tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: ReviewDataQuality(
              data: {
                'summary': {
                  'observed_reviews': 5,
                  'analysis_review_count': 4,
                  'source_review_ids': 0,
                  'label_only_fragments': 1,
                  'metadata_coverage': {
                    'author_ids': 0,
                    'ratings': 0,
                    'dates': 0,
                  },
                },
                'media': {'excluded_small_image_references': 5},
              },
            ),
          ),
        ),
      );
      expect(find.textContaining('Đã nhận 5 bản ghi; 4'), findsOneWidget);
      expect(find.textContaining('ID nguồn: 0/5'), findsOneWidget);
      expect(find.textContaining('Chưa xác minh đó là icon'), findsOneWidget);
      expect(find.textContaining('0%'), findsNothing);
    },
  );
  testWidgets('legacy results without quality fields remain displayable', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(home: ReviewDataQuality(data: {})),
    );
    expect(find.text('Dữ liệu nào đang làm căn cứ?'), findsNothing);
  });

  testWidgets(
    'scale summary distinguishes collected and selected synthetic records',
    (tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: ReviewDataQuality(
              data: {
                'summary': {
                  'observed_reviews': 2000,
                  'analysis_review_count': 1000,
                  'source_review_ids': 2000,
                  'metadata_coverage': {},
                },
                'scope': {
                  'source_reported_total': 2000,
                  'collected_records': 2000,
                  'selected_records': 1000,
                  'analyzed_records': 1000,
                  'coverage_ratio': 1.0,
                  'groups': {
                    'low_signals': 1000,
                    'suspected_spam': 0,
                    'uncertain': 0,
                  },
                  'sentiment': {
                    'counts': {'positive': 1000},
                  },
                  'reference_threshold_percent': 50,
                },
              },
            ),
          ),
        ),
      );
      expect(find.textContaining('Chọn phân tích: 1000'), findsOneWidget);
      expect(find.textContaining('Bao phủ theo ID: 100.0%'), findsOneWidget);
      expect(
        find.textContaining('Nhận định hỗ trợ mua và điều kiện đủ dữ liệu'),
        findsOneWidget,
      );
    },
  );
}
