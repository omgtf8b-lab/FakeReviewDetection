import test from 'node:test';
import assert from 'node:assert/strict';
import { productBrowserUrl } from '../src/lib/productBrowserUrl.js';

test('fallback opens only the intended allowlisted product host',()=>{
  assert.equal(productBrowserUrl('https://shopee.vn/product/1/2'),'https://shopee.vn/product/1/2');
  assert.equal(productBrowserUrl('https://shopee.vn.evil.test/product/1/2'),null);
  assert.equal(productBrowserUrl('javascript:alert(1)'),null);
  assert.equal(productBrowserUrl('https://name:secret@shopee.vn/product/1/2'),null);
  assert.equal(productBrowserUrl('http://127.0.0.1/private'),null);
});
