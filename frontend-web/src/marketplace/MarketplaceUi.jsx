import React from 'react';
import { Package, Search } from 'lucide-react';
import { Link } from 'react-router-dom';
import { labels } from './marketConfig';

const base = '/marketplace';

export function PageHeading({ eyebrow, title, detail, action }) {
  return <div className="mk-page-heading"><div>
    <span className="mk-eyebrow">{eyebrow}</span><h1>{title}</h1><p>{detail}</p>
  </div>{action}</div>;
}

export function Empty({ title = 'Chưa có dữ liệu', detail, children }) {
  return <div className="mk-empty"><Package size={26} aria-hidden="true" /><strong>{title}</strong>{detail && <p>{detail}</p>}{children}</div>;
}

export const matches = (query, ...values) => values.join(' ').toLocaleLowerCase('vi').includes(query.trim().toLocaleLowerCase('vi'));

export function SearchField({ label, query, setQuery }) {
  return <label className="mk-search"><Search size={18} /><span className="mk-sr">{label}</span><input type="search" placeholder={label} value={query} onChange={event => setQuery(event.target.value)} /></label>;
}

export function Missing({ to = base }) {
  return <Empty title="Không tìm thấy nội dung" detail="Mục này có thể đã bị ẩn hoặc xóa."><Link className="mk-button mk-button-outline" to={to}>Quay lại danh sách</Link></Empty>;
}

export function Status({ value }) {
  return <span className="mk-status" data-status={value}>{labels[value] ?? value}</span>;
}
