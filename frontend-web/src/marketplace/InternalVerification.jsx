import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../lib/api';
import { readProductReviews } from './marketApi';
import IntegratedAnalysis from './IntegratedAnalysis';
import './marketplace.css';
import './catalog-additions.css';
import './review-audit.css';

export default function InternalVerification({productId}) {
  const [data,setData] = useState(null), [error,setError] = useState('');
  useEffect(()=>{
    let active=true;setData(null);setError('');
    Promise.all([api.get('/api/marketplace/catalog'),readProductReviews(productId)]).then(([catalog,reviews])=>{
      const product=catalog.products.find(row=>row.id===productId);
      if (!product) throw new Error('Không tìm thấy sản phẩm được công bố.');
      if(active)setData({product,reviews});
    }).catch(failure=>{if(active)setError(failure.message);});
    return()=>{active=false;};
  },[productId]);
  useEffect(()=>{if(data)document.getElementById('internal-verification')?.scrollIntoView({behavior:'smooth',block:'start'});},[data]);
  return <section id="internal-verification" className="mk mk-internal-verification" aria-live="polite"><div className="mk-section-heading"><div><h2>Xác minh đánh giá sản phẩm</h2><p>Đọc toàn bộ bình luận nội bộ đã duyệt của sản phẩm.</p></div><Link to={'/marketplace/products/'+productId}>Xem sản phẩm →</Link></div>
    {error?<p role="alert" className="mk-error">{error}</p>:!data?<p role="status">Đang đọc bình luận và tổng hợp phân tích…</p>:<IntegratedAnalysis key={productId} product={data.product} reviews={data.reviews} autoStart/>}
  </section>;
}
