import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync,writeFileSync} from 'node:fs';
import {webcrypto} from 'node:crypto';
import {mergeCaptures} from '../merge.mjs';
const observed=JSON.parse(readFileSync(new URL('./fixtures/shopee-card-observed-20261030.json',import.meta.url),'utf8'));
const code=readFileSync(new URL('../capture.js',import.meta.url),'utf8');
// Unit DOM doubles follow the supplied descriptor; do not claim browser rendering or actual metadata values.
function card(o={}){
 const body={innerText:o.text??observed.body_text,getClientRects:()=>o.hiddenBody?[]:[{}]};
 const icons=(o.icons??observed.observed_svg_classes).map(c=>({getAttribute:k=>k==='class'?c:null}));
 const stars={querySelectorAll:s=>s==='svg'?icons:[],querySelector:()=>o.partial?{}:null};
 const media={querySelectorAll:s=>s==='img'?o.images||[]:s==='video,video source'?o.videos||[]:[]};
 const attrs={'data-cmtid':Object.hasOwn(o,'id')?o.id:observed.card_attribute_value,'data-rating':o.ratingLabel??null,'data-user-id':o.author??null};
 const c={innerText:'SYNTHETIC name, variation, shop text, buttons MUST NOT leak',getClientRects:()=>[{}],
 getAttribute:k=>attrs[k]??null,contains:n=>n===body,
 querySelector:s=>s===observed.body_selector?(o.noBody?null:body):s===observed.rating_selector?stars:s===observed.media_selector?media:
 s==='time,.shopee-product-rating__time,.top .date'?{innerText:'SYNTHETIC not a verified date',getAttribute:()=>null}:null,
 querySelectorAll:s=>s===observed.body_selector?(o.noBody?[]:o.multipleBodies?[body,{...body}]:[body]):[]};
 return c;
}
async function capture(cards){
 const list={children:cards,getClientRects:()=>[{}]};
 const doc={readyState:'complete',querySelector:()=>({innerText:'SYNTHETIC product'}),
 querySelectorAll:s=>s==='.shopee-product-comment-list'?[list]:s==='.shopee-product-comment-list > [data-cmtid]'?cards.filter(c=>c.getAttribute('data-cmtid')!==null):[]};
 const context=vm.createContext({URL,location:{href:'https://shopee.vn/product/1556630007/51200696506'},document:doc,crypto:webcrypto,TextEncoder});
 return JSON.parse(JSON.stringify(await vm.runInContext(code+';captureVisibleReviews()',context)));
}
const image=(url,options={})=>({src:url,currentSrc:url,className:options.className||'',alt:'',naturalWidth:800,naturalHeight:600,getAttribute:k=>k==='data-src'?options.lazy??null:null,closest:()=>options.videoCover?{}:null});

test('OBSERVED structure descriptor reads only supplied body, five-solid layout, redacted ID stays null',async()=>{
 const result=await capture([card()]);assert.equal(result.reviews.length,1);
 const row=result.reviews[0];assert.equal(row.text,'[TEXT_DA_AN]');assert.equal(row.source_review_id,null);
 assert.equal(row.rating,5);assert.equal(row.created_at,null);assert.equal(row.author_id,null);
 assert.equal(result.reader_version,JSON.parse(readFileSync(new URL('../manifest.json',import.meta.url),'utf8')).version);assert.equal(result.reader_counts.shopee_lists,1);
});
test('SYNTHETIC several cards stay separate; source ID and full Unicode/newline text preserved',async()=>{
 const result=await capture([card({id:'123456789',text:'SYNTHETIC Áo nhẹ\nĐường may tốt'}),card({id:'123456790',text:'SYNTHETIC second buyer'})]);
 assert.equal(result.reviews.length,2);assert.equal(result.reviews[0].source_review_id,'123456789');
 assert.equal(result.reviews[0].text,'SYNTHETIC Áo nhẹ\nĐường may tốt');assert.ok(!result.reviews.some(r=>r.text.includes('shop text')));
});
for(const id of [null,'','  ','[DA_AN]','DA_AN','REDACTED','NONE','UNKNOWN','0','<widget>'])test(`SYNTHETIC absent/redacted/invalid ID ${id} remains null`,async()=>{
 const result=await capture([card({id,text:'SYNTHETIC valid text'})]);assert.equal(result.reviews[0].source_review_id,null);
});
for(const n of [1,2,3,4])test(`SYNTHETIC unverified ${n}-solid layout is not guessed as a rating`,async()=>{
 const result=await capture([card({icons:Array(n).fill('icon-rating-solid')})]);assert.equal(result.reviews[0].rating,null);
});
for(const n of [1,2,3,4,5])test(`SYNTHETIC explicit source rating ${n}/5 remains ${n}`,async()=>{
 const result=await capture([card({ratingLabel:`${n}/5`})]);assert.equal(result.reviews[0].rating,n);
});
test('SYNTHETIC partial/masked five-solid layout remains unknown',async()=>{
 const result=await capture([card({partial:true})]);assert.equal(result.reviews[0].rating,null);
});
test('SYNTHETIC media scoped to review; duplicates/placeholders/avatar/video covers excluded',async()=>{
 const url='https://example.test/review.jpg';
 const result=await capture([card({images:[image(url),image(url),image('https://example.test/avatar.jpg',{className:'shopee-avatar__img'}),image('https://example.test/placeholder.png'),image('https://example.test/cover.jpg',{videoCover:true}),image('https://example.test/loaded.jpg',{lazy:'https://example.test/loading.png'})],videos:[{src:'https://example.test/review.mp4'},{src:'https://example.test/review.mp4'}]})]);
 assert.deepEqual(result.reviews[0].images,[url,'https://example.test/loaded.jpg']);
 assert.deepEqual(result.reviews[0].videos,['https://example.test/review.mp4']);
});
test('SYNTHETIC multiple modern bodies are ambiguous, not merged into a single review',async()=>{
 const result=await capture([card({multipleBodies:true})]);assert.equal(result.reader_error.code,'review_content_structure_required');
 assert.equal(result.reader_error.counts.ambiguous_bodies,1);
});
test('SYNTHETIC ID-bearing card without buyer body cannot export shop/metadata text',async()=>{
 const result=await capture([card({noBody:true})]);assert.equal(result.reader_error.code,'review_content_structure_required');
});
test('SYNTHETIC hidden buyer body is not replaced by card text',async()=>{
 const result=await capture([card({hiddenBody:true})]);assert.equal(result.reader_error.code,'review_content_structure_required');
});
test('SYNTHETIC page capture, repeat, next-page overlap keep stable source provenance',async()=>{
 const first=await capture([card({id:'10001',text:'SYNTHETIC A'}),card({id:'10001',text:'SYNTHETIC A'})]);
 assert.equal(first.reviews.length,1);assert.equal(first.reader_counts.duplicate_source_nodes,1);
 const a=mergeCaptures(null,first,{context:'view-1'}),repeat=mergeCaptures(a,first,{context:'view-1'});
 assert.equal(repeat.reviews.length,1);assert.equal(repeat.collection_progress.latest_new_reviews,0);
 const second=await capture([card({id:'10001',text:'SYNTHETIC A'}),card({id:'10002',text:'SYNTHETIC B'})]);
 const merged=mergeCaptures(repeat,second,{context:'view-2'});
 assert.equal(merged.reviews.length,2);assert.equal(merged.collection_progress.latest_new_reviews,1);
 assert.ok(merged.reviews.every(r=>r.reader_batch_id===a.reader_batch_id));
 assert.deepEqual(merged.reviews.map(r=>r.source_review_id),['10001','10002']);
 if(process.env.FRD_SYNTHETIC_EXPORT)writeFileSync(process.env.FRD_SYNTHETIC_EXPORT,JSON.stringify({...merged,data_kind:'synthetic',note:'SYNTHETIC parser contract fixture; NOT marketplace capture',captured_at:'2026-10-30T00:00:00Z'},null,2));
});

for(const label of ['6/5','10/5','unknown'])test(`SYNTHETIC contradictory explicit rating ${label} is not overridden by icon inference`,async()=>{
 const result=await capture([card({ratingLabel:label})]);assert.equal(result.reviews[0].rating,null);
});
test('SYNTHETIC observed Shopee thumbnail alias displays one existing original URL, not a synthesized URL',async()=>{
 const original='https://down-vn.img.susercontent.com/file/synthetic-asset';
 const thumb=original+'@resize_w72_nl.webp';
 const result=await capture([card({images:[image(thumb),image(original)]})]);
 assert.deepEqual(result.reviews[0].images,[original]);
 const onlyThumb=await capture([card({images:[image(thumb)]})]);
 assert.deepEqual(onlyThumb.reviews[0].images,[thumb]);
});
