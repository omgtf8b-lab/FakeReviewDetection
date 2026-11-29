import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:frontend_mobile/widgets/collection_progress.dart';

void main() {
  testWidgets(
    'cumulative local Reader records are not labelled as original source IDs',
    (tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: CollectionProgress(
                data: {
                  'scope': {'valid_records': 30},
                  'collection_progress': {
                    'input_records_this_request': 60,
                    'new_records_this_request': 30,
                    'source_duplicates_this_request': 0,
                    'local_reader_matches_this_request': 30,
                    'cumulative_records': 30,
                    'imported_batches': 3,
                    'reader_batches': 1,
                    'reader_declared_views': 3,
                  },
                },
              ),
            ),
          ),
        ),
      );
      expect(find.textContaining('Cộng dồn: 30 bản'), findsOneWidget);
      expect(find.textContaining('trùng ID nguồn 0'), findsOneWidget);
      expect(find.textContaining('khớp mã Reader cục bộ 30'), findsOneWidget);
      expect(find.textContaining('không phải ID sàn'), findsOneWidget);
    },
  );
  testWidgets(
    'legacy snapshot without progress does not invent a collection count',
    (tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(body: CollectionProgress(data: {})),
        ),
      );
      expect(find.text('Tiến độ thu thập và cộng dồn'), findsNothing);
    },
  );
  testWidgets('identical live snapshot reuse shows zero new writes', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: CollectionProgress(
            data: {
              'ingestion': {
                'observed_records': 10,
                'new_source_ids': 0,
                'previously_seen_source_ids': 10,
                'missing_source_ids': 0,
                'snapshot_reused': true,
                'review_rows_written_this_run': 0,
              },
            },
          ),
        ),
      ),
    );
    expect(find.textContaining('ID nguồn mới 0'), findsOneWidget);
    expect(find.textContaining('không ghi thêm review'), findsOneWidget);
  });
}
