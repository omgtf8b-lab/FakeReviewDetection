import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Flag, Search, ShieldAlert, Users, Store, MessageSquareText, ArrowRight } from 'lucide-react';
import { api } from '../lib/api';
import { useAuth } from '../contexts/AuthContext';
import { Empty, PageHeading, SearchField } from './MarketplaceUi';
import { Pagination } from './Pagination';
import { verificationLink } from './reviewLinks';

export default function ReviewerAudit() {
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const mode = user?.role === 'seller' ? 'live' : params.get('mode') === 'live' ? 'live' : 'demo';
  const query = params.get('q') || '', account = params.get('account') || '';
  const [page, setPage] = useState(1), [only, setOnly] = useState(false);
  const [result, setResult] = useState(null), [detail, setDetail] = useState(null), [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  function update(values) { setParams({ mode, ...values }); setPage(1); }
  useEffect(() => {
    let active = true;
    setLoading(true); setError(''); setDetail(null);
    const timer = setTimeout(async () => {
      try {
        const value = await api.get('/api/marketplace/reviewer-audit', { mode, q:query, page, page_size:28, suspicious_only:only });
        const selected = account ? await api.get('/api/marketplace/reviewer-audit', { mode, account_id:account }) : null;
        if (active) { setResult(value); setDetail(selected?.items?.[0] ?? null); }
      } catch (failure) { if (active) setError(failure.message); }
      finally { if (active) setLoading(false); }
    }, 200);
    return () => { active = false; clearTimeout(timer); };
  }, [mode, query, page, only, account]);
  useEffect(()=>{if(detail)document.getElementById('account-detail')?.scrollIntoView({behavior:'smooth',block:'start'});},[detail]);
  return <>
    <PageHeading eyebrow="QUẢN TRỊ / AN TOÀN ĐÁNH GIÁ" title="Tài khoản đáng ngờ" detail="Tra cứu người đánh giá và kiểm tra hoạt động qua nhiều cửa hàng." />
    <div className="mk-audit-metrics">
      {[[Users,'Tài khoản đã đọc',result?.summary.accounts], [Flag,'Tài khoản có cảnh báo',result?.summary.suspicious], [MessageSquareText,'Đánh giá liên quan',result?.summary.reviews]].map(([Icon,label,value]) => <div className="mk-panel" key={label}><Icon size={21}/><span>{label}</span><strong>{value?.toLocaleString('vi-VN') ?? '—'}</strong></div>)}
    </div>
    <div className="mk-panel mk-audit-tools">
      <SearchField label="Tìm ID hoặc user, ví dụ 001 / user001" query={query} setQuery={q=>update({q})}/>
      <select aria-label="Nguồn tài khoản" value={mode} onChange={e=>update({mode:e.target.value})}>
        {user?.role !== 'seller' && <option value="demo">Kịch bản demo · 28 tài khoản</option>}<option value="live">Tài khoản từ đánh giá thực tế</option>
      </select>
      <label><input type="checkbox" checked={only} onChange={e=>{setOnly(e.target.checked);setPage(1);}}/> Chỉ có cảnh báo</label>
    </div>
    <p className="mk-audit-note">{mode==='demo' ? 'Nhóm tài khoản minh họa dùng chung trên toàn sàn. Không phải tài khoản đăng nhập thật hoặc kết quả AI.' : 'Dữ liệu từ tài khoản gắn với bình luận nội bộ đã duyệt. Đánh giá ở nhiều shop riêng lẻ không bị coi là spam.'}</p>
    {result?.scope==='own_shops' && <p>Phạm vi: các cửa hàng được giao.</p>}
    {error && <p className="mk-error" role="alert">{error}</p>}
    {loading && <p role="status">Đang tra cứu tài khoản…</p>}
    {!loading && !error && result && <div className="mk-panel mk-table-scroll"><table><thead><tr><th>Tài khoản</th><th>Cửa hàng</th><th>Sản phẩm</th><th>Bình luận</th><th>Trạng thái</th><th>Chi tiết</th></tr></thead><tbody>
      {result.items.map(row=><tr key={row.identity_key}><td><strong>ID tài khoản: {row.id}</strong><small>{row.username}</small></td><td>{row.shop_count} shop</td><td>{row.product_count}</td><td>{row.reviews.toLocaleString('vi-VN')}</td><td><span className={row.status==='suspicious'?'mk-red-flag':'mk-ordinary'}>{row.status==='suspicious'?<Flag size={15} fill="currentColor"/>:<Users size={15}/>} {row.status==='suspicious'?'Đáng ngờ':'Chưa ghi nhận dấu hiệu'}</span></td><td><button className="mk-text-link" onClick={()=>update({q:query,account:row.identity_key})}>Xem hoạt động <ArrowRight size={15}/></button></td></tr>)}
    </tbody></table>{!result.total && <Empty title="Không tìm thấy tài khoản" detail="Thử tìm bằng ID số hoặc tên user, hoặc đổi nguồn tài khoản."/>}</div>}
    <Pagination total={result?.total || 0} page={page} pageSize={28} onChange={setPage}/>
    {detail && <section className="mk-panel mk-audit-detail" id="account-detail"><div className="mk-section-heading"><div><h2>ID tài khoản: {detail.id}</h2><p>{detail.username}</p></div><span className={detail.status==='suspicious'?'mk-red-flag':'mk-ordinary'}><Flag size={17}/> {detail.status==='suspicious'?'Cần kiểm tra':'Chưa ghi nhận dấu hiệu'}</span></div>
      <p>{detail.reviews} bình luận tại {detail.shop_count} shop, {detail.product_count} sản phẩm.{detail.average_stars!=null && ` Sao trung bình: ${detail.average_stars}/5.`}</p>
      {detail.reasons.map(reason=><p className="mk-audit-reason" key={reason}><ShieldAlert size={17}/>{reason}</p>)}
      <p className="mk-audit-note">Cờ đỏ là cảnh báo cần kiểm tra, chưa xác nhận tài khoản ảo. Không tự động khóa tài khoản.</p>
      <div className="mk-audit-products">{detail.products.map(product=><Link key={product.id} className="mk-audit-product" to={verificationLink(product.id)}><Store size={18}/><div><strong>{product.name}</strong><small>{product.shop_name} · {product.reviews} đánh giá</small></div><ArrowRight size={16}/></Link>)}</div>
      {!!detail.evidence?.length && <details><summary>Bình luận gắn với tài khoản ({detail.evidence.length})</summary>{detail.evidence.map(row=><article className="mk-audit-evidence" key={row.id}><strong>{row.product_name} · {row.rating}/5 sao</strong><p>{row.content}</p><small>{row.shop_name} · {row.date?.slice(0,10)}</small></article>)}</details>}
    </section>}
    <section className="mk-panel mk-audit-detail"><h3>Cách xác định cảnh báo</h3><p>Với dữ liệu thực tế: ít nhất 5 đánh giá tại ít nhất 3 shop, đồng thời có nội dung lặp từ 3 lần hoặc từ 5 đánh giá trong một ngày. Đây là quy tắc sàng lọc hành vi; không kết luận danh tính thật/ảo.</p></section>
  </>;
}
