import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Store, ShieldAlert, ArrowRight } from 'lucide-react';
import { api } from '../lib/api';
import { verificationLink } from '../marketplace/reviewLinks';

export function ShopReviewOverview({ data }) {
  return <section className={`verify-shop${data.warning ? ' has-warning' : ''}`} aria-label="Đánh giá shop">
    <div className="verify-shop-heading"><Store size={24} aria-hidden="true" /><div><span>ĐÁNH GIÁ SHOP</span><h3>{data.shop.name}</h3></div><Link to={`/marketplace/shops/${data.shop.id}`}>Xem shop <ArrowRight size={15} /></Link></div>
    {data.warning && <p className="verify-shop-warning" role="status"><ShieldAlert size={19} /> Cảnh báo: shop có nhiều sản phẩm cần xem kỹ.</p>}
    <div className="verify-shop-stats">
      <div><span>Sản phẩm cần xem kỹ</span><strong>{data.risky_products} / {data.total_products}</strong></div>
      <div><span>Tỷ lệ trên toàn shop</span><strong>{data.risky_percentage == null ? 'Chưa có dữ liệu' : `${data.risky_percentage.toLocaleString('vi-VN')}%`}</strong></div>
      <div><span>Sản phẩm sao thấp (&lt;3/5)</span><strong>{data.low_rated_products}</strong></div>
    </div>
    <p className="verify-shop-note">Tính trên toàn bộ {data.total_products} sản phẩm đang bán; {data.products_with_reviews} sản phẩm có bình luận. Cảnh báo từ {data.policy.warning_at_percent}%.</p>
    <p className="verify-shop-note">Tổng hợp từ số sao và dấu hiệu trong bình luận đã duyệt. Sản phẩm chưa có bình luận chưa được kết luận tốt hay xấu.</p>
    <h4>Sản phẩm cần xem kỹ ({data.risky_items.length})</h4>
    {data.risky_items.length ? <div className="verify-shop-products">{data.risky_items.map(product => <Link key={product.id} to={verificationLink(product.id)}>
      <span><strong>{product.name}</strong><small>{product.reasons.join(' ')}</small></span>
      <span className="verify-shop-stars">{product.average_stars == null ? 'Chưa có sao' : `${product.average_stars.toLocaleString('vi-VN')}/5 sao`}<small>{product.rated_reviews} đánh giá</small></span><ArrowRight size={18} />
    </Link>)}</div> : <p>Chưa ghi nhận sản phẩm cần cảnh báo theo dữ liệu hiện có.</p>}
    {data.low_rated_items.length > 0 && <details><summary>Sản phẩm có sao thấp (dưới {data.policy.low_rating_below}/5)</summary>{data.low_rated_items.map(product => <p key={product.id}><Link to={verificationLink(product.id)}>{product.name} · {product.average_stars.toLocaleString('vi-VN')}/5 sao</Link></p>)}</details>}
  </section>;
}

export default function ShopReviewAssessment({ shopId }) {
  const [data, setData] = useState(null), [error, setError] = useState('');
  useEffect(() => {
    let active = true; setData(null); setError('');
    api.get(`/api/marketplace/shops/${encodeURIComponent(shopId)}/assessment`).then(value => { if (active) setData(value); })
      .catch(failure => { if (active) setError(failure.message); });
    return () => { active = false; };
  }, [shopId]);
  return error ? <p role="alert">Chưa tổng hợp được đánh giá shop: {error}</p> : data ? <ShopReviewOverview data={data} /> : <p role="status">Đang tổng hợp đánh giá shop…</p>;
}
