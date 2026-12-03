import React, { useState } from 'react';
import ProductConclusion from '../components/ProductConclusion';
import ReviewEvidence from '../components/ReviewEvidence';
import { demoScenarioResult, scenarioForProduct } from './demoScenarios';
import { Link } from 'react-router-dom';
import { accountLabels } from '../lib/accountLabels';

export default function DemoScenario({ product, reviews, canSearch = false }) {
  const [idLimit, setIdLimit] = useState(10);
  const result = demoScenarioResult(product, reviews);
  if (!scenarioForProduct(product)) return <p role="status">Chế độ minh họa chỉ áp dụng cho sản phẩm tổng hợp trong danh mục ban đầu.</p>;
  if (!result) return <p role="status">Đang chờ bình luận tổng hợp của sản phẩm. Hãy chọn nguồn Nội bộ nếu đang xem nguồn khác.</p>;
  const users = accountLabels(result.reviews);
  return <div className="mk-scenario-preview">
    <div className="mk-scenario-label"><strong>Kết quả minh họa</strong><p>Phân nhóm và ID tài khoản được tạo cho demo, không phải dự đoán AI hoặc tài khoản thật.</p></div>
    <h4>{product.name}</h4>
    <ProductConclusion result={result} />
    {canSearch && <section className="mk-warning-accounts" aria-label="ID thuộc nhóm cảnh báo">
      <h4>ID có dấu hiệu cần kiểm tra</h4>
      <p><strong>{result.warning_accounts.length}</strong> / {result.review_summary.uniqueIds} ID minh họa thuộc nhóm cảnh báo. Các ID còn lại chưa ghi nhận dấu hiệu spam trong tình huống này.</p>
      <div className="mk-warning-id-list">{result.warning_accounts.slice(0,idLimit).map(account => <div key={account.user_id}><div><code>ID tài khoản: {users.get(String(account.user_id))?.slice(4) || 'Chưa có ID'}</code>{users.has(String(account.user_id)) && <div>{users.get(String(account.user_id))}</div>}</div><span>{account.reviews} bình luận trong nhóm cảnh báo</span>{canSearch && <Link className="mk-text-link" to={'/marketplace/admin/reviewers?mode=demo&account='+encodeURIComponent(account.user_id)}>Xem hoạt động qua các shop →</Link>}</div>)}</div>
      {result.warning_accounts.length > idLimit && <button type="button" className="mk-button mk-button-outline" onClick={() => setIdLimit(limit => limit + 10)}>Xem thêm ID cảnh báo</button>}
    </section>}
    <ReviewEvidence result={result} searchable={canSearch} showAccounts={canSearch} />
  </div>;
}
