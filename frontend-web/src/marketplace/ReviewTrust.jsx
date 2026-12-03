import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, ShieldCheck } from 'lucide-react';
import { demoScenarioResult } from './demoScenarios';
import { verificationLink } from './reviewLinks';

export default function ReviewTrust({product, reviews}) {
  const result = demoScenarioResult(product,reviews);
  const total = result?.reviews.length ?? reviews.length;
  const flagged = result?.assumed_signals.flagged_reviews;
  const low = flagged == null ? null : Math.round(1000*(total-flagged)/total)/10;
  return <Link className="mk-trust-card" to={verificationLink(product.id)} aria-label="Xem biểu đồ và xác minh đánh giá sản phẩm">
    <div className="mk-trust-ring" style={{'--trust':`${low ?? 0}%`}}><div><strong>{low==null?'—':`${low}%`}</strong><small>ít dấu hiệu</small></div></div>
    <div className="mk-trust-copy"><span className="mk-eyebrow"><ShieldCheck size={15}/> ĐỘ TIN CẬY ĐÁNH GIÁ</span><h3>Xem rõ hơn trước khi mua</h3><p>{flagged==null ? `${total} đánh giá · mở phân tích để xem kết quả` : `${flagged.toLocaleString('vi-VN')} / ${total.toLocaleString('vi-VN')} bình luận cần kiểm tra`}</p><span className="mk-trust-action">Xác minh đánh giá <ArrowUpRight size={17}/></span>{result && <small>Biểu đồ minh họa từ danh mục demo</small>}</div>
  </Link>;
}
