import test from 'node:test';
import assert from 'node:assert/strict';
import {mergeCaptures} from '../merge.mjs';
const base={url:'https://www.lazada.vn/products/pdp-i13326005147-s116386241186.html',platform:'lazada',collector:'fake-review-reader-v1'};
const page=(n,same=false)=>({...base,captured_at:`2026-10-29T00:0${n}:00Z`,reviews:Array.from({length:10},(_,i)=>({id:`visible-${n}-${i}`,source_review_id:null,text:same?'SYNTHETIC identical review':`SYNTHETIC page ${n} review ${i}`,rating:null,author_id:null,created_at:null,images:[],videos:[]}))});
test('SYNTHETIC three user-declared pages grow 10 -> 20 -> 30, rereads do not inflate',()=>{
 let value=mergeCaptures(null,page(1),{context:'view-1'});
 assert.equal(value.reviews.length,10);
 value=mergeCaptures(value,page(1),{context:'view-1'});assert.equal(value.reviews.length,10);
 assert.equal(value.collection_progress.latest_same_view_matches,10);
 value=mergeCaptures(value,page(2),{context:'view-2'});assert.equal(value.reviews.length,20);
 value=mergeCaptures(value,page(3),{context:'view-3'});assert.equal(value.reviews.length,30);
 assert.equal(value.collection_progress.latest_new_reviews,10);
 assert.equal(value.collection_progress.declared_views,3);
 assert.equal(new Set(value.reviews.map(r=>r.reader_record_key)).size,30);
 assert.ok(value.reviews.every(r=>r.source_review_id===null));
});
test('identical missing-ID reviews on different declared views remain distinct; same-view reread is stable',()=>{
 const first=mergeCaptures(null,page(1,true),{context:'view-1'});
 const second=mergeCaptures(first,page(2,true),{context:'view-2'});
 assert.equal(second.reviews.length,20);
 assert.equal(mergeCaptures(second,page(2,true),{context:'view-2'}).reviews.length,20);
});
test('unchanged context with identical unknown reviews cannot prove a new page and reports no_new_records',()=>{
 const first=mergeCaptures(null,page(1,true));
 const next=mergeCaptures(first,page(2,true));
 assert.equal(next.reviews.length,10);assert.equal(next.collection_progress.stop_reason,'no_new_records');
 assert.match(next.merge_warning,/do bạn khai báo/);
});
test('same product aliases do not reset a capture batch, different products do',()=>{
 const first=mergeCaptures(null,{...page(1),url:'https://www.lazada.vn/products/old-title-i13326005147.html'});
 const next=mergeCaptures(first,page(2),{context:'view-2'});assert.equal(next.reviews.length,20);assert.equal(next.reader_batch_id,first.reader_batch_id);
 const different=mergeCaptures(next,{...page(3),url:'https://www.lazada.vn/products/pdp-i999.html'});assert.equal(different.reviews.length,10);assert.notEqual(different.reader_batch_id,next.reader_batch_id);
});
test('batch cap reports unsaved rows rather than claiming every visible row was stored',()=>{
 const many={...page(1),reviews:Array.from({length:195},(_,i)=>({source_review_id:`source-${i}`,text:'SYNTHETIC'}))};
 const first=mergeCaptures(null,many);const next=mergeCaptures(first,page(2),{context:'view-2'});
 assert.equal(next.reviews.length,200);assert.equal(next.collection_progress.latest_new_reviews,5);
 assert.equal(next.collection_progress.unsaved_due_to_limit,5);assert.equal(next.collection_progress.stop_reason,'batch_limit');
});
test('real source IDs deduplicate globally even if page context changes',()=>{
 const data={...page(1),reviews:page(1).reviews.map((r,i)=>({...r,source_review_id:'original-'+i}))};
 const first=mergeCaptures(null,data);const again=mergeCaptures(first,data,{context:'view-2'});
 assert.equal(again.reviews.length,10);assert.equal(again.collection_progress.latest_duplicate_source_ids,10);
});
test('unchanged embedded JSON-LD cannot inflate missing-ID records by switching a declared page',()=>{
 const data={...page(1,true),reader_content_method:'embedded_jsonld'};
 const first=mergeCaptures(null,data,{context:'view-1'});
 const second=mergeCaptures(first,data,{context:'view-2'});
 assert.equal(second.reviews.length,10);assert.equal(second.collection_progress.latest_new_reviews,0);
 assert.equal(second.collection_progress.latest_read_method,'embedded_jsonld');
 assert.ok(second.reviews.every(r=>r.capture_context==='view-0'));
});
test('mixing DOM and embedded JSON-LD with unknown identities is refused rather than double-counted',()=>{
 const first=mergeCaptures(null,{...page(1),reader_content_method:'visible_dom'});
 assert.throws(()=>mergeCaptures(first,{...page(1),reader_content_method:'embedded_jsonld'}),/DOM và JSON-LD/);
});