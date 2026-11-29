import React from 'react';
import {purchaseSupportView} from '../lib/purchaseSupport';
const pct=v=>v==null?'chưa biết':`${Number(v).toFixed(1)}%`;
export default function PurchaseSupport({result}) {
 const p=purchaseSupportView(result),g=result?.scope?.groups||{},counts=p.sentiment?.counts||{};
 const coverage=result?.scope?.coverage_ratio;
 const target=p.sample_target;
 return <section className="purchase-support" aria-label="Kết luận hỗ trợ cân nhắc mua">
  {p.data_kind==='synthetic'&&<p className="inspect-warning"><strong>DỮ LIỆU TỔNG HỢP KIỂM THỬ — không dùng để quyết định mua sản phẩm thật.</strong></p>}
  <p className="inspect-eyebrow">HỖ TRỢ CÂN NHẮC MUA</p>
  <h3>{p.score==null?'CHƯA ĐỦ DỮ LIỆU':`ĐIỂM HỖ TRỢ CÂN NHẮC MUA: ${p.score}/100`}</h3>
  <p><strong>{p.conclusion}</strong></p>
  {p.sample_observation&&<p>{p.sample_observation}</p>}
  {p.identity_warning&&<p className="inspect-warning">{p.identity_warning}</p>}
  {p.next_step&&<p><strong>Gợi ý tiếp theo:</strong> {p.next_step}</p>}
  {p.available&&<>
   <p>{p.score==null?'Chưa công bố điểm mua hàng.':`${pct(p.support_percent)} review đủ điều kiện vừa ít dấu hiệu đáng ngờ vừa tích cực.`} Mức căn cứ: {p.confidence==='insufficient'?'chưa đủ':'mẫu mô tả có giới hạn, chưa bảo đảm đại diện'}.</p>
   <p>Nguồn công bố: {p.total_reported_reviews??'chưa biết'} · Đã lưu trong mẫu: {p.collected_reviews} · Có nội dung kiểm tra: {p.usable_reviews} · Đã chọn: {p.selected_reviews??p.analyzed_reviews} · Đã phân tích: {p.analyzed_reviews}.</p>
   {p.total_reported_reviews!=null&&p.reported_total_basis==='user_declared_total_not_independently_verified'&&<p>Tổng đánh giá do dữ liệu nhập khai báo, chưa đối chiếu độc lập với sàn.</p>}
   <p>Bao phủ tham khảo: {coverage==null?'chưa biết':pct(100*coverage)}. Thiếu ID nguồn: {p.missing_source_ids}. Tổng nguồn có thể gồm lượt chấm sao không có nội dung.</p>
   {target&&<p>{target.minimum_collected==null
    ? `Cần tối thiểu ${target.minimum_eligible} bình luận đủ thông tin. Nhập hoặc thu tổng đánh giá của sàn để tính mục tiêu thu.`
    : `Mục tiêu thu tối thiểu ${target.minimum_collected} bình luận (còn thiếu ${target.additional_collected}), trong đó cần ít nhất ${target.minimum_eligible} bình luận đủ thông tin (còn thiếu ${target.additional_eligible}).`}
    {' '}Trong ${target.usable_in_sample} bình luận có dữ liệu kiểm tra, ${target.flagged_usable} có dấu hiệu đáng ngờ. Mẫu theo thứ tự hiển thị có thể thiên lệch.</p>}
   <div className="purchase-group-bar"  aria-label="Phân bố nhóm review trong mẫu">{[['low_signals','#2c8068'],['suspected_spam','#bc5941'],['uncertain','#8b909b']].map(([key,color])=>g[key]>0&&<span key={key} style={{flex:g[key],background:color}} />)}</div>
   <p>Không phát hiện dấu hiệu: {g.low_signals??0} ({pct(p.low_signal_percent)}) · Đáng ngờ: {g.suspected_spam??0} ({pct(p.suspicious_percent)}) · Chưa đủ căn cứ: {g.uncertain??0} ({pct(p.uncertain_percent)}).</p>
   <p>Phân phối rating nguồn: {Object.entries(result?.summary?.rating_distribution||{}).sort(([a],[b])=>Number(a)-Number(b)).map(([rating,count])=>`${Number(rating)} sao: ${count}`).join(' · ')||'chưa có số sao'}. Đây là số sao, không phải AI sentiment.</p>
   {!(p.sentiment?.learned_model_reviews>0)&&<p>Chưa có AI sentiment hợp lệ cho mẫu này.</p>}
   <p>Thái độ: tích cực {counts.positive??0} · trung lập {counts.neutral??0} · tiêu cực {counts.negative??0} · chưa biết {counts.unassessed??0}. Phân nhóm theo sao nguồn khi chưa có model sentiment hợp lệ; không phải NLP cảm xúc.</p>
   <p>Có thông tin thái độ: {pct(p.sentiment_available_percent)}. Tích cực trong nhóm ít dấu hiệu có đủ thái độ: {pct(p.positive_within_low_signal_joint_percent)}.</p>
   <details><summary>Cách tính và giới hạn nhận định</summary><p>{p.formula}. P={p.numerator_positive_low_signal}, N={p.denominator_joint_eligible}.</p><p>Loại khỏi phép tính: {p.excluded_records}; thiếu nội dung {p.exclusions?.insufficient_content??0}, thiếu thái độ trong nhóm có nội dung {p.exclusions?.missing_sentiment_among_usable??0}.</p><p>{p.sampling_method==='first_observed_order_not_random'?'Lấy theo thứ tự tiếp cận, không phải mẫu ngẫu nhiên.':'Toàn bộ bản đã thu, không bảo đảm toàn bộ nguồn.'}</p>{p.limitations?.map((x,i)=><p key={i}>{x}</p>)}<p>Ngưỡng tham khảo: tối thiểu {p.policy.min_reviews} review đủ thông tin; độ phủ {100*p.policy.min_coverage}%; cân nhắc từ {p.policy.consider_score}/100, thận trọng dưới {p.policy.caution_below}/100.</p></details>
   {p.reasons?.length>0&&<div className="inspect-warning">{p.reasons.map(r=><p key={r.code}>{r.message}</p>)}<p>Hãy tải thêm review bằng giao diện sàn khi được phép, xuất/gộp thêm batch Reader hoặc JSON để bổ sung dữ liệu.</p></div>}
   <p className="inspect-muted">Điểm tổng hợp tín hiệu trong mẫu, không phải xác suất sản phẩm tốt, hàng thật hoặc bảo đảm hài lòng.</p>
  </>}
 </section>;
}