import React, { useEffect, useState } from 'react';
import { Search, ArrowRight } from 'lucide-react';
import { api } from '../lib/api';

export const searchKey = value => String(value || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase().trim();

export default function VerificationProductSearch({ onSelect, disabled = false }) {
  const [catalog, setCatalog] = useState(null), [query, setQuery] = useState(''), [open, setOpen] = useState(false), [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    api.get('/api/marketplace/catalog').then(value => { if (active) setCatalog(value); })
      .catch(failure => { if (active) setError(failure.message); });
    return () => { active = false; };
  }, []);
  const shops = new Map((catalog?.shops || []).map(shop => [shop.id, shop.name]));
  const needle = searchKey(query);
  const matches = needle.length < 2 ? [] : (catalog?.products || []).filter(product => searchKey(`${product.name} ${product.id} ${shops.get(product.shopId) || ''}`).includes(needle));
  return <section className="verify-product-search" aria-label="Tìm sản phẩm để xác minh">
    <label htmlFor="verification-product-search">Tìm sản phẩm trên sàn</label>
    <div className="verify-search-input"><Search size={18} aria-hidden="true" /><input id="verification-product-search" type="search" value={query} disabled={disabled}
      placeholder="Nhập tên sản phẩm hoặc tên shop…" onFocus={() => setOpen(true)} onChange={event => { setQuery(event.target.value); setOpen(true); }} /></div>
    {error && <p role="alert">{error}</p>}
    {open && needle.length >= 2 && <div className="verify-search-results" aria-live="polite">
      {!catalog ? <p>Đang tìm sản phẩm…</p> : !matches.length ? <p>Không tìm thấy sản phẩm phù hợp.</p> : <>
        {matches.slice(0, 8).map(product => <button type="button" key={product.id} onClick={() => { setQuery(product.name); setOpen(false); onSelect(product); }}>
          <span><strong>{product.name}</strong><small>{shops.get(product.shopId)} · {product.category}</small></span><ArrowRight size={18} aria-hidden="true" />
        </button>)}
        {matches.length > 8 && <p>Có {matches.length} sản phẩm phù hợp. Nhập thêm từ khóa để thu hẹp kết quả.</p>}
      </>}
    </div>}
  </section>;
}
