import '../services/workspace_api.dart';

typedef Json = Map<String, dynamic>;

class MarketApi {
  static Future<Json> catalog({bool management = false}) async =>
      Map<String, dynamic>.from(
        await WorkspaceApi.request(
          '/api/marketplace/catalog?management=$management',
        ) as Map,
      );
  static Future<Json> reviewPage(
    String? product, {
    int page = 1,
    String? status,
    String query = '',
    bool management = false,
  }) async {
    final uri = Uri(
      path: '/api/marketplace/reviews',
      queryParameters: {
        'product_id': ?product,
        'page': '$page',
        'page_size': '20',
        if (status != null && status.isNotEmpty) 'status': status,
        if (query.isNotEmpty) 'q': query,
        if (management) 'management': 'true',
      },
    );
    return Map<String, dynamic>.from(
      await WorkspaceApi.request(uri.toString()) as Map,
    );
  }

  static Future<List<Json>> allReviews(String id) async {
    final rows = <Json>[];
    for (var page = 1; page <= 100; page++) {
      final data = await WorkspaceApi.request(
        '/api/marketplace/reviews?product_id=${Uri.encodeComponent(id)}&page=$page&page_size=200',
      ) as Map;
      rows.addAll(
        (data['items'] as List).map((e) => Map<String, dynamic>.from(e as Map)),
      );
      if (rows.length >= (data['total'] as num).toInt()) return rows;
    }
    throw Exception(
      'Sản phẩm vượt giới hạn 20.000 bình luận, chưa phân tích toàn bộ.',
    );
  }

  static Future<void> save(String entity, Json body, {String? id}) async {
    await WorkspaceApi.request(
      '/api/marketplace/$entity${id == null ? '' : '/${Uri.encodeComponent(id)}'}',
      method: id == null ? 'POST' : 'PUT',
      body: body,
    );
  }

  static Future<void> remove(String entity, String id) async {
    await WorkspaceApi.request(
      '/api/marketplace/$entity/${Uri.encodeComponent(id)}',
      method: 'DELETE',
    );
  }

  static Future<void> moderate(String id, String status) async {
    await WorkspaceApi.request(
      '/api/marketplace/reviews/${Uri.encodeComponent(id)}',
      method: 'PATCH',
      body: {'status': status},
    );
  }
}

List<Json> items(Json data, String key) => (data[key] as List? ?? [])
    .map((e) => Map<String, dynamic>.from(e as Map))
    .toList();
String money(dynamic value) {
  final raw = ((value as num?) ?? 0).round().toString();
  return '${raw.replaceAllMapped(RegExp(r'(\d)(?=(\d{3})+(?!\d))'), (m) => '${m[1]}.')} ₫';
}

String errorText(Object error) =>
    error.toString().replaceFirst('Exception: ', '');
