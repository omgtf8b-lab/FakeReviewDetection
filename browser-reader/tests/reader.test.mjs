import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
import { webcrypto } from 'node:crypto';
import { mergeCaptures } from '../merge.mjs';

const code=readFileSync(new URL('../capture.js',import.meta.url),'utf8');
async function capture(url, rows=[], scripts=[], selectorRows=null) {
  const document={querySelector:()=>({innerText:'Synthetic DOM fixture'}),
    querySelectorAll:selector=>selector.startsWith('script[')?scripts.map(x=>({textContent:JSON.stringify(x)})):(selectorRows?.[selector]??rows)};
  const context=vm.createContext({URL,location:{href:url},document,crypto:webcrypto,TextEncoder});
  return JSON.parse(JSON.stringify(await vm.runInContext(code+';captureVisibleReviews()',context)));
}
function node(id, text='Nội dung review') {
  return {getClientRects:()=>[{}],getAttribute:k=>({'data-review-id':id,'data-rating':'4/5'}[k]??null),
    querySelector:s=>s.includes('content')?{innerText:text}:s==='[data-user-id]'?{getAttribute:()=> 'author-source-9'}:
      s.startsWith('time,')?{getAttribute:()=> '2026-10-23',innerText:''}:null,
    querySelectorAll:()=>[]};
}

for(const [platform,url] of [['shopee','https://shopee.vn/product/1/2'],
  ['lazada','https://www.lazada.vn/products/pdp-i123-s456.html'],
  ['tiktok_shop','https://shop.tiktok.com/vn/pdp/fixture/123']]) {
  test(platform+': DOM fixture preserves original review/author ID, date and rating',async()=>{
    const value=await capture(url,[node('source-17')]);
    assert.equal(value.reviews[0].source_review_id,'source-17');
    assert.equal(value.reviews[0].author_id,'author-source-9');
    assert.equal(value.reviews[0].created_at,'2026-10-23');
    assert.equal(value.reviews[0].rating,4);
  });
}
test('missing-ID identical DOM reviews remain two records; repeated capture is idempotent',async()=>{
  const value=await capture('https://shopee.vn/product/1/2',[node(null),node(null)]);
  assert.equal(value.reviews.length,2);
  assert.notEqual(value.reviews[0].id,value.reviews[1].id);
  assert.equal(mergeCaptures(value,value).reviews.length,2);
  assert.ok(mergeCaptures(value,value).merge_warning);
});
test('new source IDs with identical text are preserved; repeated source IDs deduplicate',()=>{
  const base={url:'https://shopee.vn/product/1/2',platform:'shopee'};
  const one={...base,reviews:[{id:'1',source_review_id:'1',text:'same'}]};
  const two={...base,reviews:[{id:'2',source_review_id:'2',text:'same'}]};
  assert.equal(mergeCaptures(one,two).reviews.length,2);
  assert.equal(mergeCaptures(one,one).reviews.length,1);
});
test('JSON-LD fixture retains identifier, author reference, media and missing-ID multiplicity',async()=>{
  const row={'@type':'Review',identifier:'original',reviewBody:'Nội dung',author:{'@id':'author-id'},
    image:'https://example.test/image.jpg',video:{contentUrl:'https://example.test/video.mp4'}};
  const value=await capture('https://www.lazada.vn/products/pdp-i123-s456.html',[],[row,
    {'@type':'Review',reviewBody:'Giống nhau'},{'@type':'Review',reviewBody:'Giống nhau'}]);
  assert.equal(value.reviews.length,3);
  assert.equal(value.reviews[0].source_review_id,'original');
  assert.equal(value.reviews[0].author_id,'author-id');
  assert.equal(value.reviews[0].videos.length,1);
  assert.equal(value.reviews[1].source_review_id,null);
});
test('new product does not inherit previous reviews',()=>{
  const old={url:'https://shopee.vn/product/1/2',reviews:[{id:'old'}]};
  assert.equal(mergeCaptures(old,{url:'https://shopee.vn/product/1/3',reviews:[{id:'new'}]}).reviews[0].id,'new');
});

test('generic DOM data-id is not presented as an original review ID',async()=>{
  const item=node(null);const original=item.getAttribute;
  item.getAttribute=key=>key==='data-id'?'generic-widget-id':original(key);
  const value=await capture('https://shopee.vn/product/1/2',[item]);
  assert.equal(value.reviews[0].source_review_id,null);
});

test('out-of-range rendered rating is left unknown',async()=>{
  const item=node('id');const original=item.getAttribute;
  item.getAttribute=key=>key==='data-rating'?'5.8/5':original(key);
  const value=await capture('https://shopee.vn/product/1/2',[item]);
  assert.equal(value.reviews[0].rating,null);
});


for (const rating of ['10/5','0/5','4.99/5','4.5 out of 5','Rated 4 out of 5 stars','15 stars']) {
  test('rating parsing does not accept a numeric substring: '+rating,async()=>{
    const item=node('rating-test'); const original=item.getAttribute;
    item.getAttribute=key=>key==='data-rating'?rating:original(key);
    const value=await capture('https://shopee.vn/product/1/2',[item]);
    assert.equal(value.reviews[0].rating, {'4.99/5':4.99,'4.5 out of 5':4.5,'Rated 4 out of 5 stars':4}[rating]??null);
  });
}

test('blank DOM source IDs stay missing and preserve equal-review multiplicity',async()=>{
  const value=await capture('https://shopee.vn/product/1/2',[node(' '),node(' ')]);
  assert.ok(value.reviews.every(r=>r.source_review_id===null));
  assert.notEqual(value.reviews[0].id,value.reviews[1].id);
  assert.equal(mergeCaptures(value,value).reviews.length,2);
});

test('merge normalizes empty source IDs rather than collapsing unrelated reviews',()=>{
  const base={url:'https://shopee.vn/product/1/2',platform:'shopee'};
  const value=mergeCaptures(null,{...base,reviews:[{source_review_id:'',text:'one'},
    {source_review_id:'',text:'two'}]});
  assert.equal(value.reviews.length,2);
  assert.equal(value.missing_source_ids,2);
});

test('truncation remains visible after rereading the same product, resets for new product',()=>{
  const old={url:'https://shopee.vn/product/1/2',platform:'shopee',truncated:true,
    reviews:[{id:'1',text:'one'}]};
  assert.equal(mergeCaptures(old,{...old,truncated:false}).truncated,true);
  assert.equal(mergeCaptures(old,{...old,url:'https://shopee.vn/product/1/3',truncated:false}).truncated,false);
});


test('hidden primary selector does not suppress a visible alternative review',async()=>{
  const hidden=node('hidden'); hidden.getClientRects=()=>[];
  const visible=node('visible');
  const value=await capture('https://shopee.vn/product/1/2',[],[],{
    '.shopee-product-rating':[hidden],'[data-testid="review-item"]':[visible]});
  assert.equal(value.reviews.length,1);
  assert.equal(value.reviews[0].source_review_id,'visible');
});

test('same DOM node matched by two selectors is read only once',async()=>{
  const visible=node('overlap');
  const value=await capture('https://shopee.vn/product/1/2',[visible]);
  assert.equal(value.reviews.length,1);
});


test('capture explicitly reports when visible review candidates exceed the 200 cap',async()=>{
  const value=await capture('https://shopee.vn/product/1/2',Array.from({length:201},(_,i)=>node('id-'+i)));
  assert.equal(value.reviews.length,200);
  assert.equal(value.truncated,true);
  assert.equal(mergeCaptures(null,value).truncated,true);
});


test('no matching DOM returns a serializable reason rather than a rejected injection',async()=>{
  const value=await capture('https://www.lazada.vn/products/pdp-i123-s456.html',[]);
  assert.equal(value.reader_error.code,'no_accessible_reviews');
  assert.equal(value.reader_error.counts.visible_candidates,0);
  assert.equal(value.reader_error.counts.content_nodes,0);
});

test('visible candidates without a content node report the exact extraction boundary',async()=>{
  const item=node('present'); item.querySelector=()=>null;
  const value=await capture('https://www.lazada.vn/products/pdp-i123-s456.html',[item]);
  assert.equal(value.reader_error.code,'no_accessible_reviews');
  assert.equal(value.reader_error.counts.visible_candidates,1);
  assert.equal(value.reader_error.counts.content_nodes,0);
});

test('injected function is self-contained and returns URL errors without page contents',async()=>{
  const context=vm.createContext({URL,location:{href:'https://example.test/not-product'}});
  const value=await vm.runInContext(code+';captureVisibleReviews()',context);
  assert.equal(value.reader_error.code,'url_validation');
  assert.equal(value.reader_error.counts,null);
  assert.equal(JSON.stringify(value).includes('example.test'),false);
});


// Reconstructed from partial DevTools evidence documented in GitHub issue #2.
// Not a captured complete real-site DOM, and not proof of live collection.
test('Lazada issue 2: observed modern text span works without legacy .content',async()=>{
  const modern=node(null); modern.getAttribute=()=>null; modern.querySelector=selector=>
    selector==='.item-content-main-content-reviews-item > span'?
      {innerText:'NỘI DUNG TỔNG HỢP — fixture cấu trúc mới'}:null;
  const value=await capture('https://www.lazada.vn/products/pdp-i13326005147-s116386241186.html',[],[],{
    '.mod-reviews .item':[modern],'[data-testid="review-item"]':[]});
  assert.equal(value.reviews.length,1);
  assert.equal(value.reviews[0].text,'NỘI DUNG TỔNG HỢP — fixture cấu trúc mới');
  assert.equal(value.reviews[0].source_review_id,null);
  assert.equal(value.reviews[0].author_id,null);
  assert.equal(value.reviews[0].rating,null);
  assert.equal(value.reviews[0].created_at,null);
  assert.equal(mergeCaptures(value,value).reviews.length,1);
});


test('Lazada aggregates sibling spans/groups rather than only the first Design label',async()=>{
 const item=node(null);item.getAttribute=()=>null;
 const group=text=>({innerText:text,getClientRects:()=>[{}],contains:()=>false});
 item.querySelectorAll=selector=>selector==='.item-content-main-content-reviews-item'?
  [group('Design: Đẹp'),group('Nội dung tổng hợp thứ hai trong cùng một card')]:[];
 item.querySelector=selector=>selector==='.item-content-main-content-reviews-item > span'?{innerText:'Design:'}:null;
 const value=await capture('https://www.lazada.vn/products/pdp-i123-s456.html',[item]);
 assert.equal(value.reviews.length,1);
 assert.equal(value.reviews[0].text,'Design: Đẹp\nNội dung tổng hợp thứ hai trong cùng một card');
 assert.equal(value.reviews[0].source_review_id,null);
});

test('standalone Design label with tiny image is not exported as a review',async()=>{
 const item=node(null,'Design:');
 item.querySelectorAll=selector=>selector==='img'?[{getAttribute:()=>null,src:'https://example.test/ui-22-22.png',className:'',alt:''}]:[];
 const value=await capture('https://www.lazada.vn/products/pdp-i123-s456.html',[item]);
 assert.equal(value.reader_error.code,'no_accessible_reviews');
});

test('small image hints are excluded while ordinary review images remain',async()=>{
 const item=node('review-1','Nội dung tổng hợp hợp lệ');
 item.querySelectorAll=selector=>selector==='img'?['ui-22-22.png','review-800-600.png'].map(name=>({getAttribute:()=>null,src:'https://example.test/'+name,className:'',alt:''})):[];
 const value=await capture('https://www.lazada.vn/products/pdp-i123-s456.html',[item]);
 assert.deepEqual(value.reviews[0].images,['https://example.test/review-800-600.png']);
});


test('server DOM extraction stays aligned with Reader full-text/media rules',async()=>{
 const source=readFileSync(new URL('../../backend-api/backend/services/browser_collector.py',import.meta.url),'utf8');
 const script=source.split('DOM_SCRIPT = r"""')[1].split('"""')[0];
 const item=node('server-id');
 const context=vm.createContext({document:{querySelector:()=>({innerText:'fixture'}),querySelectorAll:()=>[item]}});
 const result=vm.runInContext('(function(){'+script+'})("lazada",1000)',context);
 assert.equal(result.reviews.length,1);
 assert.equal(result.reviews[0].id,'server-id');
});

for(const [platform,url,selector] of [
 ['shopee','https://shopee.vn/product/1/2','.shopee-product-rating'],
 ['lazada','https://www.lazada.vn/products/pdp-i123-s456.html','.mod-reviews .item'],
 ['tiktok_shop','https://shop.tiktok.com/vn/pdp/fixture/123','[data-e2e="review-item"]']]) {
 test(platform+': SYNTHETIC isolated adapter exposes counts and root author ID without borrowing other platform selectors',async()=>{
  const row=node('source-17','SYNTHETIC full text');const get=row.getAttribute;
  row.getAttribute=k=>k==='data-user-id'?'root-author':get(k);
  const value=await capture(url,[],[],{[selector]:[row]});
  assert.equal(value.platform,platform);assert.equal(value.reviews.length,1);
  assert.equal(value.reviews[0].author_id,'root-author');assert.equal(value.reader_metadata.ratings,1);
  assert.equal(value.reader_counts.selector_counts.find(x=>x.selector===selector).visible,1);
 });
 test(platform+': absent platform DOM is a parser boundary, not a claim of source access restriction',async()=>{
  const value=await capture(url,[],[],{});
  assert.equal(value.reader_error.platform,platform);assert.equal(value.reader_error.code,'no_accessible_reviews');
  assert.equal(value.reader_error.counts.visible_candidates,0);
 });
}

for(const [platform,url] of [['shopee','https://shopee.vn/product/1/2'],['lazada','https://www.lazada.vn/products/pdp-i123-s456.html'],['tiktok_shop','https://shop.tiktok.com/vn/pdp/fixture/123']]){
 test(platform+': SYNTHETIC two declared views preserve unknown IDs and repeated capture stays stable',async()=>{
  const one=await capture(url,[node(null,'SYNTHETIC repeated text')]);
  const first=mergeCaptures(null,one,{context:'view-1'});
  const same=mergeCaptures(first,one,{context:'view-1'});
  assert.equal(same.reviews.length,1);
  const next=mergeCaptures(same,one,{context:'view-2'});
  assert.equal(next.reviews.length,2);assert.equal(next.platform,platform);
  assert.ok(next.reviews.every(r=>r.source_review_id===null));
  assert.equal(mergeCaptures(next,one,{context:'view-2'}).reviews.length,2);
 });
}

test('Shopee OBSERVED list boundary with SYNTHETIC six unknown children does not become six reviews',async()=>{
 const unknown=()=>({getClientRects:()=>[{}],getAttribute:()=>null,querySelector:()=>null,querySelectorAll:()=>[]});
 const children=Array.from({length:6},unknown),list={getClientRects:()=>[{}],children};
 const value=await capture('https://shopee.vn/product/1/2',[],[],{'.shopee-product-comment-list':[list]});
 assert.equal(value.reader_error.code,'review_content_structure_required');
 assert.equal(value.reader_error.counts.shopee_lists,1);
 assert.equal(value.reader_error.counts.shopee_direct_children,6);
 assert.equal(value.reader_error.counts.visible_candidates,6);
 assert.equal(value.reviews,undefined);
});

test('Shopee direct list child with SYNTHETIC known content reads text only, not shop response or list text',async()=>{
 const card=node(null,'SYNTHETIC buyer text\nDòng tiếng Việt');card.innerText='Buyer plus SYNTHETIC shop response';
 const list={getClientRects:()=>[{}],children:[card],innerText:'LIST TEXT MUST NOT BE USED'};
 const rows={'.shopee-product-comment-list':[list]};
 const value=await capture('https://shopee.vn/product/1/2',[],[],rows);
 assert.equal(value.reviews.length,1);assert.equal(value.reviews[0].text,'SYNTHETIC buyer text\nDòng tiếng Việt');
 assert.equal(value.reviews[0].source_review_id,null);
});

test('Shopee existing card contained by a list child is not read a second time',async()=>{
 const card=node('source-1');const wrapper={getClientRects:()=>[{}],contains:n=>n===card};
 const value=await capture('https://shopee.vn/product/1/2',[],[],{'.shopee-product-rating':[card],'.shopee-product-comment-list':[{getClientRects:()=>[{}],children:[wrapper]}]});
 assert.equal(value.reviews.length,1);
});
