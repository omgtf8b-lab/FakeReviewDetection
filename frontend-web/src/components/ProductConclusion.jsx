import React from 'react';
import { ShieldCheck, ShieldAlert, SearchCheck, Info, PackageCheck, MessageSquareText, RotateCcw } from 'lucide-react';
import { purchaseSupportView } from '../lib/purchaseSupport';
import ReviewSummary from './ReviewSummary';

const content = {
  CONSIDER: { title: 'Có thể cân nhắc mua', label: 'TÍN HIỆU TÍCH CỰC', Icon: ShieldCheck,
    description: 'Đánh giá nhìn chung tích cực. Bạn có thể cân nhắc sản phẩm này.' },
  CAUTION: { title: 'Nên cẩn trọng trước khi mua', label: 'CẦN XEM KỸ',
    Icon: ShieldAlert, description: 'Có dấu hiệu bất thường trong đánh giá. Hãy xem kỹ bình luận trước khi mua.' },
  REVIEW_MORE: { title: 'Nên xem thêm đánh giá', label: 'CẦN THÊM THÔNG TIN',
    Icon: SearchCheck, description: 'Đánh giá còn trái chiều. Nên đọc thêm trước khi quyết định.' },
  INSUFFICIENT_EVIDENCE: { title: 'Chưa đủ cơ sở để khuyên mua', label: 'CHƯA ĐỦ THÔNG TIN',
    Icon: Info, description: 'Chưa đủ bình luận để đưa ra gợi ý mua hàng.' },
};

export default function ProductConclusion({ result }) {
  const support = purchaseSupportView(result);
  const status = support.score == null ? 'INSUFFICIENT_EVIDENCE' : support.status;
  const view = content[status] || content.INSUFFICIENT_EVIDENCE;
  const Icon = view.Icon;
  const repeated = result?.product_conclusion?.risk_factors?.some(item => item.code === 'duplicate_text');
  return <section className={`buying-advice advice-${status.toLowerCase()}`} aria-label="Gợi ý mua hàng">
    <div className="advice-heading"><span className="advice-icon"><Icon size={28} aria-hidden="true" /></span><div><span className="advice-label">{view.label}</span><h3>{view.title}</h3></div></div>
    <p className="advice-description">{view.description}</p>
    {status === 'CAUTION' && repeated && <p className="advice-reason"><MessageSquareText size={18} aria-hidden="true" /> Nhiều bình luận có nội dung lặp lại, nên số sao cao chưa đủ làm căn cứ mua hàng.</p>}
    <ReviewSummary result={result} />
    <div className="advice-checklist"><span><PackageCheck size={18} /> Đối chiếu nhu cầu sử dụng</span><span><RotateCcw size={18} /> Xem bảo hành và đổi trả</span></div>
    <p className="advice-note">Gợi ý từ các đánh giá hiện có, không bảo đảm chất lượng sản phẩm.{support.data_kind === 'synthetic' ? ' Nguồn: danh mục tổng hợp nội bộ.' : ''}</p>
  </section>;
}
