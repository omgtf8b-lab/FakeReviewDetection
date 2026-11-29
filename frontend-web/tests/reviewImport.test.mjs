import test from 'node:test';
import assert from 'node:assert/strict';
import { reviewImportPayload } from '../src/lib/reviewImport.js';

test('saved snapshot can be imported without claiming a fresh collection', () => {
  const payload=reviewImportPayload({dataset:{url:'https://shopee.vn/product/1/2',source:'live',
    reviews:[{id:'local-1',source_review_id:null,text:'Nội dung',platform:'shopee',identity_method:'content_fingerprint'}]}});
  assert.equal(payload.input_method,'file');
  assert.equal(payload.reviews[0].source_review_id,null);
  assert.equal(payload.reviews[0].identity_method,undefined);
});

test('reader capture timestamp and original ID are retained', () => {
  const payload=reviewImportPayload({url:'https://shopee.vn/product/1/2',collector:'fake-review-reader-v1',
    captured_at:'2026-10-23T00:00:00Z',reviews:[{id:'12',source_review_id:'12',text:'Đẹp'}]});
  assert.equal(payload.input_method,'browser');
  assert.equal(payload.captured_at,'2026-10-23T00:00:00Z');
  assert.equal(payload.reviews[0].source_review_id,'12');
});

test('a URL alone and malformed review records are rejected', () => {
  assert.throws(()=>reviewImportPayload({url:'https://shopee.vn/product/1/2'}));
  assert.throws(()=>reviewImportPayload({url:'https://shopee.vn/product/1/2',reviews:[null]}));
});

for (const count of [100, 1000, 2000]) {
  test(`SYNTHETIC import retains ${count} records and missing original IDs`, () => {
    const payload=reviewImportPayload({url:'https://www.lazada.vn/products/pdp-i123.html',reported_total:count,
      reviews:Array.from({length:count},(_,i)=>({id:`local-${i}`,source_review_id:null,text:`SYNTHETIC ${i}`}))});
    assert.equal(payload.reviews.length,count);
    assert.equal(payload.reported_total,count);
    assert.ok(payload.reviews.every(r=>r.source_review_id===null));
  });
}
test('import resource bound rejects more than 20000 records', () => {
  assert.throws(()=>reviewImportPayload({url:'https://shopee.vn/product/1/2',reviews:Array(20001).fill({text:'SYNTHETIC'})}));
});