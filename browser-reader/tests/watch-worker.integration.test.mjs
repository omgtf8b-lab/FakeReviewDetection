// SYNTHETIC DOM doubles exercising actual serialized observer, worker and parser together.
// Not a real Chrome or marketplace acceptance run.
import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {webcrypto} from 'node:crypto';
import {readFileSync} from 'node:fs';
const parser=readFileSync(new URL('../capture.js',import.meta.url),'utf8');
const url='https://shopee.vn/product/1556630007/51200696506';

async function harness(){
 const store={},tab={id:7,url};let listener,onUpdated,observerCallback,cards=[],context;const timers=new Map(),pending=[];let sequence=0;
 const send=(message,sender={})=>new Promise(resolve=>listener(message,sender,resolve));
 function documentContext(){
  const document={documentElement:{},readyState:'complete',querySelector:()=>({innerText:'SYNTHETIC product'}),querySelectorAll:selector=>
   selector==='.shopee-product-comment-list'?[{children:cards,getClientRects:()=>[{}]}]:selector.startsWith('.shopee-product-comment-list > *')?cards:selector==='.shopee-product-comment-list > [data-cmtid]'?cards.filter(card=>card.getAttribute('data-cmtid')!==null):[]};
  return vm.createContext({URL,location:{href:url},document,crypto:webcrypto,TextEncoder,
   MutationObserver:class{constructor(fn){observerCallback=fn;}observe(){}disconnect(){}},
   setTimeout:fn=>{timers.set(++sequence,fn);return sequence;},clearTimeout:id=>timers.delete(id),
   chrome:{runtime:{sendMessage:message=>{const reply=send(message,{tab:{id:7},frameId:0});pending.push(reply);return reply;}}}});
 }
 globalThis.chrome={runtime:{onMessage:{addListener:fn=>listener=fn}},
  tabs:{query:async()=>[tab],get:async()=>tab,onUpdated:{addListener:fn=>onUpdated=fn}},
  storage:{local:{get:async keys=>Object.fromEntries((Array.isArray(keys)?keys:[keys]).map(k=>[k,structuredClone(store[k])])),set:async data=>Object.assign(store,structuredClone(data))}},
  scripting:{executeScript:async request=>{if(request.files){vm.runInContext(parser,context);return [{frameId:0}];}
   const result=await vm.runInContext('('+request.func.toString()+')()',context);return [{frameId:0,result:JSON.parse(JSON.stringify(result??null))}];}}};
 context=documentContext();await import('../background.mjs?integration='+Math.random());
 const page=(ids,loaded=true)=>{cards=ids.map(id=>{
  const body={innerText:loaded?'SYNTHETIC review '+id:'',getClientRects:()=>[{}]};
  const stars={querySelectorAll:()=>Array.from({length:5},()=>({getAttribute:()=> 'icon-rating-solid'})),querySelector:()=>null};
  return {innerText:body.innerText,getClientRects:()=>[{}],contains:node=>node===body,getAttribute:name=>name==='data-cmtid'?id:null,
   querySelector:selector=>selector==='.meQyXP .YNedDV'?body:selector==='.d72He7 .rGdC5O'?stars:null,
   querySelectorAll:selector=>selector==='.meQyXP .YNedDV'?[body]:[]};
 });observerCallback?.();};
 const tick=async()=>{const scheduled=[...timers.values()];timers.clear();for(const fn of scheduled)fn();await Promise.all(pending.splice(0));await new Promise(resolve=>setImmediate(resolve));};
 return {store,page,tick,start:()=>send({type:'reader_start_session',auto:true}),stop:()=>send({type:'reader_stop_session'}),resume:()=>send({type:'reader_resume_session',auto:true}),reload:async()=>{timers.clear();context=documentContext();await onUpdated(7,{status:'complete'});}};
}

test('SYNTHETIC one Start: actual watch→worker→parser grows 6 to 12, back stays 12, reload/Stop/Resume retain 12',async()=>{
 const h=await harness();const first=['1','2','3','4','5','6'],second=['7','8','9','10','11','12'];h.page(first);await h.start();await h.tick();
 assert.equal(h.store.dataset.reviews.length,6);const batch=h.store.dataset.reader_batch_id;
 h.page(second);await h.tick();assert.equal(h.store.dataset.reviews.length,12);assert.equal(h.store.dataset.collection_progress.latest_new_reviews,6);
 h.page(first);await h.tick();assert.equal(h.store.dataset.reviews.length,12);assert.equal(h.store.dataset.collection_progress.latest_new_reviews,0);
 await h.reload();await h.tick();assert.equal(h.store.dataset.reviews.length,12);assert.equal(h.store.dataset.reader_batch_id,batch);
 await h.stop();h.page(['13']);await h.tick();assert.equal(h.store.dataset.reviews.length,12);
 await h.resume();await h.tick();assert.equal(h.store.dataset.reviews.length,13);assert.equal(h.store.dataset.reader_batch_id,batch);
 assert.equal(h.store.dataset.capture_log.filter(x=>x.added===6).length,2);
});

test('SYNTHETIC page 2 ID placeholders first, content later: no per-page Capture or fake source IDs',async()=>{
 const h=await harness();h.page(['1']);await h.start();await h.tick();h.page(['2'],false);await h.tick();
 assert.equal(h.store.dataset.reviews.length,1);assert.equal(h.store.collection_session.enabled,true);
 h.page(['2'],true);await h.tick();assert.equal(h.store.dataset.reviews.length,2);
 assert.deepEqual(h.store.dataset.reviews.map(x=>x.source_review_id),['1','2']);
 assert.equal(h.store.collection_session.last_capture.trigger,'dom_changed');
});
