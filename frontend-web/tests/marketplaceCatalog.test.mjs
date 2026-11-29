import assert from 'node:assert/strict';
import test from 'node:test';
import { initialDemo, loadDemo, saveDemo, demoKey } from '../src/marketplace/demo.js';

test('catalog has five shops per sector, five bestsellers per shop and 80 percent review coverage', () => {
  assert.equal(initialDemo.shops.length, 20);
  assert.equal(initialDemo.products.length, 500);
  const counts = new Map();
  for (const review of initialDemo.reviews) {
    counts.set(review.productId, (counts.get(review.productId) || 0) + 1);
    assert.equal(review.source, 'internal_demo');
    assert.equal(review.data_kind, 'synthetic');
  }
  for (const category of ['Gia dụng', 'Thời trang', 'Làm đẹp', 'Điện lạnh']) {
    assert.equal(initialDemo.shops.filter(shop => shop.category === category).length, 5);
  }
  for (const shop of initialDemo.shops) {
    const products = initialDemo.products.filter(product => product.shopId === shop.id);
    assert.equal(products.length, 25);
    assert.equal(products.filter(product => product.bestseller).length, 5);
    for (const product of products) {
      assert.ok(product.bestseller ? product.sold > 2000 : product.sold >= 180 && product.sold <= 260);
      assert.equal(counts.get(product.id), product.sold * 8 / 10);
    }
  }
});

test('compact persistence restores review edits and removals without serializing the generated corpus', () => {
  const memory = new Map();
  const previous = globalThis.localStorage;
  globalThis.localStorage = { getItem: key => memory.get(key) ?? null, setItem: (key, value) => memory.set(key, value) };
  try {
    const changed = { ...initialDemo.reviews[1], content: 'Nội dung đã sửa', status: 'rejected' };
    saveDemo({ ...initialDemo, reviews: [changed, ...initialDemo.reviews.slice(2)] });
    const compact = JSON.parse(memory.get(demoKey));
    assert.equal(compact.reviews.length, 1);
    assert.equal(compact.deletedReviews.length, 1);
    assert.ok(memory.get(demoKey).length < 1000000);
    const restored = loadDemo();
    assert.equal(restored.reviews.length, initialDemo.reviews.length - 1);
    assert.equal(restored.reviews.find(review => review.id === changed.id).content, changed.content);
    assert.ok(!restored.reviews.some(review => review.id === initialDemo.reviews[0].id));
    saveDemo(restored);
    assert.equal(JSON.parse(memory.get(demoKey)).reviews.length, 1);
  } finally { globalThis.localStorage = previous; }
});

test('adding the catalog preserves older shops, product links and review content on repeated loads', () => {
  const previous = globalThis.localStorage;
  let stored = JSON.stringify({
    users: [{ id: 'legacy-user' }], shops: [{ id: 'legacy-shop' }],
    products: [{ id: 'legacy-product', shopId: 'legacy-shop' }],
    reviews: [{ id: 'legacy-review', productId: 'legacy-product', content: 'Nội dung cũ' }],
  });
  globalThis.localStorage = { getItem: () => stored, setItem: (key, value) => { stored = value; } };
  try {
    const migrated = loadDemo();
    assert.equal(migrated.shops.length, 21);
    assert.equal(migrated.products.length, 501);
    assert.equal(migrated.reviews[0].content, 'Nội dung cũ');
    saveDemo(migrated);
    const again = loadDemo();
    assert.equal(again.products.length, 501);
    assert.equal(again.reviews.length, migrated.reviews.length);
  } finally { globalThis.localStorage = previous; }
});
