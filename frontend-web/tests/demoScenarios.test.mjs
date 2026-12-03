import test from 'node:test';
import assert from 'node:assert/strict';
import { createMarketCatalog } from '../src/marketplace/catalogSeed.js';
import { demoScenarioResult, scenarioForProduct } from '../src/marketplace/demoScenarios.js';
import { cautionProductCount } from '../src/marketplace/reviewFixtures.js';

test('25 shops contain only five warning scenarios with varied product risk', () => {
  const data = createMarketCatalog();
  assert.equal(data.shops.length,25);
  assert.equal(data.shops.filter(shop=>cautionProductCount(shop.id)>=5).length,5);
  assert.equal(data.shops.filter(shop=>cautionProductCount(shop.id)<5).length,20);
  const reviews = new Map();
  for (const row of data.reviews) {
    if (!reviews.has(row.productId)) reviews.set(row.productId, []);
    reviews.get(row.productId).push(row);
  }
  for (const shop of data.shops) {
    const products = data.products.filter(product => product.shopId === shop.id);
    assert.equal(products.filter(product => scenarioForProduct(product) === 'favorable').length, 25-cautionProductCount(shop.id));
    assert.equal(products.filter(product => scenarioForProduct(product) === 'caution').length, cautionProductCount(shop.id));
    for (const product of products) {
      const result = demoScenarioResult(product, reviews.get(product.id));
      assert.equal(result.presentation_only, true);
      assert.equal(result.purchase_support.status, scenarioForProduct(product) === 'favorable' ? 'CONSIDER' : 'CAUTION');
      assert.equal(result.purchase_support.score,
        Math.round(10000 * result.purchase_support.numerator_positive_low_signal / result.purchase_support.denominator_joint_eligible) / 100);
      assert.ok(result.assumed_signals.percent >= 20 && result.assumed_signals.percent <= 40);
      assert.equal(result.review_summary.flaggedReviews, result.assumed_signals.flagged_reviews);
      assert.equal(result.reviews.filter(row => row.signals.length > 0).length, result.assumed_signals.flagged_reviews);
      assert.equal(result.warning_accounts.length, result.review_summary.flaggedIds);
      const warningIds = new Set(result.warning_accounts.map(account => account.user_id));
      assert.equal(result.warning_accounts.reduce((sum,account) => sum + account.reviews,0), result.assumed_signals.flagged_reviews);
      assert.ok(result.reviews.every(row => warningIds.has(row.author_id) === (row.signals.length > 0)));
      assert.ok(result.reviews.every(row => row.author_id.startsWith('demo-') && row.author_id_basis === 'synthetic_scenario'));
    }
  }
});

test('preview never changes text, stars, IDs or the real result and ignores user-submitted reviews', () => {
  const product = { id:'home-1-p1', shopId:'home-1', name:'Test', data_kind:'synthetic' };
  const rows = Array.from({length:40}, (_,i) => ({id:'review-'+i,productId:product.id,content:'Nội dung giữ nguyên',rating:5,
    data_kind:'synthetic',status:'approved',userId:null}));
  rows.push({id:'actual-review',productId:product.id,content:'Người dùng gửi',rating:1,data_kind:'user_supplied_unverified',status:'approved'});
  const before = JSON.stringify(rows);
  const realResult = Object.freeze({ purchase_support:Object.freeze({score:0,status:'CAUTION'}) });
  const result = demoScenarioResult(product, rows);
  assert.equal(result.purchase_support.status, 'CONSIDER');
  assert.equal(result.purchase_support.selected_reviews, 40);
  assert.equal(JSON.stringify(rows), before);
  assert.equal(realResult.purchase_support.score, 0);
  assert.equal(result.reviews[0].text, rows[0].content);
  assert.equal(result.reviews[0].id, rows[0].id);
});

test('real products, unknown products and empty data do not receive invented demo recommendations', () => {
  assert.equal(scenarioForProduct({id:'home-1-p1',shopId:'home-1',data_kind:'user_supplied_unverified'}),null);
  assert.equal(scenarioForProduct({id:'home-1-p26',shopId:'home-1',data_kind:'synthetic'}),null);
  assert.equal(demoScenarioResult({id:'home-1-p1',shopId:'home-1',data_kind:'synthetic'},[]),null);
});
