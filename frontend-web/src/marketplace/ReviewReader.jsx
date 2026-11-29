import React, { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import IntegratedAnalysis from './IntegratedAnalysis';
import { Empty, SearchField, matches } from './MarketplaceUi';
import { Pagination, usePagination } from './Pagination';
import { sources } from './marketConfig';

export function reviewExport(product, reviews) {
  return {
    schema_version: 1, platform: 'frd_marketplace', product_id: product.id, product_name: product.name,
    shop_id: product.shopId, sources: [...new Set(reviews.map(review => review.source))],
    data_kind: reviews.every(review => review.data_kind === 'synthetic') ? 'synthetic' : 'user_supplied_unverified',
    captured_at: new Date().toISOString(), saved_review_count: reviews.length,
    reviews: reviews.map(review => ({
      id: review.id, text: review.content, author_id: review.userId || review.author,
      rating: review.rating, created_at: review.date, source: review.source,
      data_kind: review.data_kind || 'user_supplied_unverified', moderation_status: review.status,
    })),
  };
}

export default function ReviewReader({ product, reviews }) {
  const [query, setQuery] = useState('');
  const [rating, setRating] = useState('');
  const eligible = useMemo(() => reviews.filter(review => review.status === 'approved' && review.content.trim()), [reviews]);
  const filtered = eligible.filter(review => (!rating || review.rating === Number(rating)) && matches(query, review.author, review.content));
  const pager = usePagination(filtered, 20);
  function exportReviews() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(reviewExport(product, reviews), null, 2)], { type: 'application/json' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'marketplace-' + product.id + '-reviews.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  if (!product) return <Empty title="Chọn một sản phẩm để đọc bình luận" />;
  return <section className="mk-reader">
    <div className="mk-section-heading"><div><h2>Công cụ đọc bình luận</h2><p>{product.name} · {reviews.length.toLocaleString('vi-VN')} bình luận đã lưu</p></div>
      <button className="mk-button mk-button-outline" onClick={exportReviews}>Xuất bình luận JSON</button></div>
    <IntegratedAnalysis key={product.id} product={product} reviews={reviews} />
    <div className="mk-filter-bar">
      <SearchField label="Tìm trong bình luận" query={query} setQuery={value => { setQuery(value); pager.setPage(1); }} />
      <select aria-label="Lọc số sao" value={rating} onChange={event => { setRating(event.target.value); pager.setPage(1); }}>
        <option value="">Mọi mức sao</option>{[5, 4, 3, 2, 1].map(value => <option key={value} value={value}>{value} sao</option>)}
      </select>
    </div>
    <div className="mk-review-list">{pager.items.map(review => <article className="mk-panel mk-review" key={review.id}>
      <div className="mk-review-head"><strong>{review.author}</strong><small>{review.date}</small><span className="mk-source">{sources[review.source]}</span></div>
      <span className="mk-stars">{'★'.repeat(review.rating)}{'☆'.repeat(5 - review.rating)}</span><p>{review.content}</p>

    </article>)}</div>
    {!filtered.length && <Empty title="Không có bình luận phù hợp" />}
    <Pagination total={filtered.length} page={pager.page} pageSize={20} onChange={pager.setPage} />
    <div className="mk-panel mk-reader-controls"><h3>Đọc đánh giá từ sàn bên ngoài</h3>
      <p>Chrome Reader thu thập bình luận đã tải trên Shopee, Lazada và TikTok Shop.</p>
      <div className="mk-actions"><a className="mk-button mk-button-outline" href="/browser-reader.zip" download>Tải Chrome Reader</a>
        <a className="mk-text-link" href="/browser-reader-guide.html" target="_blank" rel="noreferrer">Hướng dẫn sử dụng</a>
        <Link className="mk-text-link" to="/review-check">Mở công cụ nhập bình luận từ sàn</Link></div>
    </div>
  </section>;
}
