import test from 'node:test';
import assert from 'node:assert/strict';
async function worker(persisted={}){
 const store=persisted;let listener,tabUpdated;
 const tab={id:7,url:'https://shopee.vn/product/1/2'};let ids=['1','2','3','4','5','6'];let scripts=0;let method='visible_dom',observerFails=false;
 globalThis.chrome={runtime:{onMessage:{addListener:f=>listener=f}},tabs:{query:async()=>[tab],get:async()=>tab,onUpdated:{addListener:f=>tabUpdated=f}},
 storage:{local:{get:async keys=>Object.fromEntries((Array.isArray(keys)?keys:[keys]).map(k=>[k,structuredClone(store[k])])),set:async values=>Object.assign(store,structuredClone(values))}},
 scripting:{executeScript:async request=>{scripts++;if(observerFails&&String(request.func).includes('__frdReviewWatch'))throw Error('SYNTHETIC permission denied');if(request.files||String(request.func).includes('__frdReviewWatch'))return [{frameId:0}];return [{frameId:0,result:{url:tab.url,platform:tab.url.includes('tiktok.com')?'tiktok_shop':'shopee',reader_version:'1.2.0',reader_content_method:method,collector:'fake-review-reader-v1',captured_at:'2026-10-30T00:00:00Z',reviews:ids.map(id=>({id,source_review_id:id,text:'SYNTHETIC '+id,rating:5,author_id:null,created_at:null,images:[],videos:[]}))}}];}}};
 await import('../background.mjs?test='+Math.random());
 const send=(type,extra={},sender={})=>new Promise(resolve=>listener({type,...extra},sender,resolve));
 return {store,tab,send,ids:v=>ids=v,scripts:()=>scripts,tabUpdated:()=>tabUpdated(7,{status:'complete'}),method:v=>method=v,observerFails:v=>observerFails=v};
}
test('background persists data beyond popup lifecycle, captures new IDs, repeat/back do not inflate, stop prevents capture',async()=>{
 const w=await worker();assert.equal((await w.send('reader_start_session',{auto:true})).ok,true);assert.equal(w.store.dataset.reviews.length,6);
 w.ids(['7','8']);await w.send('reader_dom_changed',{}, {tab:{id:7}});assert.equal(w.store.dataset.reviews.length,8);
 w.ids(['1','2','3','4','5','6']);await w.send('reader_dom_changed',{}, {tab:{id:7}});assert.equal(w.store.dataset.reviews.length,8);assert.equal(w.store.dataset.collection_progress.latest_new_reviews,0);
 const count=w.scripts();await w.send('reader_dom_changed',{}, {tab:{id:8}});assert.equal(w.scripts(),count);
 await w.send('reader_stop_session');w.ids(['9']);await w.send('reader_dom_changed',{}, {tab:{id:7}});assert.equal(w.store.dataset.reviews.length,8);assert.equal(w.store.collection_session.status,'user_stopped');
});
test('background refuses product changes instead of overwriting old collection',async()=>{
 const w=await worker();await w.send('reader_start_session',{auto:true});w.tab.url='https://shopee.vn/product/1/3';
 await w.send('reader_dom_changed',{}, {tab:{id:7}});assert.equal(w.store.dataset.reviews.length,6);assert.equal(w.store.collection_session.status,'product_changed');
});

test('pasted product must match active authorized product before session capture',async()=>{
 const w=await worker();const reply=await w.send('reader_start_session',{expected_url:'https://shopee.vn/product/1/99',auto:true});
 assert.equal(reply.code,'requested_product_not_active');assert.equal(w.scripts(),0);assert.equal(w.store.dataset,undefined);
});

test('worker stop and explicit resume preserve the same collection batch and continue new IDs',async()=>{
 const w=await worker();await w.send('reader_start_session',{auto:true,mode:'all'});const batch=w.store.dataset.reader_batch_id;
 await w.send('reader_stop_session');assert.equal(w.store.collection_session.enabled,false);
 const reply=await w.send('reader_resume_session',{auto:true});assert.equal(reply.ok,true);
 assert.equal(w.store.collection_session.enabled,true);assert.equal(w.store.collection_session.target,20000);
 w.ids(['7']);await w.send('reader_dom_changed',{}, {tab:{id:7}});
 assert.equal(w.store.dataset.reviews.length,7);assert.equal(w.store.dataset.reader_batch_id,batch);
});


test('reload reattaches observer, retains saved reviews and accepts delayed new DOM IDs',async()=>{
 const w=await worker();await w.send('reader_start_session',{auto:true});const batch=w.store.dataset.reader_batch_id;
 w.ids([]);await w.tabUpdated();assert.equal(w.store.dataset.reviews.length,6);assert.equal(w.store.collection_session.enabled,true);
 assert.equal(w.store.collection_session.watch_status,'attached');
 w.ids(['7','8']);await w.send('reader_dom_changed',{}, {tab:{id:7},frameId:0});
 assert.equal(w.store.dataset.reviews.length,8);assert.equal(w.store.dataset.reader_batch_id,batch);
});

test('temporary JSON-LD during reload waits for visible DOM instead of disabling collection',async()=>{
 const w=await worker();await w.send('reader_start_session',{auto:true});w.method('embedded_jsonld');w.ids(['99']);await w.tabUpdated();
 assert.equal(w.store.dataset.reviews.length,6);assert.equal(w.store.collection_session.enabled,true);assert.equal(w.store.collection_session.status,'waiting_for_visible_dom');
 w.method('visible_dom');w.ids(['7']);await w.send('reader_dom_changed',{}, {tab:{id:7}});assert.equal(w.store.dataset.reviews.length,7);
});

test('restored service worker uses durable storage after popup or worker closes',async()=>{
 const old=await worker();await old.send('reader_start_session',{auto:true});const restored=await worker(old.store);
 restored.ids(['7']);await restored.send('reader_dom_changed',{}, {tab:{id:7}});assert.equal(restored.store.dataset.reviews.length,7);
 restored.ids(['1','2','3','4','5','6']);await restored.send('reader_dom_changed',{}, {tab:{id:7}});assert.equal(restored.store.dataset.reviews.length,7);
});

test('observer permission failure is explicit and preserves data rather than claiming automatic capture',async()=>{
 const w=await worker();await w.send('reader_start_session',{auto:true});w.observerFails(true);await w.tabUpdated();
 assert.equal(w.store.collection_session.enabled,false);assert.equal(w.store.collection_session.status,'watch_permission_required');assert.equal(w.store.dataset.reviews.length,6);
});


test('explicit Start on TikTok archives Shopee and switching back restores its own batch',async()=>{
 const w=await worker();await w.send('reader_start_session',{auto:true});const shopee=structuredClone(w.store.dataset);
 w.tab.url='https://shop.tiktok.com/vn/pdp/cream/1734372934410536633';w.ids(['tiktok-1','tiktok-2']);
 const started=await w.send('reader_start_session',{auto:true,expected_url:w.tab.url});assert.equal(started.ok,true);
 assert.equal(w.store.dataset.platform,'tiktok_shop');assert.equal(w.store.dataset.reviews.length,2);
 assert.deepEqual(Object.values(w.store.product_archives)[0].dataset,shopee);
 w.tab.url='https://shopee.vn/product/1/2';w.ids(['1','2','3','4','5','6']);await w.send('reader_start_session',{auto:true,expected_url:w.tab.url});
 assert.equal(w.store.dataset.reviews.length,6);assert.equal(w.store.dataset.reader_batch_id,shopee.reader_batch_id);
 assert.equal(Object.values(w.store.product_archives).find(x=>x.dataset.platform==='tiktok_shop').dataset.reviews.length,2);
});


test('Web bridge never releases review data before explicit same-tab product grant',async()=>{
 const w=await worker();await w.send('reader_start_session',{auto:true});
 const sender={tab:{id:40,url:'http://127.0.0.1:5176/review-check'},frameId:0};
 const denied=await w.send('reader_web_state',{},sender);
 assert.equal(denied.code,'web_sync_permission_required');assert.equal(denied.dataset,undefined);
 w.store.web_sync_grant={tab_id:40,origin:'http://127.0.0.1:5176',expires:Date.now()+10000,product_key:w.store.collection_session.product_key};
 assert.equal((await w.send('reader_web_state',{},sender)).dataset.reviews.length,6);
 assert.equal((await w.send('reader_web_state',{}, {...sender,tab:{...sender.tab,id:41}})).dataset,undefined);
 assert.equal((await w.send('reader_web_state',{}, {...sender,frameId:1})).code,'web_origin_denied');
 w.store.web_sync_grant.product_key='wrong-product';assert.equal((await w.send('reader_web_state',{},sender)).code,'product_not_approved');
 w.store.web_sync_grant.expires=0;assert.equal((await w.send('reader_web_state',{},sender)).code,'web_sync_permission_required');
});

test('Web start uses pending product URL and binds new product to approved tab',async()=>{
 const w=await worker();w.store.web_sync_grant={tab_id:40,origin:'http://127.0.0.1:5176',expires:Date.now()+10000};
 chrome.tabs.create=async({url})=>({id:99,pendingUrl:url,status:'loading'});
 const result=await w.send('reader_web_start',{url:'https://shopee.vn/product/1/99',mode:'all'},
 {tab:{id:40,url:'http://127.0.0.1:5176/review-check'},frameId:0});
 assert.equal(result.ok,true);assert.equal(w.store.collection_session.tab_id,99);
 assert.equal(w.store.web_sync_grant.product_key,w.store.collection_session.product_key);
 assert.equal(w.store.collection_session.target,20000);
});


test('delivery acknowledgment cannot cross the approved product',async()=>{
 const w=await worker();await w.send('reader_start_session',{auto:true});
 const sender={tab:{id:40,url:'http://127.0.0.1:5176/review-check'},frameId:0};
 w.store.web_sync_grant={tab_id:40,origin:'http://127.0.0.1:5176',expires:Date.now()+10000,product_key:w.store.collection_session.product_key};
 assert.equal((await w.send('reader_web_ack',{url:'https://shopee.vn/product/1/999',ok:true,count:99},sender)).code,'product_not_approved');
 assert.equal(w.store.web_delivery,undefined);
 await w.send('reader_web_ack',{url:w.tab.url,ok:true,count:6},sender);
 assert.equal(w.store.web_delivery.count,6);
});
