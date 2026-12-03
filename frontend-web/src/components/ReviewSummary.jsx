import React from 'react';
import { summarizeReviews } from '../lib/reviewSummary';

const count = value => Number(value).toLocaleString('vi-VN');
const stars = value => value == null ? 'Chưa có số sao' : `${value.toLocaleString('vi-VN', {minimumFractionDigits:1,maximumFractionDigits:2})}/5`;

export default function ReviewSummary({ result }) {
  const summary = result.presentation_only ? result.review_summary : summarizeReviews(result.reviews);
  if (!summary) return null;
  return <section className="review-summary" aria-label="Tóm tắt căn cứ đánh giá">
    <h4>{result.presentation_only ? 'Tóm tắt tình huống minh họa' : 'Căn cứ từ các đánh giá đã xem'}</h4>
    <div className="review-summary-grid">
      <div><span>Bình luận có dấu hiệu</span><strong>{count(summary.flaggedReviews)} / {count(summary.totalReviews)}</strong><small>{summary.flaggedPercent.toLocaleString('vi-VN')}% bình luận được xét</small></div>
      <div><span>Đánh giá trung bình</span><strong>{stars(summary.averageStars)}</strong><small>Từ {count(summary.ratedReviews)} bình luận có sao</small></div>
      <div><span>ID đánh giá cao</span><strong>{summary.ratedIds ? `${count(summary.highIds)} / ${count(summary.ratedIds)}` : 'Chưa đủ ID'}</strong><small>{summary.ratedIds ? 'ID có mức sao trung bình từ 4 trở lên' : 'Chưa gắn được tài khoản với đánh giá'}</small></div>
      <div><span>ID cần xem kỹ</span><strong>{summary.uniqueIds ? `${count(summary.flaggedIds)} / ${count(summary.uniqueIds)}` : 'Chưa đủ ID'}</strong><small>{summary.uniqueIds ? `${summary.flaggedIdPercent.toLocaleString('vi-VN')}% ID đọc được` : 'Chưa thể tính tỷ lệ theo tài khoản'}</small></div>
    </div>
    <p>Đã xem <strong>{count(summary.totalReviews)}</strong> bình luận; <strong>{count(summary.positiveReviews)}</strong> bình luận chấm từ 4 sao. Đọc được <strong>{count(summary.uniqueIds)}</strong> ID tài khoản khác nhau.</p>
    <p>Chưa ghi nhận dấu hiệu: <strong>{count(summary.totalReviews - summary.flaggedReviews)} / {count(summary.totalReviews)}</strong> bình luận{summary.uniqueIds > 0 && <> · <strong>{count(summary.uniqueIds - summary.flaggedIds)} / {count(summary.uniqueIds)}</strong> ID</>}.</p>
    {summary.ratedIds > 0 && <p>{count(summary.highIds)} ID chấm cao · {count(summary.lowIds)} ID chấm thấp · Sao trung bình khi mỗi ID tính một lượt: <strong>{stars(summary.averageStarsById)}</strong>.</p>}
    {summary.missingIds > 0 && <p className="review-summary-note">{count(summary.missingIds)} bình luận chưa gắn ID nên chưa đưa vào tỷ lệ theo tài khoản.</p>}
    {result.reviews?.some(row => row.author_id_basis === 'synthetic_scenario') && <p className="review-summary-note">Dữ liệu mẫu có ID người viết minh họa; không phải tài khoản đăng nhập thật.</p>}
    <p className="review-summary-note">{result.presentation_only ? 'Số bình luận có dấu hiệu ở đây là giả định minh họa. ' : ''}Mỗi ID chỉ tính một lần.</p>
  </section>;
}
