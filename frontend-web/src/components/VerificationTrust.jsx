import React from 'react';
import { ArrowDown, ShieldCheck } from 'lucide-react';
import { summarizeReviews } from '../lib/reviewSummary';

export default function VerificationTrust({ result, evidenceId }) {
  const summary = summarizeReviews(result?.reviews);
  const total = summary?.totalReviews ?? 0;
  const flagged = summary?.flaggedReviews ?? 0;
  const percent = total ? Math.round((total - flagged) / total * 1000) / 10 : null;
  const label = percent == null ? '—' : `${percent.toLocaleString('vi-VN')}%`;
  return <section className="verification-trust" aria-label="Biểu đồ tổng quan đánh giá">
    <div className={`verification-trust-ring${total ? '' : ' is-empty'}`} style={{'--trust': `${percent ?? 0}%`}}
      role="img" aria-label={total ? `${label} bình luận chưa ghi nhận dấu hiệu` : 'Chưa có bình luận để tính tỷ lệ'}>
      <div><strong>{label}</strong><small>{total ? 'ít dấu hiệu' : 'chưa có dữ liệu'}</small></div>
    </div>
    <div className="verification-trust-copy">
      <span className="verification-trust-eyebrow"><ShieldCheck size={15} aria-hidden="true" /> ĐỘ TIN CẬY ĐÁNH GIÁ</span>
      <h3>Xem rõ hơn trước khi mua</h3>
      <p>{total ? `${flagged.toLocaleString('vi-VN')} / ${total.toLocaleString('vi-VN')} bình luận cần xem kỹ` : 'Chưa có bình luận để tổng hợp.'}</p>
      {total > 0 && <a href={`#${evidenceId}`}>Xem bình luận <ArrowDown size={15} aria-hidden="true" /></a>}
      <small>{result?.presentation_only ? 'Biểu đồ minh họa' : 'Từ kết quả phân tích của sản phẩm này'}</small>
    </div>
  </section>;
}
