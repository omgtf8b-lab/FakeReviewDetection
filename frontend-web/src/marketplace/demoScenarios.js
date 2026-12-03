import { summarizeReviews } from '../lib/reviewSummary.js';
import { cautionProductCount } from './reviewFixtures.js';
// Presentation fixtures only. Never used by the API, model, export or history.
export function scenarioForProduct(product) {
  if (product?.data_kind !== 'synthetic') return null;
  const match = /^(home|fashion|beauty|cooling)-([1-7])-p([1-9]|1\d|2[0-5])$/.exec(product.id || '');
  if (!match || product.shopId !== `${match[1]}-${match[2]}`) return null;
  return Number(match[3]) <= 25-cautionProductCount(product.shopId) ? 'favorable' : 'caution';
}

export function demoScenarioResult(product, reviews) {
  const scenario = scenarioForProduct(product);
  if (!scenario) return null;
  const rows = reviews.filter(row => row.productId === product.id && row.data_kind === 'synthetic' && row.status === 'approved');
  if (!rows.length) return null;
  const eligible = rows.filter(row => row.content?.trim() && Number.isFinite(row.rating) && row.rating >= 1 && row.rating <= 5);
  const positive = eligible.filter(row => row.rating >= 4).length;
  // Explicit fixture assumptions: text and account identities are not inferred.
  const productNumber = Number(product.id.split('-p')[1]);
  const shopNumber = Number(product.shopId.split('-').at(-1));
  const targetPercent = scenario === 'favorable' ? 20 + (productNumber + shopNumber) % 10 : 35 + (productNumber + shopNumber) % 6;
  const assumedFlagged = Math.min(Math.floor(rows.length * .4), Math.max(Math.ceil(rows.length * .2), Math.round(rows.length * targetPercent / 100)));
  const indices = rows.map((_,index) => index);
  const positiveIndices = indices.filter(index => Number.isFinite(rows[index].rating) && rows[index].rating >= 4 && rows[index].rating <= 5 && rows[index].content?.trim());
  const positiveSet = new Set(positiveIndices);
  const otherIndices = indices.filter(index => !positiveSet.has(index));
  const priority = scenario === 'favorable' ? [...otherIndices, ...positiveIndices] : [...positiveIndices, ...otherIndices];
  const flaggedSet = new Set(priority.slice(0, assumedFlagged));
  const numerator = positiveIndices.filter(index => !flaggedSet.has(index)).length;
  const denominator = eligible.length;
  const score = denominator >= 30 && denominator / rows.length >= .5 ? Math.round(10000 * numerator / denominator) / 100 : null;
  const percent = Math.round(10000 * assumedFlagged / rows.length) / 100;
  const status = score == null ? 'INSUFFICIENT_EVIDENCE' : score < 40 || percent >= 40 ? 'CAUTION' : score >= 60 ? 'CONSIDER' : 'REVIEW_MORE';
  let warningReview = 0, regularReview = 0;
  const sector = ['home','fashion','beauty','cooling'].indexOf(product.id.split('-')[0]);
  const slot = (shopNumber <= 5 ? sector * 125 + (shopNumber - 1) * 25 : 500 + sector * 50 + (shopNumber - 6) * 25) + productNumber - 1;
  const warningAccounts = new Map();
  const scenarioRows = rows.map((row,index) => {
    const flagged = flaggedSet.has(index);
    const sequence = flagged ? Math.floor(warningReview++ / 5) + 1 : ++regularReview;
    const authorId = flagged ? `demo-cluster-${String((slot + sequence - 1) % 28 + 1).padStart(3,'0')}` : `demo-${product.id}-user-${String(sequence).padStart(4,'0')}`;
    if (flagged) warningAccounts.set(authorId, (warningAccounts.get(authorId) || 0) + 1);
    return { id:row.id, source_review_id:row.id, text:row.content, rating:row.rating, created_at:row.date,
      author_id:authorId, author_id_basis:'synthetic_scenario', original_user_id:row.userId ?? null,
      assessment_group:flagged ? 'suspected_spam' : 'low_signals',
      assessment:flagged ? 'needs_review' : 'no_obvious_signals',
      sentiment_assessment:{label:row.rating >= 4 ? 'positive' : row.rating <= 2 ? 'negative' : 'neutral',method:'source_rating_not_NLP'},
      signals:flagged ? [{code:'explicit_scenario_assumption',message:'Nhóm cảnh báo trong tình huống minh họa; chưa phải kết quả phát hiện AI.'}] : [],
      images:[],videos:[],data_kind:'synthetic' };
  });
  return {
    presentation_only: true, scenario, product: { name: product.name },
    source: 'explicit_ui_scenario', data_kind: 'synthetic',
    purchase_support: { data_kind: 'synthetic', status, score,
      numerator_positive_low_signal: numerator, denominator_joint_eligible: denominator,
      selected_reviews: rows.length },
    assumed_signals: { flagged_reviews: assumedFlagged, percent },
    review_summary: summarizeReviews(scenarioRows),
    reviews: scenarioRows,
    warning_accounts: [...warningAccounts].map(([user_id,count]) => ({user_id,reviews:count})),
    positive_rating_reviews: positive,
    note: 'Phân nhóm và ID tài khoản demo được sinh riêng cho tình huống minh họa; giữ nguyên văn bản, sao và ID bình luận gốc. Không phải kết quả AI hoặc tài khoản thật.',
  };
}
