import React, { useState } from 'react';

export function Pagination({ total, page, pageSize = 24, onChange }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  const current = Math.min(page, pages);
  return <nav className="mk-pagination" aria-label="Phân trang">
    <button className="mk-button mk-button-outline" disabled={current <= 1} onClick={() => onChange(current - 1)}>Trang trước</button>
    <span>Trang {current.toLocaleString('vi-VN')} / {pages.toLocaleString('vi-VN')} · {total.toLocaleString('vi-VN')} mục</span>
    <button className="mk-button mk-button-outline" disabled={current >= pages} onClick={() => onChange(current + 1)}>Trang sau</button>
  </nav>;
}

export function usePagination(items, pageSize = 24) {
  const [page, setPage] = useState(1);
  const current = Math.min(page, Math.max(1, Math.ceil(items.length / pageSize)));
  return { page: current, setPage, pageSize, items: items.slice((current - 1) * pageSize, current * pageSize) };
}
