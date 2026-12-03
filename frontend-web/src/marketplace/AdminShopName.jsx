import React, { useEffect, useState } from 'react';
import { Flag, LoaderCircle, RefreshCw } from 'lucide-react';
import { api } from '../lib/api';

// A fresh catalog after a management edit gets a fresh assessment cache.
const generations = new WeakMap();
const fallbackGeneration = {};
const queue = [];
let activeRequests = 0;
function pump() {
  while (activeRequests < 3 && queue.length) {
    const task = queue.shift();
    activeRequests += 1;
    api.get(`/api/marketplace/shops/${encodeURIComponent(task.shopId)}/assessment`)
      .then(task.resolve, task.reject).finally(() => { activeRequests -= 1; pump(); });
  }
}
function assessmentFor(shopId, generation) {
  const key = generation || fallbackGeneration;
  let cache = generations.get(key);
  if (!cache) { cache = new Map(); generations.set(key, cache); }
  if (!cache.has(shopId)) {
    const request = new Promise((resolve, reject) => { queue.push({ shopId, resolve, reject }); pump(); });
    cache.set(shopId, request);
    request.catch(() => cache.delete(shopId));
  }
  return cache.get(shopId);
}

export function AdminShopNameView({ shop, assessment, loading = false, error = false, onRetry }) {
  const warning = assessment?.warning === true;
  const description = warning ? `Cảnh báo: ${assessment.risky_products}/${assessment.total_products} sản phẩm cần xem kỹ (${assessment.risky_percentage.toLocaleString('vi-VN')}%).` : '';
  return <div className="mk-admin-shop-name">
    <strong>{shop.name}</strong>
    {warning && <span className="mk-admin-shop-flag" role="img" aria-label={`${shop.name} — ${description}`} title={description} tabIndex={0}>
      <Flag size={17} strokeWidth={1.8} fill="currentColor" aria-hidden="true" />
    </span>}
    {loading && <span className="mk-admin-shop-loading" role="status" aria-label={`Đang kiểm tra cảnh báo ${shop.name}`}><LoaderCircle size={15} aria-hidden="true" /></span>}
    {error && <button className="mk-admin-shop-retry" type="button" onClick={onRetry} aria-label={`Thử tải lại cảnh báo ${shop.name}`} title="Chưa tải được cảnh báo. Nhấn để thử lại."><RefreshCw size={14} /></button>}
    <small>{shop.email}</small>
  </div>;
}

export default function AdminShopName({ shop, generation }) {
  const [assessment, setAssessment] = useState(null), [loading, setLoading] = useState(true), [error, setError] = useState(false), [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    setAssessment(null); setError(false); setLoading(true);
    assessmentFor(shop.id, generation).then(value => { if (active) setAssessment(value); })
      .catch(() => { if (active) setError(true); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [shop.id, generation, retry]);
  return <AdminShopNameView shop={shop} assessment={assessment} loading={loading} error={error} onRetry={() => setRetry(value => value + 1)} />;
}
