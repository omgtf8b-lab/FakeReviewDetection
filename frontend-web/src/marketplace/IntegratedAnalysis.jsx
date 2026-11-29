import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api } from '../lib/api';
import { useAuth } from '../contexts/AuthContext';
import { InspectionResult } from '../pages/ProductInspector';
import DemoScenario from './DemoScenario';
import { scenarioForProduct } from './demoScenarios';

export default function IntegratedAnalysis({ product, reviews = [] }) {
  const { isAuthenticated } = useAuth();
  const [params, setParams] = useSearchParams();
  const demoProduct = !!scenarioForProduct(product);
  useEffect(() => {
    if (demoProduct && params.get('preview') === '0') {
      const next = new URLSearchParams(params);
      next.set('preview', '1');
      setParams(next, { replace: true });
    }
  }, [demoProduct, params, setParams]);
  const [kind, setKind] = useState('all');
  const [job, setJob] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!job || !['queued', 'running'].includes(job.status)) return;
    let active = true;
    const timer = setInterval(() => {
      api.get('/api/product-links/' + job.id).then(value => {
        if (active) setJob(value);
      }).catch(failure => { if (active) setError(failure.message); });
    }, 1500);
    return () => { active = false; clearInterval(timer); };
  }, [job?.id, job?.status]);
  async function start() {
    setBusy(true);
    setError('');
    try {
      setJob(await api.post('/api/marketplace/analyses', {
        product_id: product.id, analysis_mode: 'all', data_kind: kind,
      }));
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }
  async function replay(snapshotId) {
    try { setJob(await api.post('/api/product-links/snapshots/' + snapshotId + '/analyze')); }
    catch (failure) { setError(failure.message); }
  }
  const pending = busy || ['queued', 'running'].includes(job?.status);
  return <section className="mk-panel mk-reader-controls">
    <h3>Phân tích và kết luận về sản phẩm</h3>
    {demoProduct ? <DemoScenario product={product} reviews={reviews} /> : <>
    <label>Nguồn nội dung<select value={kind} disabled={pending} onChange={event => { setKind(event.target.value); setJob(null); setError(''); }}>
      <option value="all">Toàn bộ bình luận nội bộ đã duyệt</option>
      <option value="synthetic">Bình luận từ danh mục nội bộ</option>
      <option value="user_supplied_unverified">Bình luận do người dùng gửi</option>
    </select></label>
    <p>Xem gợi ý mua hàng từ toàn bộ đánh giá đã duyệt của sản phẩm.</p>
    {isAuthenticated ? <button className="mk-button" disabled={pending} onClick={start}>{pending ? 'Đang phân tích và tổng hợp kết luận…' : 'Phân tích và kết luận sản phẩm'}</button>
      : <Link className="mk-button" to="/login" state={{ from: { pathname: window.location.pathname + window.location.search } }}>Đăng nhập để phân tích</Link>}
    {job && <p className="inspect-muted">{job.status === 'completed' ? 'Đã hoàn tất phân tích đánh giá.' : job.status === 'failed' ? 'Chưa hoàn tất phân tích. Vui lòng thử lại.' : 'Đang tổng hợp gợi ý mua hàng…'}</p>}
    {error && <p className="mk-error" role="alert">{error}</p>}
    <InspectionResult job={job} onReplay={replay} />
    <Link className="mk-text-link" to="/history">Lịch sử phân tích và snapshot</Link>
    </>}
  </section>;
}
