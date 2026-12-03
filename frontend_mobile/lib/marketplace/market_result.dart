import 'package:flutter/material.dart';

import 'market_api.dart';
import '../services/auth_state.dart';
import 'market_analysis.dart';
import 'review_trust_overview.dart';
import 'shop_review_overview.dart';

String? readableReview(Json row) {
  final model = row['model_analysis'] as Map?;
  final normalized = (model?['normalization'] as Map?)?['text'] as String?;
  String comparable(String text) => text.toLowerCase().replaceAll(RegExp(r'[\s.,!?;:]+'), '');
  return normalized != null && comparable(normalized) != comparable('${row['text'] ?? ''}') ? normalized : null;
}

String buyerRating(Json row) {
  final rating = row['rating'];
  if (rating is! num || !rating.isFinite || rating < 1 || rating > 5) return 'Chưa chấm sao';
  final label = rating >= 4 ? 'Hài lòng' : rating <= 2 ? 'Không hài lòng' : 'Bình thường';
  return 'Người mua chấm: $rating/5 sao · $label';
}

class MarketResult extends StatefulWidget {
  final Json result;
  final ValueChanged<Json>? onInspectProduct;
  const MarketResult({super.key, required this.result, this.onInspectProduct});
  @override
  State<MarketResult> createState() => _MarketResultState();
}

class _MarketResultState extends State<MarketResult> {
  final evidenceKey = GlobalKey();
  String filter = 'all';
  int limit = 20, idLimit = 10;
  @override
  void didUpdateWidget(covariant MarketResult oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.result != widget.result) {
      limit = 20;
      idLimit = 10;
      filter = 'all';
    }
  }

  @override
  Widget build(BuildContext context) {
    final result = widget.result, demo = result['presentation_only'] == true;
    final rows = items(result, 'reviews');
    final users = accountLabels(rows);
    final showAccounts = [
      'admin',
      'engineer',
    ].contains(AuthState.instance.currentUser?.role);
    final support = Map<String, dynamic>.from(
      result['purchase_support'] as Map? ?? {},
    );
    final summary = demo ? result['review_summary'] as Map? : summarize(rows);
    final status = support['score'] == null
        ? 'INSUFFICIENT_EVIDENCE'
        : '${support['status']}';
    final positive = status == 'CONSIDER';
    final color = positive ? const Color(0xFF2563EB) : const Color(0xFF99621D);
    final title = switch (status) {
      'CONSIDER' => 'Có thể cân nhắc mua',
      'CAUTION' => 'Nên cẩn trọng trước khi mua',
      'REVIEW_MORE' => 'Nên xem thêm đánh giá',
      _ => 'Chưa đủ cơ sở để khuyên mua',
    };
    final visible = rows.where((row) {
      final flagged = (row['signals'] as List? ?? []).isNotEmpty;
      final rating = (row['rating'] as num?) ?? 0;
      return filter == 'all' ||
          filter == 'signals' && flagged ||
          filter == 'normal' && !flagged ||
          filter == 'positive' && rating >= 4 ||
          filter == 'negative' && rating > 0 && rating <= 2;
    }).toList();
    final warnings = items(result, 'warning_accounts');
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (demo)
          const Padding(
            padding: EdgeInsets.only(bottom: 12),
            child: Text(
              'Kết quả minh họa · ID và phân nhóm demo, không phải dự đoán AI.',
              style: TextStyle(color: Color(0xFF64748B), fontSize: 12),
            ),
          ),
        if (summary != null) ReviewTrustOverview(summary: summary, onViewReviews: () {
          final target = evidenceKey.currentContext;
          if (target != null) Scrollable.ensureVisible(target, duration: const Duration(milliseconds: 350));
        }),
        Container(
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
            color: positive ? const Color(0xFFF0F5FF) : const Color(0xFFFFFAF1),
            border: Border.all(color: color.withValues(alpha: .25)),
            borderRadius: BorderRadius.circular(18),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(
                    positive ? Icons.verified_outlined : Icons.shield_outlined,
                    color: color,
                    size: 32,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      title,
                      style: TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.w800,
                        color: color,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              Text(
                positive
                    ? 'Đánh giá hiện có mang lại tín hiệu tích cực. Hãy đối chiếu nhu cầu, giá và chính sách của cửa hàng.'
                    : 'Bạn nên đọc kỹ phản hồi thực tế và chính sách đổi trả trước khi quyết định.',
              ),
              if (summary != null) ...[
                const SizedBox(height: 20),
                const Text(
                  'Căn cứ từ các đánh giá đã xem',
                  style: TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 12),
                LayoutBuilder(
                  builder: (context, size) => Wrap(
                    spacing: 10,
                    runSpacing: 10,
                    children: [
                      _stat(
                        'Bình luận có dấu hiệu',
                        '${summary['flaggedReviews']} / ${summary['totalReviews']}',
                        '${summary['flaggedPercent']}% bình luận được xét',
                        size.maxWidth,
                      ),
                      _stat(
                        'Sao trung bình',
                        summary['averageStars'] == null
                            ? 'Chưa có sao'
                            : '${summary['averageStars']}/5',
                        '${summary['ratedReviews']} bình luận có sao',
                        size.maxWidth,
                      ),
                      _stat(
                        'ID đánh giá cao',
                        (summary['ratedIds'] as num) > 0
                            ? '${summary['highIds']} / ${summary['ratedIds']}'
                            : 'Chưa đủ ID',
                        'Mức sao trung bình từ 4 trở lên',
                        size.maxWidth,
                      ),
                      _stat(
                        'ID có dấu hiệu spam',
                        (summary['uniqueIds'] as num) > 0
                            ? '${summary['flaggedIds']} / ${summary['uniqueIds']}'
                            : 'Chưa đủ ID',
                        'ID khác nhau đọc được',
                        size.maxWidth,
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  'Chưa ghi nhận dấu hiệu: ${(summary['totalReviews'] as num) - (summary['flaggedReviews'] as num)} / ${summary['totalReviews']} bình luận.',
                ),
                if ((summary['missingIds'] as num) > 0)
                  Text(
                    '${summary['missingIds']} bình luận chưa gắn ID tài khoản.',
                    style: const TextStyle(
                      fontSize: 12,
                      color: Colors.blueGrey,
                    ),
                  ),
              ],
              const SizedBox(height: 12),
              const Text(
                'Có dấu hiệu chưa chứng minh spam. Mỗi ID chỉ đếm một lần; gợi ý không bảo đảm chất lượng sản phẩm.',
                style: TextStyle(fontSize: 12, color: Colors.blueGrey),
              ),
            ],
          ),
        ),
        if (result['internal_shop_id'] != null) ShopReviewOverview(shopId:'${result['internal_shop_id']}',onSelect:widget.onInspectProduct),
        if (showAccounts && warnings.isNotEmpty) ...[
          const SizedBox(height: 20),
          Text(
            'ID thuộc nhóm cảnh báo (${warnings.length})',
            style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
          ),
          ...warnings
              .take(idLimit)
              .map(
                (a) => ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Icon(
                    Icons.warning_amber_rounded,
                    color: Colors.orange,
                  ),
                  title: Text(
                    "ID tài khoản: ${users['${a['user_id']}']?.substring(4) ?? 'Chưa có ID'}",
                    style: const TextStyle(fontSize: 12),
                  ),
                  subtitle: Text(
                    "${users['${a['user_id']}'] ?? ''}\n${a['reviews']} bình luận cảnh báo",
                  ),
                ),
              ),
          if (warnings.length > idLimit)
            TextButton(
              onPressed: () => setState(() => idLimit += 10),
              child: const Text('Xem thêm ID cảnh báo'),
            ),
        ],
        const SizedBox(height: 20),
        Text(
          'Bình luận và bằng chứng',
          key: evidenceKey,
          style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w800),
        ),
        const SizedBox(height: 12),
        DropdownButtonFormField<String>(
          initialValue: filter,
          decoration: const InputDecoration(labelText: 'Lọc bình luận'),
          items: const [
            DropdownMenuItem(value: 'all', child: Text('Tất cả')),
            DropdownMenuItem(value: 'signals', child: Text('Có dấu hiệu')),
            DropdownMenuItem(
              value: 'normal',
              child: Text('Chưa ghi nhận dấu hiệu'),
            ),
            DropdownMenuItem(value: 'positive', child: Text('Từ 4 sao')),
            DropdownMenuItem(value: 'negative', child: Text('1–2 sao')),
          ],
          onChanged: (v) => setState(() {
            filter = v!;
            limit = 20;
          }),
        ),
        const SizedBox(height: 12),
        ...visible
            .take(limit)
            .map(
              (row) => Card(
                margin: const EdgeInsets.only(bottom: 10),
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        buyerRating(row),
                        style: const TextStyle(fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(height: 8),
                      Text('${row['text'] ?? row['content'] ?? ''}'),
                      if ((row['model_analysis'] as Map?)?['status'] == 'analyzed' &&
                          (row['model_analysis'] as Map?)?['score'] is num)
                        Padding(
                          padding: const EdgeInsets.only(top: 8),
                          child: Text('Điểm nghi ngờ ${(row['model_analysis'] as Map)['task'] == 'review_spam' ? 'spam' : 'viết tự động'}: ${(((row['model_analysis'] as Map)['score'] as num) * 10).toStringAsFixed(2).replaceAll('.', ',')}/10', style: const TextStyle(fontSize: 12, color: Colors.blueGrey)),
                        ),
                      if (readableReview(row) != null)
                        Padding(
                          padding: const EdgeInsets.only(top: 8),
                          child: Text('Hiểu là: ${readableReview(row)}', style: const TextStyle(fontSize: 12, color: Colors.blueGrey)),
                        ),
                      const SizedBox(height: 8),
                      if (showAccounts)
                        Text(
                          'ID tài khoản: ${users['${row['author_id']}']?.substring(4) ?? 'Chưa có ID'}',
                          style: const TextStyle(
                            fontSize: 11,
                            color: Colors.blueGrey,
                          ),
                        ),
                      if (showAccounts &&
                          users.containsKey('${row['author_id']}'))
                        Text(
                          users['${row['author_id']}']!,
                          style: const TextStyle(
                            fontSize: 11,
                            color: Colors.blueGrey,
                          ),
                        ),
                      if (row['created_at'] != null)
                        Text(
                          'Ngày: ${row['created_at']}',
                          style: const TextStyle(
                            fontSize: 11,
                            color: Colors.blueGrey,
                          ),
                        ),
                      ...(row['signals'] as List? ?? []).map(
                        (s) => Padding(
                          padding: const EdgeInsets.only(top: 7),
                          child: Text(
                            '${(s as Map)['message']}',
                            style: const TextStyle(
                              color: Color(0xFF986321),
                              fontSize: 12,
                            ),
                          ),
                        ),
                      ),
                      if ((row['images'] as List? ?? []).isNotEmpty)
                        Wrap(
                          spacing: 6,
                          children: (row['images'] as List)
                              .map(
                                (url) => Image.network(
                                  '$url',
                                  height: 80,
                                  width: 80,
                                  fit: BoxFit.cover,
                                  errorBuilder: (_, _, _) =>
                                      const Icon(Icons.broken_image_outlined),
                                ),
                              )
                              .toList(),
                        ),
                    ],
                  ),
                ),
              ),
            ),
        if (visible.isEmpty)
          const Padding(
            padding: EdgeInsets.all(20),
            child: Text('Không có bình luận phù hợp.'),
          ),
        if (visible.length > limit)
          OutlinedButton(
            onPressed: () => setState(() => limit += 20),
            child: Text('Xem thêm (${visible.length - limit} bình luận)'),
          ),
      ],
    );
  }

  Widget _stat(String title, String value, String note, double width) =>
      Container(
        width: (width - 10) / 2,
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: const Color(0xFFE1E7F1)),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: const TextStyle(fontSize: 12, color: Colors.blueGrey),
            ),
            const SizedBox(height: 8),
            Text(
              value,
              style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 20),
            ),
            const SizedBox(height: 5),
            Text(
              note,
              style: const TextStyle(fontSize: 11, color: Colors.blueGrey),
            ),
          ],
        ),
      );
}
