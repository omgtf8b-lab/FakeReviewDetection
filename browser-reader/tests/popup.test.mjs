import {collectionUrl} from '../session.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const code=readFileSync(new URL('../popup.js',import.meta.url),'utf8').replace(/^import .*?;\r?\n/gm,'');
async function popup(result, stored=null, action='capture', options={}) {
 const listeners={},elements={};let writes=0,exportedBlob=null;const messages=[];
 for(const id of ['allow-web','revoke-web','collection-status','message','capture','export','clear','stop','page-context','start-session','resume-session','open-product','product-url','collection-mode'])elements[id]={value:id==='page-context'?'1':id==='collection-mode'?'first_1000':'',addEventListener:(_,fn)=>{listeners[id]=fn;}};
 const context=vm.createContext({collectionUrl,URL:class extends URL{static createObjectURL(blob){exportedBlob=blob;return 'blob:synthetic';}static revokeObjectURL(){}},Blob,setTimeout:fn=>fn(),document:{getElementById:id=>elements[id],createElement:()=>({click(){}})},
  captureVisibleReviews:async()=>{},mergeCaptures:()=>{throw new Error('Must not merge failed capture');},
  chrome:{...(options.runtime?{runtime:{sendMessage:async value=>{messages.push(value);return options.runtimeReply??{ok:true};}}}:{}),tabs:{query:async()=>options.tabs??[{id:1,url:'https://shopee.vn/product/1/2'}]},scripting:{executeScript:async()=>[{result,frameId:options.frameId}]},
   storage:{local:{get:async()=>({dataset:stored,collection_session:options.session}),set:async()=>{writes++;},remove:async()=>{}}}}});
 vm.runInContext(code,context);
 await listeners[action]();
 return {status:elements['collection-status'].textContent,message:elements.message.textContent,writes,disabled:elements.capture.disabled,messages,input:elements['product-url'].value,exported:exportedBlob?JSON.parse(await exportedBlob.text()):null};
}
test('popup exposes structured extraction failure and counts without overwriting stored evidence',async()=>{
 const value=await popup({reader_error:{code:'no_accessible_reviews',message:'Chưa nhận diện được review.',
  counts:{visible_candidates:3,content_nodes:0,empty_nodes:0}}});
 assert.match(value.message,/no_accessible_reviews/);
 assert.match(value.message,/Container hiển thị: 3/);
 assert.equal(value.writes,0);
 assert.equal(value.disabled,false);
});
test('missing injection result is distinct from empty source reviews',async()=>{
 const value=await popup(undefined);
 assert.match(value.message,/injection_result_missing/);
 assert.equal(value.writes,0);
});


test('legacy stored capture is preserved and requires an explicit export before a new-format batch',async()=>{
 const value=await popup({reviews:[{source_review_id:null,text:'SYNTHETIC'}]}, {reviews:[{source_review_id:null,text:'OLD SYNTHETIC'}]});
 assert.equal(value.writes,0);assert.match(value.message,/định dạng cũ/);
});

test('stop preserves existing records and writes a user_stopped progress marker',async()=>{
 const stored={reviews:[{text:'SYNTHETIC',source_review_id:null}],collection_progress:{stored_in_batch:1}};
 const value=await popup(null,stored,'stop');
 assert.equal(value.writes,1);assert.equal(stored.reviews.length,1);
 assert.equal(stored.collection_progress.stop_reason,'user_stopped');
});

test('missing active tab refuses injection and storage changes',async()=>{
 const value=await popup(null,null,'capture',{tabs:[]});
 assert.equal(value.writes,0);assert.match(value.message,/active_tab_missing/);
});
test('non-main-frame result is rejected without changing stored evidence',async()=>{
 const value=await popup({reviews:[{text:'SYNTHETIC'}]},null,'capture',{frameId:4});
 assert.equal(value.writes,0);assert.match(value.message,/unexpected_frame/);
});
test('navigation between tab selection and extraction does not merge another product',async()=>{
 const value=await popup({url:'https://shopee.vn/product/1/3',reviews:[{text:'SYNTHETIC'}]},null,'capture',{tabs:[{id:1,url:'https://shopee.vn/product/1/2'}],frameId:0});
 assert.equal(value.writes,0);assert.match(value.message,/document_changed/);
});


test('primary Start and Resume enable automatic reading without a checkbox or per-page Capture',async()=>{
 for(const action of ['start-session','resume-session']){
  const result=await popup(null,null,action,{runtime:true});
  assert.equal(result.messages[0].auto,true);assert.equal(result.messages[0].type,action==='start-session'?'reader_start_session':'reader_resume_session');
 }
});

test('export includes persisted reader diagnostics and all stored rows, but not tab ID or watch signatures',async()=>{
 const rows=[{source_review_id:'synthetic-1',text:'SYNTHETIC one'},{source_review_id:'synthetic-2',text:'SYNTHETIC two'}];
 const value=await popup(null,{platform:'shopee',reviews:rows},'export',{session:{mode:'first_1000',target:1000,auto:true,enabled:false,status:'user_stopped',watch_status:'stopped',tab_id:7,view_signatures:{secret:'not-exported'},last_capture:{trigger:'dom_changed',stored_reviews:2}}});
 assert.deepEqual(value.exported.reviews,rows);assert.equal(value.exported.reader_session.last_capture.stored_reviews,2);
 assert.equal(value.exported.reader_session.tab_id,undefined);assert.equal(value.exported.reader_session.view_signatures,undefined);
});


test('six saved reviews visibly distinguish active watch from stopped state',async()=>{
 const rows=Array.from({length:6},()=>({text:'SYNTHETIC'}));
 const session={enabled:true,auto:true,status:'waiting_for_user_navigation',watch_status:'attached',target:1000,last_capture:{extracted_reviews:6,new_reviews:0,stored_reviews:6}};
 const active=await popup(null,{reviews:rows},'start-session',{runtime:true,session});
 assert.match(active.status,/ĐÃ BẬT THEO DÕI/);assert.match(active.status,/Đã lưu 6/);assert.match(active.status,/trang 2/);
 const stopped=await popup(null,{reviews:rows},'start-session',{runtime:true,session:{...session,enabled:false,status:'user_stopped'}});
 assert.match(stopped.status,/ĐÃ DỪNG/);assert.doesNotMatch(stopped.status,/ĐÃ BẬT THEO DÕI/);
});

test('Start rejection is displayed prominently even when six old records remain',async()=>{
 const value=await popup(null,{reviews:Array.from({length:6},()=>({text:'SYNTHETIC'}))},'start-session',{runtime:true,runtimeReply:{ok:false,code:'session_setup_required',message:'SYNTHETIC cannot start'}});
 assert.match(value.status,/CHƯA BẮT ĐẦU ĐƯỢC/);assert.match(value.status,/SYNTHETIC cannot start/);
});


test('TikTok active tab replaces stale Shopee session URL before Start',async()=>{
 const tiktok='https://shop.tiktok.com/vn/pdp/cream/1734372934410536633';
 const value=await popup(null,{reviews:[{text:'SYNTHETIC Shopee'}]},'start-session',{runtime:true,tabs:[{id:1,url:tiktok}],session:{url:'https://shopee.vn/product/1/2',product_key:collectionUrl('https://shopee.vn/product/1/2').key}});
 assert.equal(value.input,tiktok);assert.equal(value.messages[0].expected_url,tiktok);
});
