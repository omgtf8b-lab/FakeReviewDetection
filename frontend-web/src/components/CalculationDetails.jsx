import React from 'react';

export default function CalculationDetails({ result }) {
  const details = result?.calculation_details;
  const policy = result?.purchase_support?.policy;
  if (!details) return <p className="inspect-muted">Phân tích lại để xem công thức và thống kê ID tài khoản.</p>;
  const { rating, abnormal, accounts, support, model } = details;
  return <section className="calculation-details" aria-label="Công thức và thống kê phân tích">
    <h3>Các chỉ số được tính như thế nào?</h3>
    <div className="calculation-table"><table>
      <thead><tr><th>Chỉ số</th><th>Công thức</th><th>Kết quả thực tế</th></tr></thead>
      <tbody>
        <tr><th>Điểm hỗ trợ mua</th><td>P / N × 100</td><td>{support.positive_low_signal} / {support.eligible} × 100 = <strong>{support.score == null ? 'Chưa đủ căn cứ để công bố điểm' : `${support.score}/100`}</strong></td></tr>
        <tr><th>Sao trung bình</th><td>Tổng số sao / số bình luận có sao hợp lệ</td><td>{rating.sum} / {rating.count} = <strong>{rating.average == null ? 'Chưa có sao hợp lệ' : `${rating.average}/5`}</strong></td></tr>
        <tr><th>Bình luận có dấu hiệu</th><td>A / T × 100</td><td>{abnormal.flagged_reviews} / {abnormal.total_reviews} × 100 = <strong>{abnormal.percent == null ? 'Chưa có dữ liệu' : `${abnormal.percent}%`}</strong></td></tr>
        <tr><th>Tổng lượt dấu hiệu</th><td>Cộng số bình luận của từng loại dấu hiệu</td><td><strong>{abnormal.signal_hits}</strong> lượt; một bình luận có thể có nhiều loại dấu hiệu.</td></tr>
      </tbody>
    </table></div>
    <p><strong>P</strong> là số bình luận tích cực và không bị gắn dấu hiệu; <strong>N</strong> là số bình luận có nội dung kiểm tra được và có sao hoặc sentiment hợp lệ. <strong>A</strong> là số bình luận có ít nhất một dấu hiệu; <strong>T</strong> là toàn bộ {details.total_reviews} bình luận đang xét. Mỗi bình luận chỉ tính một lần trong A.</p>
    <p>Hiện có {support.excluded} bình luận không đủ hai loại thông tin nên không đưa vào N. Sao 4–5 được phân nhóm tích cực, 3 trung lập, 1–2 tiêu cực khi chưa có model sentiment hợp lệ. Điểm sao vẫn tính cả bình luận có dấu hiệu.</p>
    <p><strong>Điều kiện công bố điểm:</strong> N ít nhất {policy?.min_reviews}; N/T ít nhất {100*(policy?.min_joint_ratio ?? 0)}%; số bản thu ít nhất {100*(policy?.min_coverage ?? 0)}% tổng nguồn và mẫu số nguồn nhất quán. Phân tích toàn bộ bình luận nội bộ đã duyệt đạt 100% độ phủ trong phạm vi này.</p>
    <p><strong>Quy tắc kết luận:</strong> Đủ điều kiện dữ liệu và điểm từ {policy?.consider_score}/100, tỷ lệ có dấu hiệu dưới {abnormal.warning_at_percent}%: đáng mua theo tiêu chí đánh giá. Điểm dưới {policy?.caution_below}/100 hoặc tỷ lệ có dấu hiệu từ {abnormal.warning_at_percent}%: nên xem kỹ trước khi mua. Khoảng điểm còn lại: cần xem thêm. Thiếu căn cứ: chưa khuyến nghị.</p>
    <p className="inspect-muted">Các ngưỡng là chính sách tham khảo đang cấu hình, chưa phải ngưỡng được hiệu chuẩn từ tập kiểm định.</p>
    <h4>Dấu hiệu bất thường theo loại</h4>
    {abnormal.by_type.length ? <div className="calculation-table"><table><thead><tr><th>Loại dấu hiệu</th><th>Bình luận</th><th>Trên tổng đang xét</th></tr></thead><tbody>{abnormal.by_type.map(item => <tr key={item.code}><td>{signalLabel(item.code)}</td><td>{item.reviews}</td><td>{item.percent}%</td></tr>)}</tbody></table></div> : <p>Chưa phát hiện dấu hiệu theo các kiểm tra đang áp dụng.</p>}
    <h4>Thống kê theo ID tài khoản</h4>
    <p><strong>{accounts.unique_ids}</strong> ID khác nhau · <strong>{accounts.reviews_with_id}</strong> bình luận có ID · <strong>{accounts.missing_id_reviews}</strong> bình luận thiếu ID · <strong>{accounts.repeated_ids}</strong> ID xuất hiện từ 3 lần.</p>
    <p>{accounts.note} {accounts.basis === 'marketplace_user_fk' ? 'ID được lấy từ tài khoản gắn với bình luận trong PostgreSQL; không suy ra từ tên hiển thị.' : 'ID do nguồn cung cấp, chưa xác minh danh tính.'}</p>
    {!!accounts.top_repeated.length && <div className="calculation-table"><table><thead><tr><th>ID tài khoản</th><th>Số bình luận</th><th>Có dấu hiệu</th></tr></thead><tbody>{accounts.top_repeated.map(row => <tr key={row.user_id}><td>{row.user_id}</td><td>{row.reviews}</td><td>{row.flagged_reviews}</td></tr>)}</tbody></table><p>Hiển thị tối đa 20 tài khoản lặp nhiều nhất; lặp tài khoản chưa chứng minh gian lận.</p></div>}
    <h4>Phạm vi AI thực tế</h4>
    <p>{model.analyzed_reviews} / {details.total_reviews} bình luận đã được model xử lý. {model.analyzed_reviews === 0 ? 'Các dấu hiệu của kết quả này đến từ kiểm tra theo quy tắc; chưa có điểm AI cho ngôn ngữ được chọn.' : 'Xem task, phiên bản và kết quả model trong chi tiết bình luận.'} Teencode và viết tắt tự thân không phải dấu hiệu bất thường.</p>
  </section>;
}

function signalLabel(code) {
  return { duplicate_text: 'Nội dung trùng sau chuẩn hóa', very_short: 'Nội dung quá ngắn',
    external_contact: 'Link hoặc kênh liên hệ ngoài', repeated_author: 'ID tác giả xuất hiện từ 3 lần',
    reused_media: 'Dấu hiệu tái sử dụng ảnh/video', english_or_cg_model: 'Model tiếng Anh phát hiện dấu hiệu nội dung sinh tự động' }[code] || code;
}
