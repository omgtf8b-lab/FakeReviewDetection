import test from 'node:test';
import assert from 'node:assert/strict';
import {createSession,resumeSession,advanceSession,collectionUrl} from '../session.mjs';
const url='https://shopee.vn/product/1/2',tab={id:7,url};
const page=ids=>({platform:'shopee',url,collector:'fake-review-reader-v1',reader_version:'1.2.0',reader_content_method:'visible_dom',captured_at:'2026-10-30T00:00:00Z',reviews:ids.map(id=>({source_review_id:id,id:id??'visible-synthetic',text:'SYNTHETIC '+id,rating:5,author_id:null,created_at:null,images:[],videos:[]}))});

test('both analysis modes share the independent collection limit',()=>{
 assert.equal(createSession(tab,null).target,20000);assert.equal(createSession(tab,null,{mode:'all'}).target,20000);
});
test('SYNTHETIC continuation: 6 -> reread6 -> new12 -> back6 remains total12 and no false new views',()=>{
 let state={session:createSession(tab,null,{auto:true}),dataset:null};
 state=advanceSession(state.session,state.dataset,page(['1','2','3','4','5','6']));assert.equal(state.dataset.reviews.length,6);
 state=advanceSession(state.session,state.dataset,page(['1','2','3','4','5','6']));assert.equal(state.dataset.collection_progress.latest_new_reviews,0);assert.equal(state.session.view,1);
 state=advanceSession(state.session,state.dataset,page(['7','8','9','10','11','12']));assert.equal(state.dataset.reviews.length,12);assert.equal(state.session.view,2);
 state=advanceSession(state.session,state.dataset,page(['1','2','3','4','5','6']));assert.equal(state.dataset.reviews.length,12);assert.equal(state.dataset.collection_progress.latest_new_reviews,0);assert.equal(state.dataset.collection_progress.declared_views,2);
 assert.equal(state.dataset.collection_progress.view_basis,'source_id_set_change');
});
test('session preserves old product and refuses changed identity',()=>{
 const old=advanceSession(createSession(tab,null),null,page(['1']));
 assert.throws(()=>createSession({id:7,url:'https://shopee.vn/product/1/3'},old.dataset));
 const result=advanceSession(old.session,old.dataset,{...page(['2']),url:'https://shopee.vn/product/1/3'});
 assert.equal(result.session.status,'product_changed');assert.equal(result.dataset,old.dataset);
});
test('anonymous visible text is captured automatically; JSON-LD still waits for DOM',()=>{
 const first=advanceSession(createSession(tab,null,{auto:true}),null,page([null]));
 assert.equal(first.dataset.reviews.length,1);assert.equal(first.session.enabled,true);
 assert.equal(first.dataset.reviews[0].source_review_id,null);
 const changed={...page([null]),reviews:[{...page([null]).reviews[0],text:'SYNTHETIC another comment'}]};
 const second=advanceSession(first.session,first.dataset,changed);
 assert.equal(second.dataset.reviews.length,2);
 const repeat=advanceSession(second.session,second.dataset,changed);
 assert.equal(repeat.dataset.reviews.length,2);assert.match(repeat.dataset.merge_warning,/thiếu ID/);
 const wait=advanceSession(repeat.session,repeat.dataset,{...page(['2']),reader_content_method:'embedded_jsonld'});
 assert.equal(wait.session.status,'waiting_for_visible_dom');assert.equal(wait.dataset,repeat.dataset);
});

test('source temporarily empty keeps previous data and allows subsequent authorized DOM update',()=>{
 const old=advanceSession(createSession(tab,null,{auto:true}),null,page(['1']));
 const empty=advanceSession(old.session,old.dataset,{reader_error:{code:'no_accessible_reviews'}});
 assert.equal(empty.dataset,old.dataset);assert.equal(empty.session.enabled,true);
 const resumed=advanceSession(empty.session,empty.dataset,page(['2']));assert.equal(resumed.dataset.reviews.length,2);
});
test('SYNTHETIC session grows beyond legacy 200 cap, stops precisely at configured target',()=>{
 let state={session:{...createSession(tab,null,{auto:true}),target:201},dataset:null};
 state=advanceSession(state.session,state.dataset,page(Array.from({length:200},(_,i)=>String(i+1))));
 state=advanceSession(state.session,state.dataset,page(['201','202']));
 assert.equal(state.dataset.reviews.length,201);assert.equal(state.session.enabled,false);assert.equal(state.session.status,'target_reached');
 assert.equal(state.dataset.collection_progress.stop_reason,'target_reached');
 assert.equal(advanceSession(state.session,state.dataset,page(['203'])).dataset,state.dataset);
});
test('serialized storage restore preserves session identity and stable Reader local keys',()=>{
 const one=advanceSession(createSession(tab,null,{auto:true}),null,page(['1']));
 const restored=JSON.parse(JSON.stringify(one));const next=advanceSession(restored.session,restored.dataset,page(['2']));
 assert.equal(next.dataset.reviews[0].reader_record_key,one.dataset.reviews[0].reader_record_key);
 assert.equal(next.dataset.reader_batch_id,one.dataset.reader_batch_id);
});
for(const value of ['http://shopee.vn/product/1/2','https://shopee.vn.evil.test/product/1/2','https://user:pass@shopee.vn/product/1/2','https://shopee.vn:8001/product/1/2','https://shopee.vn/login','file:///C:/secret'])test('reject unsupported collection URL '+value,()=>assert.throws(()=>collectionUrl(value)));

test('resume keeps saved ID groups and never reuses old view numbers after going back',()=>{
 let state=advanceSession(createSession(tab,null,{auto:true}),null,page(['1']));
 state=advanceSession(state.session,state.dataset,page(['2']));
 state=advanceSession(state.session,state.dataset,page(['1']));
 const stopped={...state.session,enabled:false,status:'user_stopped'};
 const resumed=resumeSession(tab,state.dataset,stopped,{auto:true});
 assert.equal(resumed.target,stopped.target);assert.deepEqual(resumed.view_signatures,stopped.view_signatures);
 state=advanceSession(resumed,state.dataset,page(['3']));
 assert.equal(state.dataset.reviews.length,3);assert.equal(state.session.view,3);
 assert.equal(state.dataset.collection_progress.declared_views,3);
});
test('restart with a larger target preserves saved group identity and Reader record keys',()=>{
 let state=advanceSession(createSession(tab,null,{auto:true}),null,page(['1']));
 const restarted=createSession(tab,state.dataset,{mode:'all',auto:true,previousSession:state.session});
 assert.equal(restarted.target,20000);assert.deepEqual(restarted.view_signatures,state.session.view_signatures);
 assert.equal(advanceSession(restarted,state.dataset,page(['1'])).dataset.reviews[0].reader_record_key,state.dataset.reviews[0].reader_record_key);
});
test('resume allows empty sessions but refuses a wrong product or reached target',()=>{
 const state=advanceSession(createSession(tab,null),null,page(['1']));
 assert.equal(resumeSession(tab,null,state.session).enabled,true);
 assert.throws(()=>resumeSession(tab,null,null));
 assert.throws(()=>resumeSession({id:8,url:'https://shopee.vn/product/1/3'},state.dataset,state.session));
 assert.throws(()=>resumeSession(tab,state.dataset,{...state.session,target:1}));
 assert.equal(state.dataset.reviews.length,1);
});
