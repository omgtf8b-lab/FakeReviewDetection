import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:frontend_mobile/services/auth_state.dart';
import 'package:frontend_mobile/services/workspace_api.dart';

void main() {
  test(
    'CSV upload retains product URL and session in multipart request',
    () async {
      AuthState.instance.setSessionForTesting(
        token: 'synthetic-token',
        user: null,
      );
      WorkspaceApi.clientFactory = () => MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.url.path, '/api/product-links/import-csv');
        expect(request.headers['authorization'], 'Bearer synthetic-token');
        expect(request.body, contains('name="url"'));
        expect(request.body, contains('https://shopee.vn/product/1/2'));
        expect(request.body, contains('reviews.csv'));
        return http.Response(
          '{"id":7,"status":"queued"}',
          202,
          headers: {'content-type': 'application/json'},
        );
      });
      try {
        final result = await WorkspaceApi.upload(
          '/api/product-links/import-csv',
          [
            http.MultipartFile.fromBytes(
              'file',
              utf8.encode('text\nSynthetic fixture\n'),
              filename: 'reviews.csv',
            ),
          ],
          fields: {'url': 'https://shopee.vn/product/1/2'},
        );
        expect(result['id'], 7);
      } finally {
        WorkspaceApi.clientFactory = http.Client.new;
        AuthState.instance.setSessionForTesting(token: null, user: null);
      }
    },
  );
}
