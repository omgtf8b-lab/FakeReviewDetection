import React from 'react';
import { ShieldCheck, ShieldAlert, SearchCheck, Info, PackageCheck, MessageSquareText, RotateCcw } from 'lucide-react';
import { purchaseSupportView } from '../lib/purchaseSupport';
import ReviewSummary from './ReviewSummary';

const content = {
  CONSIDER: { title: 'Có thể cân nhắc mua', label: 'TÍN HIỆU TÍCH CỰC', Icon: ShieldCheck,
    description: 'Các đánh giá hiện có mang lại tín hiệu tích cực và đáp ứng tiêu chí tham khảo. Hãy đối chiếu thêm nhu cầu, giá và chính sách của cửa hàng.' },
  CAUTION: { title: 'Nên cẩn trọng trước khi mua', label: 'CẦN XEM KỸ',
    Icon: ShieldAlert, description: 'Các đánh giá hiện tại có dấu hiệu cần kiểm tra. Bạn nên đọc kỹ phản hồi thực tế và chính sách đổi trả trước khi quyết định.' },
  REVIEW_MORE: { title: 'Nên xem thêm đánh giá', label: 'CẦN THÊM THÔNG TIN',
    Icon: SearchCheck, description: 'Các phản hồi chưa đủ nhất quán để gợi ý mua. Hãy xem thêm trải nghiệm sử dụng và so sánh với sản phẩm tương tự.' },
  INSUFFICIENT_EVIDENCE: { title: 'Chưa đủ cơ sở để khuyên mua', label: 'CHƯA ĐỦ THÔNG TIN',
    Icon: Info, description: 'Hiện chưa có đủ đánh giá phù hợp để đưa ra gợi ý mua hàng. Bạn nên tìm thêm phản hồi trước khi quyết định.' },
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
