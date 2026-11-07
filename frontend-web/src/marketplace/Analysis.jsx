import React from 'react';
import { ArrowRight, ChartNoAxesColumn, MessageSquareText, ShieldCheck } from 'lucide-react';
import { Link, useSearchParams } from 'react-router-dom';
import { sources } from './demo';
import { PageHeading } from './MarketplaceUi';

export default function Analysis({ data }) {
  const [params, setParams] = useSearchParams();
  const requestedProduct = params.get('product');
  const selected = data.products.find(item => item.id === requestedProduct) ?? data.products[0];
  const source = Object.hasOwn(sources, params.get('source')) ? params.get('source') : 'internal_demo';
  const saved = data.reviews.filter(review => review.productId === selected?.id && review.source === source).length;
  return <><PageHeading eyebrow="QUẢN TRỊ / PHÂN TÍCH" title="Phân tích đánh giá" detail="Chọn sản phẩm và nguồn để xem phạm vi dữ liệu trước khi phân tích." />
    <div className="mk-panel mk-analysis-controls"><label>Sản phẩm<select value={selected?.id ?? ''} onChange={event => setParams({ product: event.target.value, source }, { replace: true })}>
      {!selected && <option value="">Chưa có sản phẩm</option>}{data.products.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
    </select></label><label>Nguồn bình luận<select value={source} onChange={event => setParams({ ...(selected && { product: selected.id }), source: event.target.value }, { replace: true })}>
      {Object.entries(sources).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label></div>
    <div className="mk-metric-grid mk-analysis-metrics">
      <div className="mk-panel mk-metric"><MessageSquareText size={20} /><span>Bình luận đã lưu</span><strong>{saved}</strong></div>
      <div className="mk-panel mk-metric"><ChartNoAxesColumn size={20} /><span>Bình luận đã phân tích</span><strong>0</strong></div>
    </div>
    <div className="mk-panel mk-analysis-state"><ShieldCheck size={29} /><h2>Chưa đủ dữ liệu</h2>
      <p>Chưa có kết quả phân tích. Số bình luận đã lưu được thống kê theo nguồn.</p>
      <div className="mk-analysis-note"><strong>Phạm vi phân tích dự kiến</strong><p>Mặc định tối đa 1.000 bình luận đủ điều kiện. Chế độ toàn bộ sử dụng các bình luận đủ điều kiện trong giới hạn kỹ thuật.</p></div>
      <Link className="mk-button" to="/review-check">Mở công cụ kiểm tra đánh giá <ArrowRight size={16} /></Link>
      <small>Công cụ kiểm tra đánh giá yêu cầu đăng nhập.</small>
    </div>
  </>;
}
