import React from 'react';
export default function ReviewDataQuality({result}) {
 const s=result?.summary||{},coverage=s.metadata_coverage||{};
 if(s.analysis_review_count==null)return null;
 const total=s.observed_reviews??0,scope=result.scope;
 return <section className="inspect-data-quality" aria-label="Chất lượng dữ liệu thu thập">
  <h3>Dữ liệu nào đang làm căn cứ?</h3>
  <p>Đã nhận {total} bản ghi; {s.analysis_review_count} bản ghi có nội dung để kiểm tra theo quy tắc, chưa xác minh đầy đủ.</p>
  <p>ID nguồn: {s.source_review_ids??0}/{total} · ID tác giả: {coverage.author_ids??0}/{total} · Có sao: {coverage.ratings??0}/{total} · Có ngày: {coverage.dates??0}/{total}.</p>
  {!!s.label_only_fragments&&<p>{s.label_only_fragments} bản ghi chỉ có nhãn thuộc tính, chưa đủ nội dung review.</p>}
  {!!result.media?.excluded_small_image_references&&<p>{result.media.excluded_small_image_references} tham chiếu ảnh rất nhỏ theo tên URL đã được loại khỏi bằng chứng tái sử dụng. Chưa xác minh đó là icon.</p>}
  {scope&&<><p>Nguồn công bố: {scope.source_reported_total??'chưa biết'} · Nhận được: {scope.collected_records} · Có dữ liệu kiểm tra: {scope.valid_records} · Chọn phân tích: {scope.selected_records} · Đã kiểm tra: {scope.analyzed_records}.</p>
   <p>Bao phủ theo ID nguồn: {scope.coverage_ratio==null?'chưa xác minh':(100*scope.coverage_ratio).toFixed(1)+'%'} · {scope.analysis_mode==='all'?'Toàn bộ dữ liệu đã nhận, chưa chắc toàn bộ review trên sàn':'1.000 bản ghi đầu theo thứ tự nguồn, không phải lấy mẫu ngẫu nhiên'}.</p>
   <p>Ít dấu hiệu: {scope.groups.low_signals} · Nghi spam/cần kiểm tra: {scope.groups.suspected_spam} · Chưa chắc chắn: {scope.groups.uncertain}.</p>
   {scope.sentiment?.method==='source_rating_or_validated_model'?<p>Thái độ theo sao nguồn: tích cực {scope.sentiment.counts.positive} · trung lập {scope.sentiment.counts.neutral??0} · tiêu cực {scope.sentiment.counts.negative} · chưa có thông tin {scope.sentiment.counts.unassessed??0}. Không suy đoán cảm xúc từ từ khóa khi chưa có model hợp lệ.</p>:<p>Bản lưu cũ chưa có phân nhóm thái độ hợp lệ. Phân tích lại bản lưu để cập nhật, không đổi gợi ý từ khóa thành rating hoặc sentiment.</p>}</>}
  <p>Trường nguồn không cung cấp được giữ trống. Thiếu ID không chứng minh các bản ghi là những người đánh giá độc lập.</p>
 </section>;
}
