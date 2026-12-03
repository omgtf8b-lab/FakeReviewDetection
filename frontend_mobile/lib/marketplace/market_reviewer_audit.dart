import 'package:flutter/material.dart';

import '../services/workspace_api.dart';
import '../services/auth_state.dart';
import 'market_api.dart';
import 'market_screens.dart';

class MarketReviewerAuditScreen extends StatefulWidget {
  const MarketReviewerAuditScreen({super.key});
  @override
  State<MarketReviewerAuditScreen> createState() =>
      _MarketReviewerAuditScreenState();
}

class _MarketReviewerAuditScreenState extends State<MarketReviewerAuditScreen> {
  Json? data;
  String mode = 'demo', query = '';
  Object? error;
  bool busy = false;
  int revision = 0;
  @override
  void initState() {
    super.initState();
    if (AuthState.instance.currentUser?.role == 'seller') mode = 'live';
    load();
  }

  Future<void> load() async {
    final current = ++revision;
    setState(() => busy = true);
    try {
      final uri = Uri(
        path: '/api/marketplace/reviewer-audit',
        queryParameters: {'mode': mode, 'q': query, 'page_size': '100'},
      );
      final value = Map<String, dynamic>.from(
        await WorkspaceApi.request(uri.toString()) as Map,
      );
      if (mounted && current == revision)
        setState(() {
          data = value;
          error = null;
        });
    } catch (e) {
      if (mounted && current == revision) setState(() => error = e);
    } finally {
      if (mounted && current == revision) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Tài khoản đáng ngờ')),
    body: ListView(
      padding: const EdgeInsets.all(16),
      children: [
        TextField(
          decoration: const InputDecoration(
            labelText: 'Tìm ID / user đánh giá',
            hintText: '001 hoặc user001',
            suffixIcon: Icon(Icons.search),
          ),
          onSubmitted: (value) {
            query = value;
            load();
          },
        ),
        const SizedBox(height: 16),
        DropdownButtonFormField<String>(
          initialValue: mode,
          items: [
            if (AuthState.instance.currentUser?.role != 'seller')
              const DropdownMenuItem(
                value: 'demo',
                child: Text('Demo · 28 tài khoản'),
              ),
            const DropdownMenuItem(
              value: 'live',
              child: Text('Đánh giá từ tài khoản thực tế'),
            ),
          ],
          onChanged: (value) {
            if (value != null) {
              setState(() => mode = value);
              load();
            }
          },
        ),
        const SizedBox(height: 12),
        Text(
          mode == 'demo'
              ? 'Nhóm tài khoản demo dùng chung qua nhiều shop; không phải tài khoản thật hoặc kết quả AI.'
              : 'Hoạt động nhiều shop riêng lẻ không bị coi là spam.',
        ),
        if (busy) const LinearProgressIndicator(),
        if (error != null)
          Text(errorText(error!), style: const TextStyle(color: Colors.red)),
        if (data != null) Text('${data!['total']} tài khoản phù hợp'),
        for (final row in items(data ?? {}, 'items'))
          Card(
            child: ExpansionTile(
              leading: Icon(
                row['status'] == 'suspicious'
                    ? Icons.flag
                    : Icons.person_outline,
                color: row['status'] == 'suspicious' ? Colors.red : Colors.blue,
              ),
              title: Text('ID tài khoản: ${row['id']}'),
              subtitle: Text(
                "${row['username']}\n${row['reviews']} bình luận · ${row['shop_count']} shop",
              ),
              childrenPadding: const EdgeInsets.all(16),
              children: [
                for (final reason in row['reasons'] as List) Text('$reason'),
                const Text(
                  'Cờ đỏ là cảnh báo cần kiểm tra, chưa xác nhận tài khoản ảo.',
                ),
                for (final product in items(row, 'products'))
                  ListTile(
                    title: Text('${product['name']}'),
                    subtitle: Text(
                      "${product['shop_name']} · ${product['reviews']} đánh giá",
                    ),
                    trailing: const Icon(Icons.arrow_forward),
                    onTap: () => openMarketPage(
                      context,
                      MarketAnalysisScreen(
                        product: {
                          'id': product['id'],
                          'shopId': product['shop_id'],
                          'name': product['name'],
                          'data_kind': mode == 'demo'
                              ? 'synthetic'
                              : 'user_supplied_unverified',
                        },
                      ),
                    ),
                  ),
              ],
            ),
          ),
        if (data != null && data!['total'] == 0 && !busy)
          const Padding(
            padding: EdgeInsets.all(24),
            child: Text('Không tìm thấy tài khoản phù hợp.'),
          ),
      ],
    ),
  );
}
