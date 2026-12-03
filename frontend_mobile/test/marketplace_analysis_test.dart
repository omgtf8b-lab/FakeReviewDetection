import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:frontend_mobile/marketplace/market_analysis.dart';
import 'package:frontend_mobile/marketplace/market_api.dart';

void main() {
  test(
    'short aliases preserve identity grouping and omit missing accounts',
    () {
      final rows = <Json>[
        {'author_id': 'long-warning-id'},
        {'author_id': null},
        {'author_id': 'long-normal-id'},
        {'author_id': 'long-warning-id'},
        {'author_id': 'seed-review'},
        {'author_id': 'unknown'},
      ];
      final before = jsonEncode(rows);
      expect(accountLabels(rows), {
        'long-warning-id': 'user001',
        'long-normal-id': 'user002',
      });
      expect(jsonEncode(rows), before);
    },
  );
  test('all 625 catalog products match the current web scenario and 80% review coverage', () {
    final cases = jsonDecode(
      File('test/fixtures/marketplace_web_parity.json').readAsStringSync(),
    ) as List;
    expect(cases.length, 625);
    for (final raw in cases) {
      final entry = Map<String, dynamic>.from(raw as Map),
          product = Map<String, dynamic>.from(entry['product'] as Map);
      final ratings = entry['ratings'] as List;
      expect(ratings.length, (product['sold'] as num) * .8);
      final reviews = <Json>[
        for (var i = 0; i < ratings.length; i++)
          {
            'id': 'r-$i',
            'productId': product['id'],
            'content': 'Nhận xét số $i',
            'rating': ratings[i],
            'data_kind': 'synthetic',
            'status': 'approved',
            'userId': null,
          },
      ];
      final actual = demoAnalysis(product, reviews)!;
      final expected = entry['expected'] as Map;
      expect(
        actual['review_summary'],
        expected['summary'],
        reason: 'Summary ${product['id']}',
      );
      expect(
        actual['purchase_support'],
        expected['support'],
        reason: 'Support ${product['id']}',
      );
      expect(actual['assumed_signals'], expected['assumed']);
      expect((actual['warning_accounts'] as List).length, expected['warnings']);
      expect(
        (actual['reviews'] as List).first['author_id'],
        expected['first_id'],
      );
      final percent = (actual['assumed_signals'] as Map)['percent'] as num;
      expect(percent, inInclusiveRange(20, 40));
    }
  });
  test('missing identities are not independent users or a zero spam ratio', () {
    final summary = summarize([
      {'rating': 5, 'author_id': null, 'signals': []},
      {
        'rating': 1,
        'author_id': 'seed-review',
        'signals': [
          {'code': 'duplicate_text'},
        ],
      },
    ])!;
    expect(summary['uniqueIds'], 0);
    expect(summary['flaggedIdPercent'], isNull);
    expect(summary['averageStars'], 3);
  });
}
