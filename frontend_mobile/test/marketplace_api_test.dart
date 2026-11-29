import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:frontend_mobile/marketplace/market_api.dart';
import 'package:frontend_mobile/services/workspace_api.dart';

void main() {
  test(
    'internal reviews read every API page instead of stopping at 1000',
    () async {
      final original = WorkspaceApi.clientFactory;
      final pages = <int>[];
      WorkspaceApi.clientFactory = () => MockClient((request) async {
        expect(request.url.path, '/api/marketplace/reviews');
        expect(request.url.queryParameters['product_id'], 'home-1-p1');
        final page = int.parse(request.url.queryParameters['page']!);
        pages.add(page);
        final start = (page - 1) * 200;
        final rows = [
          for (var i = start; i < start + 200 && i < 1201; i++)
            {'id': 'r-$i', 'content': 'Nội dung $i'},
        ];
        return http.Response(
          jsonEncode({'items': rows, 'total': 1201}),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      });
      try {
        final rows = await MarketApi.allReviews('home-1-p1');
        expect(rows.length, 1201);
        expect(pages, [1, 2, 3, 4, 5, 6, 7]);
      } finally {
        WorkspaceApi.clientFactory = original;
      }
    },
  );
  test(
    'CRUD uses Marketplace endpoint and preserves server permission failures',
    () async {
      final original = WorkspaceApi.clientFactory;
      WorkspaceApi.clientFactory = () => MockClient((request) async {
        expect(request.url.path, '/api/marketplace/products/product-a');
        expect(request.method, 'PUT');
        expect(jsonDecode(request.body)['name'], 'Tên mới');
        return http.Response(
          jsonEncode({'detail': 'Không có quyền sở hữu.'}),
          403,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      });
      try {
        await expectLater(
          MarketApi.save('products', {'name': 'Tên mới'}, id: 'product-a'),
          throwsException,
        );
      } finally {
        WorkspaceApi.clientFactory = original;
      }
    },
  );
}
