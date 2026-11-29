import 'package:flutter/material.dart';

String reviewQualityMessage(String flag) => switch (flag) {
  'label_only_text' =>
    'Chỉ có nhãn thuộc tính; chưa đủ nội dung review để phân tích.',
  'small_image_url_hint' => 'Ảnh có gợi ý kích thước rất nhỏ; không dùng làm bằng chứng ảnh review trùng.',
  _ => 'Có giới hạn chất lượng dữ liệu trích xuất; cần đối chiếu nguồn.',
};

class ReviewDataQuality extends StatelessWidget {
  const ReviewDataQuality({super.key, required this.data});
  final Map data;
  @override
  Widget build(BuildContext context) {
    final s = data['summary'] as Map? ?? {};
    if (s['analysis_review_count'] == null) return const SizedBox.shrink();
    final total = s['observed_reviews'] ?? 0,
        usable = s['analysis_review_count'];
    final coverage = s['metadata_coverage'] as Map? ?? {};
    final scope = data['scope'] as Map?;
    final groups = scope?['groups'] as Map? ?? {};
    final sentiment = (scope?['sentiment'] as Map?)?['counts'] as Map? ?? {};
    final tiny =
        (data['media'] as Map?)?['excluded_small_image_references'] ?? 0;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Dữ liệu nào đang làm căn cứ?',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
            Text(
              'Đã nhận $total bản ghi; $usable bản ghi có nội dung để kiểm tra theo quy tắc, chưa xác minh đầy đủ.',
            ),
            Text(
              'ID nguồn: ${s['source_review_ids'] ?? 0}/$total · ID tác giả: ${coverage['author_ids'] ?? 0}/$total · Có sao: ${coverage['ratings'] ?? 0}/$total · Có ngày: ${coverage['dates'] ?? 0}/$total.',
            ),
            if ((s['label_only_fragments'] ?? 0) > 0)
              Text(
                '${s['label_only_fragments']} bản ghi chỉ có nhãn thuộc tính, chưa đủ nội dung review.',
              ),
            if (tiny > 0)
              Text(
                '$tiny tham chiếu ảnh rất nhỏ theo tên URL đã được loại khỏi bằng chứng tái sử dụng. Chưa xác minh đó là icon.',
              ),
            if (scope != null) ...[
              Text(
                'Nguồn công bố: ${scope['source_reported_total'] ?? 'chưa biết'} · Đã nhận: ${scope['collected_records']} · Chọn phân tích: ${scope['selected_records']} · Đã kiểm tra: ${scope['analyzed_records']}.',
              ),
              Text(
                'Bao phủ theo ID: ${scope['coverage_ratio'] == null ? 'chưa xác minh' : '${((scope['coverage_ratio'] as num) * 100).toStringAsFixed(1)}%'}.',
              ),
              Text(
                'Ít dấu hiệu: ${groups['low_signals'] ?? 0} · Nghi spam/cần kiểm tra: ${groups['suspected_spam'] ?? 0} · Chưa chắc chắn: ${groups['uncertain'] ?? 0}.',
              ),
              if ((scope['sentiment'] as Map?)?['method'] ==
                  'source_rating_or_validated_model')
                Text(
                  'Theo sao nguồn — tích cực: ${sentiment['positive'] ?? 0} · Trung lập/chưa rõ: ${sentiment['neutral'] ?? 0} · Tiêu cực: ${sentiment['negative'] ?? 0} · Chưa có thông tin: ${sentiment['unassessed'] ?? 0}. Không phải phân tích NLP cảm xúc.',
                )
              else
                const Text(
                  'Bản lưu cũ chưa có phân nhóm thái độ hợp lệ. Hãy phân tích lại bản lưu; không đổi gợi ý từ khóa thành rating hoặc sentiment.',
                ),
              Text(
                'Nhận định hỗ trợ mua và điều kiện đủ dữ liệu được trình bày riêng ở đầu kết quả.',
              ),
            ],
            const Text(
              'Trường nguồn không cung cấp được giữ trống. Thiếu ID không chứng minh những người đánh giá độc lập.',
            ),
          ],
        ),
      ),
    );
  }
}
