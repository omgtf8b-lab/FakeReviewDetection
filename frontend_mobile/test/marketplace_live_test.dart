import 'package:flutter_test/flutter_test.dart';
import 'package:frontend_mobile/marketplace/market_api.dart';
import 'package:frontend_mobile/marketplace/market_analysis.dart';

void main() {
  test('live Marketplace API supplies the shared catalog and complete approved reviews', () async {
    final catalog = await MarketApi.catalog();
    expect(items(catalog, 'shops').length, 20);
    expect(items(catalog, 'products').length, 500);
    expect(catalog['reviewTotal'], 311664);
    final product = items(
      catalog,
      'products',
    ).firstWhere((p) => p['id'] == 'beauty-1-p10');
    final rows = await MarketApi.allReviews('${product['id']}');
    expect(rows.length, 152);
    expect(product['sold'], 190);
    final result = demoAnalysis(product, rows)!;
    expect((result['review_summary'] as Map)['totalReviews'], 152);
    expect(
      (result['assumed_signals'] as Map)['percent'],
      inInclusiveRange(20, 40),
    );
  }, skip: !const bool.fromEnvironment('LIVE_MARKETPLACE'));
}
