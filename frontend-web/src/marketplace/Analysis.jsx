import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { sources } from './marketConfig';
import { readProductReviews } from './marketApi';
import { PageHeading } from './MarketplaceUi';
import ReviewReader from './ReviewReader';
import { scenarioForProduct } from './demoScenarios';

export default function Analysis({ data }) {
  const [params, setParams] = useSearchParams();
  const selected = data.products.find(item => item.id === params.get('product')) ?? data.products[0];
  const demoProduct = !!scenarioForProduct(selected);
  const source = demoProduct ? 'internal_demo' : Object.hasOwn(sources, params.get('source')) ? params.get('source') : 'internal_demo';
  const [reviews, setReviews] = useState([]);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    setReviews([]);
    if (selected) readProductReviews(selected.id, source).then(rows => { if (active) setReviews(rows); }).catch(failure => { if (active) setError(failure.message); });
    return () => { active = false; };
  }, [selected?.id, source]);
  return <>
    <PageHeading eyebrow="QUẢN TRỊ / PHÂN TÍCH" title="Phân tích đánh giá" detail="Đọc bình luận đã lưu và kiểm tra bằng công cụ phân tích hiện có." />
    <div className="mk-panel mk-analysis-controls">
      <label>Sản phẩm<select value={selected?.id ?? ''} onChange={event => setParams({ product: event.target.value, source, ...(params.has('preview') && { preview: params.get('preview') }) }, { replace: true })}>
        {!selected && <option value="">Chưa có sản phẩm</option>}
        {data.products.map(item => <option key={item.id} value={item.id}>{item.name}{params.get('preview') === '1' && scenarioForProduct(item) ? (scenarioForProduct(item) === 'favorable' ? ' · Thuận lợi (minh họa)' : ' · Cẩn trọng (minh họa)') : ''}</option>)}
      </select></label>
      {!demoProduct && <label>Nguồn bình luận<select value={source} onChange={event => setParams({ ...(selected && { product: selected.id }), source: event.target.value, ...(params.has('preview') && { preview: params.get('preview') }) }, { replace: true })}>
        {Object.entries(sources).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select></label>}
    </div>
    {error && <p role="alert">{error}</p>}
    <ReviewReader key={(selected?.id ?? '') + source} product={selected} reviews={reviews} />
  </>;
}
