import React, { useEffect, useState } from 'react';
import { reviewGroupLabel, sentimentLabel } from '../lib/purchaseSupport';

import { accountLabels } from '../lib/accountLabels';

function NlpEvidence({ review }) {
  const model = review.model_analysis;
  const normalized = model?.normalization?.text;
  const comparable = text => String(text || '').normalize('NFC').toLocaleLowerCase('vi-VN').replace(/[^\p{L}\p{N}]/gu, '');
  const meaning = normalized && comparable(normalized) !== comparable(review.text) ? normalized : null;
  const score = model?.status === 'analyzed' && Number.isFinite(model.score) ? model.score : null;
  return <>{meaning && <p className="inspect-muted"><strong>Hiểu là:</strong> {meaning}</p>}
    <p className="inspect-muted">{score == null ? 'Chưa có điểm NLP.' : <>Điểm nghi ngờ {model.task === 'review_spam' ? 'spam' : 'viết tự động'}: <strong>{(score * 10).toLocaleString('vi-VN', {minimumFractionDigits:2,maximumFractionDigits:2})}/10</strong> · {score >= .8 ? 'Cần xem kỹ' : score >= .5 ? 'Nên đọc thêm' : 'Ít dấu hiệu'}</>}</p></>;
}

function BuyerRating({ review }) {
  const rating = review.rating;
  if (!Number.isFinite(rating) || rating < 1 || rating > 5) return <span>Chưa chấm sao</span>;
  return <span>Người mua chấm: <strong>{rating}/5 sao</strong> · {rating >= 4 ? 'Hài lòng' : rating <= 2 ? 'Không hài lòng' : 'Bình thường'}</span>;
}

function findingLabel(review) {
  if (review.signals?.length && review.signals.every(signal => signal.code === 'duplicate_text')) return 'Nội dung bị lặp';
  return reviewGroupLabel(review.assessment_group);
}

function signalLabel(signal) {
  return ({duplicate_text: 'Bình luận này có nội dung giống các bình luận khác.',
    external_contact: 'Có thông tin quảng cáo hoặc liên hệ ngoài.',
    reused_media: 'Ảnh hoặc video xuất hiện ở nhiều bình luận.',
    repeated_author: 'Tài khoản này gửi nhiều bình luận.',
    vietnamese_spam_model: 'Nội dung cần xem kỹ trước khi tham khảo.',
    english_or_cg_model: 'Nội dung cần xem kỹ trước khi tham khảo.'})[signal.code] || signal.message;
}

export default function ReviewEvidence({ result, searchable = false, showAccounts = false }) {
  const [accountQuery,setAccountQuery] = useState('');
  const [reviewFilter, setReviewFilter] = useState('all');
  const [visibleReviewLimit, setVisibleReviewLimit] = useState(50);
  useEffect(() => setVisibleReviewLimit(50), [result, reviewFilter, accountQuery]);
  const users = accountLabels(result.reviews);
  const reviewNumbers = new Map((result.reviews || []).map((row, index) => [String(row.source_review_id ?? row.id), index + 1]));
  const reviewRows=(result.reviews||[]).filter(r=>!accountQuery.trim() || (users.get(String(r.author_id)) || '').toLowerCase().includes(accountQuery.trim().toLowerCase())).filter(r=>reviewFilter==='all'||(reviewFilter==='signals'?r.signals.length:reviewFilter==='missing_id'?!r.source_review_id:['low_signals','uncertain'].includes(reviewFilter)?r.assessment_group===reviewFilter:r.sentiment_assessment?.label===reviewFilter));
  return <section aria-label="Phân tích bình luận">
    <p className="inspect-muted">Đã kiểm tra {result.summary?.nlp_reviews ?? 0}/{result.reviews?.length ?? 0} bình luận.</p>
    {!!result.observations?.aspects?.length && <section className="inspect-evidence"><h3>Những điều được nhắc đến về sản phẩm</h3>{result.observations.aspects.map(group=><article key={group.aspect}><strong>{group.aspect}</strong><p>{group.mentions} nội dung nhắc đến chủ đề này.</p>{group.evidence.map(item=><blockquote key={item.review_id}>Bình luận {reviewNumbers.get(String(item.review_id)) ?? '—'}: {item.quote}</blockquote>)}</article>)}</section>}
    {!!result.reviews?.length && <div className="inspect-evidence"><h3>Bình luận và bằng chứng</h3>{showAccounts && searchable && <label className="inspect-account-search">Tìm ID / user đánh giá<input type="search" placeholder="Ví dụ: 001 hoặc user001" value={accountQuery} onChange={e=>setAccountQuery(e.target.value)}/></label>}<label>Lọc review <select value={reviewFilter} onChange={e=>setReviewFilter(e.target.value)}><option value="all">Tất cả</option><option value="signals">Có dấu hiệu</option><option value="low_signals">Không phát hiện dấu hiệu</option><option value="uncertain">Chưa đủ căn cứ</option><option value="positive">Đánh giá tốt</option><option value="neutral">Đánh giá bình thường</option><option value="negative">Đánh giá thấp</option></select></label>{reviewRows.slice(0,visibleReviewLimit).map((r, i) => <article key={r.id || i}><p><strong>{findingLabel(r)}</strong> · {sentimentLabel(r.sentiment_assessment?.label)}</p><div className="inspect-review-heading"><strong>Bình luận {i+1}</strong><BuyerRating review={r} /></div>{showAccounts && <p className="inspect-muted">ID tài khoản: <strong>{users.get(String(r.author_id))?.slice(4) || 'Chưa có ID'}</strong></p>}{showAccounts && users.has(String(r.author_id)) && <p className="inspect-muted">{users.get(String(r.author_id))}</p>}<p>Ngày đánh giá: {r.created_at??'không được cung cấp'}</p><p>{r.text || '(Review không có văn bản)'}</p>{r.signals.map((x, j) => <p className="inspect-signal" key={j}>• {signalLabel(x)}</p>)}<NlpEvidence review={r} showDetails={showAccounts} />{((r.display_images?.length ?? r.images?.length ?? 0) > 0 || r.videos?.length > 0) && <small>{r.display_images?.length ?? r.images?.length ?? 0} ảnh · {r.videos?.length || 0} video</small>}</article>)}{reviewRows.length>visibleReviewLimit&&<button className="btn btn-outline" onClick={()=>setVisibleReviewLimit(n=>n+50)}>Xem thêm 50 bình luận</button>}</div>}
    {result.media && <details><summary>Ảnh và video trong review</summary><p>{result.media.image_references} tham chiếu ảnh; {result.media.video_references} tham chiếu video; đã tải kiểm tra {result.media.images_inspected} ảnh.</p>{result.media.duplicate_groups.map((g, i) => <p key={i}>Dấu hiệu tái sử dụng ({g.method}): review {g.review_ids.map(id => reviewNumbers.get(String(id)) ?? '—').join(', ')}.</p>)}<p>{result.media.note}</p>{result.media.errors.map((e, i) => <p key={i}>{e.reason}</p>)}</details>}
  </section>;
}
