import 'package:flutter/material.dart';

class ReviewTrustOverview extends StatelessWidget {
  final Map summary;
  final VoidCallback onViewReviews;
  const ReviewTrustOverview({super.key, required this.summary, required this.onViewReviews});

  @override
  Widget build(BuildContext context) {
    final total = (summary['totalReviews'] as num?)?.toInt() ?? 0;
    final flagged = (summary['flaggedReviews'] as num?)?.toInt() ?? 0;
    final fraction = total > 0 ? ((total - flagged) / total).clamp(0.0, 1.0).toDouble() : 0.0;
    final percent = total > 0 ? '${(fraction * 100).toStringAsFixed(1).replaceFirst(RegExp(r'\.0$'), '').replaceAll('.', ',')}%' : '—';
    final ring = SizedBox(width: 102, height: 102, child: Stack(alignment: Alignment.center, children: [
      SizedBox.expand(child: CircularProgressIndicator(value: fraction, strokeWidth: 8,
        color: const Color(0xFF315FEA), backgroundColor: total > 0 ? const Color(0xFFEDB66B) : const Color(0xFFDCE4EE),
        semanticsLabel: '$percent bình luận chưa ghi nhận dấu hiệu')),
      Column(mainAxisSize: MainAxisSize.min, children: [Text(percent, style: const TextStyle(fontSize: 23, fontWeight: FontWeight.w800)),
        Text(total > 0 ? 'ít dấu hiệu' : 'chưa có dữ liệu', style: const TextStyle(fontSize: 10, color: Colors.blueGrey))]),
    ]));
    final copy = Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const Text('ĐỘ TIN CẬY ĐÁNH GIÁ', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: Color(0xFF315FEA))),
      const SizedBox(height: 7),
      const Text('Xem rõ hơn trước khi mua', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
      const SizedBox(height: 7),
      Text(total > 0 ? '$flagged / $total bình luận cần xem kỹ' : 'Chưa có bình luận để tổng hợp.', style: const TextStyle(fontSize: 12, color: Colors.blueGrey)),
      if (total > 0) TextButton(onPressed: onViewReviews, child: const Text('Xem bình luận ↓')),
    ]);
    return Container(margin: const EdgeInsets.only(bottom: 18), padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(color: const Color(0xFFF3F7FF), border: Border.all(color: const Color(0xFFDCE5F7)), borderRadius: BorderRadius.circular(18)),
      child: LayoutBuilder(builder: (context, size) => size.maxWidth < 280
        ? Column(crossAxisAlignment: CrossAxisAlignment.start, children: [ring, const SizedBox(height: 16), copy])
        : Row(children: [ring, const SizedBox(width: 22), Expanded(child: copy)])));
  }
}
