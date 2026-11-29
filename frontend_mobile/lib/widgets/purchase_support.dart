import 'package:flutter/material.dart';

class PurchaseSupport extends StatelessWidget {
  const PurchaseSupport({super.key, required this.data});
  final Map data;
  @override
  Widget build(BuildContext context) {
    final p = data['purchase_support'] as Map?;
    if (p == null) {
      return const Card(
        child: Padding(
          padding: EdgeInsets.all(16),
          child: Text(
            'Bản lưu chưa có chỉ số hỗ trợ mua. Hãy phân tích lại bản lưu để cập nhật.',
          ),
        ),
      );
    }
    final raw = p['score'];
    final score =
        raw is num &&
            raw.isFinite &&
            raw >= 0 &&
            raw <= 100 &&
            ['CONSIDER', 'REVIEW_MORE', 'CAUTION'].contains(p['status'])
        ? raw
        : null;
    final scope = data['scope'] as Map?;
    final collected =
        p['collected_reviews'] ?? scope?['collected_records'] ?? 0;
    final usable = p['usable_reviews'] ?? scope?['valid_records'] ?? 0;
    final groups = scope?['groups'] as Map? ?? {};
    final coverage = scope?['coverage_ratio'];
    final target = p['sample_target'] as Map?;
    final counts = (p['sentiment'] as Map?)?['counts'] as Map? ?? {};
    final policy = p['policy'] as Map? ?? {};
    String pct(dynamic value) =>
        value is num ? '${value.toStringAsFixed(1)}%' : 'chưa biết';
    final total =
        (groups['low_signals'] ?? 0) +
        (groups['suspected_spam'] ?? 0) +
        (groups['uncertain'] ?? 0);
    return Card(
      color: const Color(0xFFF4F8FF),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (p['data_kind'] == 'synthetic')
              const Text(
                'DỮ LIỆU TỔNG HỢP KIỂM THỬ — không dùng để quyết định mua sản phẩm thật.',
                style: TextStyle(
                  color: Colors.deepOrange,
                  fontWeight: FontWeight.bold,
                ),
              ),
            const Text(
              'HỖ TRỢ CÂN NHẮC MUA',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
            if (p['identity_warning'] != null)
              Text(p['identity_warning'].toString()),
            if (p['sample_observation'] != null)
              Text(p['sample_observation'].toString()),
            if (p['next_step'] != null)
              Text('Gợi ý tiếp theo: ${p['next_step']}'),
            Text(
              score == null
                  ? 'CHƯA ĐỦ DỮ LIỆU'
                  : 'ĐIỂM HỖ TRỢ CÂN NHẮC MUA: ${score % 1 == 0 ? score.toInt().toString() : score.toString()}/100',
              style: const TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
                color: Color(0xFF193B65),
              ),
            ),
            Text(
              '${p['conclusion'] ?? ''}',
              style: const TextStyle(fontWeight: FontWeight.bold),
            ),
            Text(
              score == null
                  ? 'Chưa công bố điểm mua hàng.'
                  : '${pct(p['support_percent'])} review đủ điều kiện vừa ít dấu hiệu vừa tích cực.',
            ),
            Text(
              'Mức căn cứ: ${score == null ? 'chưa đủ' : 'mẫu mô tả có giới hạn, chưa bảo đảm đại diện'}.',
            ),
            Text(
              'Nguồn công bố: ${p['total_reported_reviews'] ?? 'chưa biết'} · Đã lưu trong mẫu: $collected · Có nội dung kiểm tra: $usable · Đã chọn: ${p['selected_reviews'] ?? p['analyzed_reviews']} · Đã phân tích: ${p['analyzed_reviews']}.',
            ),
            if (target != null)
              Text(
                target['minimum_collected'] == null
                    ? 'Cần ít nhất ${target['minimum_eligible']} bình luận đủ thông tin. Cần tổng đánh giá của sàn để tính mục tiêu thu.'
                    : 'Mục tiêu thu tối thiểu ${target['minimum_collected']} bình luận (còn thiếu ${target['additional_collected']}). Cần ít nhất ${target['minimum_eligible']} bình luận đủ thông tin (còn thiếu ${target['additional_eligible']}).',
              ),
            if (target != null)
              Text(
                '${target['flagged_usable']}/${target['usable_in_sample']} bình luận có dấu hiệu đáng ngờ trong mẫu có dữ liệu kiểm tra. Mẫu theo thứ tự hiển thị có thể thiên lệch.',
              ),
            if (p['total_reported_reviews'] != null &&
                p['reported_total_basis'] ==
                    'user_declared_total_not_independently_verified')
              const Text(
                'Tổng đánh giá do dữ liệu nhập khai báo, chưa đối chiếu độc lập với sàn.',
              ),
            Text(
              'Bao phủ tham khảo: ${coverage is num ? pct(coverage * 100) : 'chưa biết'} · Thiếu ID nguồn: ${p['missing_source_ids']}.',
            ),
            if (total > 0)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Row(
                  children: [
                    for (final entry in [
                      ['low_signals', const Color(0xFF2C8068)],
                      ['suspected_spam', const Color(0xFFBC5941)],
                      ['uncertain', Colors.grey],
                    ])
                      if ((groups[entry[0]] ?? 0) > 0)
                        Expanded(
                          flex: (groups[entry[0]] as num).toInt(),
                          child: Container(
                            height: 12,
                            color: entry[1] as Color,
                          ),
                        ),
                  ],
                ),
              ),
            Text(
              'Không phát hiện dấu hiệu: ${groups['low_signals'] ?? 0} (${pct(p['low_signal_percent'])}) · Đáng ngờ: ${groups['suspected_spam'] ?? 0} (${pct(p['suspicious_percent'])}) · Chưa đủ căn cứ: ${groups['uncertain'] ?? 0} (${pct(p['uncertain_percent'])}).',
            ),
            Text(
              'Phân phối rating nguồn: ${((data['summary'] as Map?)?['rating_distribution'] as Map? ?? {}).entries.map((e) => '${e.key} sao: ${e.value}').join(' · ')}. Đây là số sao, không phải AI sentiment.',
            ),
            if (((p['sentiment'] as Map?)?['learned_model_reviews'] as num? ??
                    0) ==
                0)
              const Text('Chưa có AI sentiment hợp lệ cho mẫu này.'),
            Text(
              'Thái độ: tích cực ${counts['positive'] ?? 0} · trung lập ${counts['neutral'] ?? 0} · tiêu cực ${counts['negative'] ?? 0} · chưa biết ${counts['unassessed'] ?? 0}. Theo sao nguồn khi chưa có model sentiment hợp lệ, không phải NLP cảm xúc.',
            ),
            Text(
              'Có thông tin thái độ: ${pct(p['sentiment_available_percent'])}. Tích cực trong nhóm ít dấu hiệu có đủ thái độ: ${pct(p['positive_within_low_signal_joint_percent'])}.',
            ),
            ExpansionTile(
              title: const Text('Cách tính và giới hạn'),
              children: [
                Text(
                  '${p['formula']} · P=${p['numerator_positive_low_signal']}, N=${p['denominator_joint_eligible']}.',
                ),
                Text(
                  'Loại khỏi phép tính: ${p['excluded_records']}; thiếu nội dung ${p['exclusions']?['insufficient_content'] ?? 0}, thiếu thái độ ${p['exclusions']?['missing_sentiment_among_usable'] ?? 0}.',
                ),
                Text(
                  p['sampling_method'] == 'first_observed_order_not_random'
                      ? 'Lấy theo thứ tự tiếp cận, không phải ngẫu nhiên.'
                      : 'Toàn bộ bản đã thu, không bảo đảm toàn bộ nguồn.',
                ),
                for (final limitation in p['limitations'] as List? ?? [])
                  Text('$limitation'),
                Text(
                  'Ngưỡng tham khảo: ${policy['min_reviews']} review; cân nhắc từ ${policy['consider_score']}/100, thận trọng dưới ${policy['caution_below']}/100.',
                ),
              ],
            ),
            for (final reason in p['reasons'] as List? ?? [])
              Text(
                '${reason['message']}',
                style: const TextStyle(color: Color(0xFF92631A)),
              ),
            if (score == null)
              const Text(
                'Hãy tải thêm review khi được phép, xuất/gộp thêm batch Reader hoặc JSON.',
              ),
            const Text(
              'Điểm không phải xác suất sản phẩm tốt, hàng thật hoặc bảo đảm hài lòng.',
            ),
          ],
        ),
      ),
    );
  }
}
