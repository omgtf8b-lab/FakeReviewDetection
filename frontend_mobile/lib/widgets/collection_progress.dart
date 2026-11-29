import 'package:flutter/material.dart';

class CollectionProgress extends StatelessWidget {
  const CollectionProgress({super.key, required this.data});
  final Map data;
  @override
  Widget build(BuildContext context) {
    final merged = data['collection_progress'] as Map?;
    final reader =
        (merged?['last_reader_progress'] ?? data['reader_progress']) as Map?;
    final pages = data['http_page_log'] as List? ?? [];
    final ingestion = data['ingestion'] as Map?;
    if (merged == null &&
        reader == null &&
        pages.isEmpty &&
        ingestion == null) {
      return const SizedBox.shrink();
    }
    String stop(dynamic code) => switch (code) {
      'user_stopped' => 'Người dùng đã dừng batch; dữ liệu được giữ',
      'continue' => 'Đã đọc, tiếp tục trang tiếp theo',
      'target_reached' => 'Đạt mục tiêu đã cấu hình',
      'source_exhausted' => 'Nguồn báo hết trang hiện có',
      'repeated_source_ids' => 'Nguồn trả lại các ID đã thấy',
      'access_restricted' => 'Nguồn giới hạn truy cập; giữ phần đã thu',
      'time_budget' => 'Hết ngân sách thời gian; giữ phần đã thu',
      'batch_limit' =>
        'Đạt giới hạn batch; xuất JSON và đọc tiếp trong batch mới',
      'no_new_records' =>
        'Chưa nhận diện được bản mới; đối chiếu mốc và phương pháp đọc',
      'waiting_for_user_navigation' => 'Chờ chuyển trang hoặc tải thêm hợp lệ',
      'import_completed' => 'Đã nhập và cộng dồn dữ liệu',
      _ => 'Chưa ghi nhận lý do dừng',
    };
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Tiến độ thu thập và cộng dồn',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
            if (reader != null) ...[
              Text(
                'Lần đọc gần nhất: ${reader['latest_visible_candidates'] ?? 'chưa đếm'} container DOM hiển thị · đọc được ${reader['latest_visible_reviews']} · thêm ${reader['latest_new_reviews']} · trùng ID nguồn ${reader['latest_duplicate_source_ids']} · khớp trong cùng mốc ${reader['latest_same_view_matches']}.',
              ),
              Text(
                'Batch Reader: ${reader['stored_in_batch']} bản · ${reader['captures']} lần đọc · ${reader['declared_views']} mốc ${reader['view_basis'] == 'source_id_set_change' ? 'theo nhóm ID quan sát' : 'do người dùng khai báo'}; không khẳng định số trang nguồn. Chưa lưu vì giới hạn: ${reader['unsaved_due_to_limit']}.',
              ),
              Text(
                reader['latest_read_method'] == 'embedded_jsonld'
                    ? 'Đang đọc JSON-LD nhúng, không chứng minh review đang hiển thị; không cộng thêm bản giống hệt chỉ vì đổi mốc.'
                    : reader['latest_read_method'] == 'visible_dom'
                    ? 'Đọc DOM đã tải khi người dùng bấm capture.'
                    : 'Phương pháp đọc chưa khai báo; không suy ra đó là DOM hiển thị.',
              ),
              Text(stop(reader['stop_reason'])),
            ],
            if (merged != null) ...[
              Text(
                'Lần nhập: nhận ${merged['input_records_this_request']}, thêm ${merged['new_records_this_request']}, trùng ID nguồn ${merged['source_duplicates_this_request']}, khớp mã Reader cục bộ ${merged['local_reader_matches_this_request']}.',
              ),
              Text(
                'Cộng dồn: ${merged['cumulative_records']} bản · ${merged['imported_batches']} phiên bản/batch nhập · ${merged['reader_batches']} batch Reader · ${merged['reader_declared_views']} mốc tự khai báo. Có dữ liệu kiểm tra: ${data['scope']?['valid_records'] ?? 'chưa thống kê'}.',
              ),
            ],
            if (ingestion != null) ...[
              Text(
                'Lượt thu này: nhận ${ingestion['observed_records']} review; ID nguồn mới ${ingestion['new_source_ids']}; ID đã từng lưu ${ingestion['previously_seen_source_ids']}; thiếu ID ${ingestion['missing_source_ids']}.',
              ),
              Text(
                ingestion['snapshot_reused'] == true
                    ? 'Đã dùng lại snapshot có cùng bằng chứng; không ghi thêm review.'
                    : 'Snapshot mới ghi ${ingestion['review_rows_written_this_run']} dòng review. Snapshot lịch sử giữ riêng; số dòng không phải số ID mới.',
              ),
            ],
            if (pages.isNotEmpty)
              ExpansionTile(
                title: Text(
                  '${data['pages_checked'] ?? pages.length} trang HTTP đã kiểm tra',
                ),
                subtitle: Text(stop(data['collection_stop_reason'])),
                children: [
                  for (final p in pages)
                    Text(
                      'Trang ${p['page_requested'] ?? 'dừng'}: thêm ${p['new_reviews'] ?? 0}, cộng dồn ${p['cumulative_reviews'] ?? p['retained'] ?? 'chưa biết'}; ${stop(p['stop_reason'])}.',
                    ),
                ],
              ),
            const Text(
              'Mốc và mã Reader là provenance cục bộ, không phải ID sàn hoặc số người độc lập. Không giả lập đủ mục tiêu 1.000.',
            ),
          ],
        ),
      ),
    );
  }
}
