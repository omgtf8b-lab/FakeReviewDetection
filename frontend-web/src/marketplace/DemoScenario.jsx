import React, { useState } from 'react';
import ProductConclusion from '../components/ProductConclusion';
import ReviewEvidence from '../components/ReviewEvidence';
import { demoScenarioResult, scenarioForProduct } from './demoScenarios';

export default function DemoScenario({ product, reviews }) {
  const [idLimit, setIdLimit] = useState(10);
  const result = demoScenarioResult(product, reviews);
  if (!scenarioForProduct(product)) return <p role="status">Chế độ minh họa chỉ áp dụng cho sản phẩm tổng hợp trong danh mục ban đầu.</p>;
  if (!result) return <p role="status">Đang chờ bình luận tổng hợp của sản phẩm. Hãy chọn nguồn Nội bộ nếu đang xem nguồn khác.</p>;
  return <div className="mk-scenario-preview">
    <div className="mk-scenario-label"><strong>Kết quả minh họa</strong><p>Phân nhóm và ID tài khoản được tạo cho demo, không phải dự đoán AI hoặc tài khoản thật.</p></div>
    <h4>{product.name}</h4>
    <ProductConclusion result={result} />
    <section className="mk-warning-accounts" aria-label="ID thuộc nhóm cảnh báo">
      <h4>ID có dấu hiệu cần kiểm tra</h4>
      <p><strong>{result.warning_accounts.length}</strong> / {result.review_summary.uniqueIds} ID minh họa thuộc nhóm cảnh báo. Các ID còn lại chưa ghi nhận dấu hiệu spam trong tình huống này.</p>
      <div className="mk-warning-id-list">{result.warning_accounts.slice(0,idLimit).map(account => <div key={account.user_id}><code>{account.user_id}</code><span>{account.reviews} bình luận trong nhóm cảnh báo</span></div>)}</div>
      {result.warning_accounts.length > idLimit && <button type="button" className="mk-button mk-button-outline" onClick={() => setIdLimit(limit => limit + 10)}>Xem thêm ID cảnh báo</button>}
    </section>
    <ReviewEvidence result={result} />
  </div>;
}
