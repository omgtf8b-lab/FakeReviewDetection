import 'package:flutter/material.dart';

class SellerAssessment extends StatelessWidget {
  const SellerAssessment({super.key, required this.data});
  final Map data;
  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Shop: CHƯA ĐỦ DỮ LIỆU ĐÁNH GIÁ',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          Text(
            (data['seller_assessment'] as Map?)?['explanation']?.toString() ?? 'Chưa có dữ liệu cấp shop được xác minh độc lập; không đánh giá người bán từ mẫu review một sản phẩm.',
          ),
          const Text(
            'Không công bố điểm shop hoặc tỷ lệ hàng giả. Phàn nàn về hàng giả/khác mô tả là phản ánh của người viết, chưa xác minh tính chính hãng.',
          ),
        ],
      ),
    ),
  );
}
