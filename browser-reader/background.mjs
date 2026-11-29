import {watchVisibleReviews} from './watch.mjs';
import {createSession,resumeSession,advanceSession,collectionUrl,selectProductState} from './session.mjs';
import {inspectReviewPagination,collectReviewPages} from './pagination.mjs';
let chain=Promise.resolve();
let pageRun=null;
const UNKNOWN_TOTAL_PAGE_BATCH=20;
const AUTO_REVIEW_LIMIT=1000;
async function startPageRun(expectedUrl, declaredTotal){
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
 const page=collectionUrl(tab?.url);
 if(page.key!==collectionUrl(expectedUrl).key)return {ok:false,code:'requested_product_not_active'};
 if(page.platform!=='shopee')return {ok:false,code:'pagination_shopee_only'};
 const [pagination]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:inspectReviewPagination,args:[page.url]});
 const detectedTotal=pagination?.frameId===0?pagination.result:null;
 const candidateTotal=declaredTotal??detectedTotal;
 const totalPages=Number.isSafeInteger(candidateTotal)&&candidateTotal>0?candidateTotal:null;
 const targetPages=totalPages===null?UNKNOWN_TOTAL_PAGE_BATCH:Math.ceil(totalPages*4/5);
 const selected=selectProductState(tab,await chrome.storage.local.get(['dataset','collection_session','product_archives']));
 let dataset=selected.dataset;
 if((dataset?.reviews?.length||0)>=AUTO_REVIEW_LIMIT)return {ok:false,code:'target_reached'};
 let session=createSession(tab,dataset,{previousSession:selected.collection_session});
 session={...session,pagination:{pages:0,targetPages,totalPages,status:'running'}};
 await chrome.storage.local.set({...selected,collection_session:session});
 const run=pageRun;
 let status='capture_permission_or_storage_error';
 try{
  status=await collectReviewPages({
   targetPages,
   stopped:()=>run.stopped,
   pause:()=>new Promise(resolve=>setTimeout(resolve,1000)),
   read:async()=>{
    const current=await chrome.tabs.get(tab.id);
    if(collectionUrl(current.url).key!==page.key)throw Error('product_changed');
    await chrome.scripting.executeScript({target:{tabId:tab.id},files:['capture.js']});
    const [result]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:()=>captureVisibleReviews()});
    return result?.frameId===0?result.result:null;
   },
   next:async()=>{
    const [result]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:inspectReviewPagination,args:[page.url,true]});
    return result?.frameId===0?result.result:'pagination_unavailable';
   },
   save:async(raw,pages)=>{
    const updated=advanceSession(session,dataset,raw,{manual:true,maxReviews:AUTO_REVIEW_LIMIT,context:`view-${dataset?.reviews?.length?(session.view||1)+Number(pages>1):1}`});
    session={...updated.session,pagination:{pages,targetPages,totalPages,status:'running'}};
    dataset=updated.dataset;
    await chrome.storage.local.set({collection_session:session,dataset});
    return !session.enabled;
   }
  });
  if(status==='last_page'&&totalPages===null){
   const [last]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:inspectReviewPagination,args:[page.url]});
   if(last?.frameId===0&&Number.isSafeInteger(last.result)&&last.result>0){
    session.pagination.totalPages=last.result;
   }
  }
 }catch(error){
  if(error.message==='product_changed')status='product_changed';
 }finally{
  await chrome.storage.local.set({collection_session:{...session,enabled:false,status,pagination:{...session.pagination,status}}});
 }
 return {ok:true,status};
}
async function installObserver(tabId){
 try{
  await chrome.scripting.executeScript({target:{tabId},func:watchVisibleReviews});
  const {collection_session:s}=await chrome.storage.local.get('collection_session');
  if(s?.tab_id===tabId)await chrome.storage.local.set({collection_session:{...s,watch_status:'attached'}});
  return true;
 }catch{
  const {collection_session:s}=await chrome.storage.local.get('collection_session');
  if(s?.tab_id===tabId)await chrome.storage.local.set({collection_session:{...s,enabled:false,status:'watch_permission_required',watch_status:'attach_failed'}});
  return false;
 }
}
async function capture(tabId,manual=false,context=null,trigger='manual'){
 const {collection_session:session,dataset:previous}=await chrome.storage.local.get(['collection_session','dataset']);
 if(!session||session.tab_id!==tabId||(!session.enabled&&!manual))return {ok:false,code:'session_not_active'};
 let tab;try{tab=await chrome.tabs.get(tabId);}catch{
  await chrome.storage.local.set({collection_session:{...session,enabled:false,status:'product_tab_closed'}});
  return {ok:false,code:'product_tab_closed'};
 }
 let sameProduct=false;try{sameProduct=collectionUrl(tab.url).key===session.product_key;}catch{}
 if(!sameProduct){await chrome.storage.local.set({collection_session:{...session,enabled:false,status:'product_changed'}});return {ok:false,code:'product_changed'};}
 try{
  await chrome.scripting.executeScript({target:{tabId},files:['capture.js']});
  const results=await chrome.scripting.executeScript({target:{tabId},func:()=>captureVisibleReviews()});
  if(results[0]?.frameId!==0||!results[0]?.result)throw Error('invalid_main_document_result');
  const raw=results[0].result,next=advanceSession(session,previous,raw,{manual,context});
  next.session.last_capture={at:new Date().toISOString(),trigger,status:next.session.status,
   error_code:raw.reader_error?.code||null,read_method:raw.reader_content_method||null,
   visible_candidates:raw.reader_counts?.visible_candidates??raw.reader_error?.counts?.visible_candidates??null,
   extracted_reviews:raw.reviews?.length||0,source_ids:(raw.reviews||[]).filter(r=>r.source_review_id!=null).length,
   stored_reviews:next.dataset?.reviews?.length||0,new_reviews:next.dataset!==previous?next.dataset?.collection_progress?.latest_new_reviews||0:0};
  await chrome.storage.local.set({collection_session:next.session,...(next.dataset?{dataset:next.dataset}:{})});
  return {ok:true,status:next.session.status,capture_error:raw.reader_error?.code||null};
 }catch{
  await chrome.storage.local.set({collection_session:{...session,enabled:false,status:'capture_permission_or_storage_error'}});
  return {ok:false,code:'capture_permission_or_storage_error'};
 }
}
async function handle(message,sender){
 if(message.type==='reader_start_session'||message.type==='reader_resume_session'){
  const [tab]=await chrome.tabs.query({active:true,currentWindow:true});if(!tab?.id)return {ok:false,code:'active_tab_missing'};
  if(message.expected_url&&collectionUrl(message.expected_url).key!==collectionUrl(tab.url).key)return {ok:false,code:'requested_product_not_active'};
  const stored=await chrome.storage.local.get(['dataset','collection_session','product_archives']);
 const selected=selectProductState(tab,stored);
  const {dataset,collection_session:previousSession}=selected;let session;try{session=message.type==='reader_resume_session'?resumeSession(tab,dataset,previousSession,{auto:message.auto===true}):createSession(tab,dataset,{mode:message.mode,auto:message.auto===true,previousSession});}catch(e){return {ok:false,code:'session_setup_required',message:e.message};}
  // Archive and select atomically; on quota failure do not remove or reset existing data.
  await chrome.storage.local.set({...selected,collection_session:session});
  if(session.auto&&!await installObserver(tab.id))return {ok:false,code:'watch_permission_required'};
  return capture(tab.id,!session.auto,message.context||'view-1',message.type==='reader_start_session'?'start':'resume');
 }
 if(message.type==='reader_capture_session'){
  const {collection_session:s}=await chrome.storage.local.get('collection_session');if(!s)return {ok:false,code:'session_not_active'};
  const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
  if(tab?.id!==s.tab_id)return {ok:false,code:'requested_product_not_active'};
  return capture(s.tab_id,true,message.context);
 }
 if(message.type==='reader_dom_changed'){
  const {collection_session:s}=await chrome.storage.local.get('collection_session');
  if(!s?.auto||!s.enabled||sender.tab?.id!==s.tab_id||sender.frameId!==undefined&&sender.frameId!==0)return {ok:false,code:'watch_not_active'};
  return capture(s.tab_id,false,null,'dom_changed');
 }
 if(message.type==='reader_stop_session'){
  const {collection_session:s,dataset}=await chrome.storage.local.get(['collection_session','dataset']);
  if(s)await chrome.storage.local.set({collection_session:{...s,enabled:false,status:'user_stopped',watch_status:'stopped'}});
  if(dataset?.collection_progress){dataset.collection_progress.stop_reason='user_stopped';await chrome.storage.local.set({dataset});}
  if(s)try{await chrome.scripting.executeScript({target:{tabId:s.tab_id},func:()=>globalThis.__frdReviewWatch?.disconnect()});}catch{}
  return {ok:true};
 }
 return {ok:false,code:'unsupported_message'};
}
chrome.runtime.onMessage.addListener((message,sender,reply)=>{
 if(message?.type==='reader_start_ten_pages'){
  if(pageRun){reply({ok:false,code:'pagination_already_running'});return false;}
  pageRun={stopped:false};
  chain=chain.then(()=>startPageRun(message.expected_url,message.total_pages)).then(reply).catch(()=>reply({ok:false,code:'session_setup_required'})).finally(()=>{pageRun=null;});
  return true;
 }
 if(message?.type==='reader_stop_session'&&pageRun)pageRun.stopped=true;
 if(['reader_web_start','reader_web_state','reader_web_ack'].includes(message?.type))return handleWebMessage(message,sender,reply);
 if(!['reader_start_session','reader_resume_session','reader_capture_session','reader_dom_changed','reader_stop_session'].includes(message?.type))return false;
 chain=chain.then(()=>handle(message,sender)).then(reply).catch(()=>reply({ok:false,code:'session_operation_failed'}));return true;
});
chrome.tabs.onUpdated.addListener((tabId,change)=>{if(change.status!=='complete')return;chain=chain.then(async()=>{
 const {collection_session:s}=await chrome.storage.local.get('collection_session');if(!s?.enabled||!s.auto||s.tab_id!==tabId)return;
 let tab;try{tab=await chrome.tabs.get(tabId);}catch{
  await chrome.storage.local.set({collection_session:{...s,enabled:false,status:'product_tab_closed'}});
  return {ok:false,code:'product_tab_closed'};
 }
 let sameProduct=false;try{sameProduct=collectionUrl(tab.url).key===s.product_key;}catch{}
 if(!sameProduct){await chrome.storage.local.set({collection_session:{...s,enabled:false,status:'product_changed'}});return;}
 if(await installObserver(tabId))await capture(tabId,false,null,'document_reload');
}).catch(()=>{});return chain;});

// Local Web bridge requires a loopback HTTP origin, top frame and a tab grant.
function handleWebMessage(message,sender,reply){
 if(!['reader_web_start','reader_web_state','reader_web_ack'].includes(message?.type))return false;
 let allowed=false;try{const page=new URL(sender.tab?.url);allowed=page.protocol==='http:'&&['127.0.0.1','localhost'].includes(page.hostname)&&sender.frameId===0;}catch{}
 if(!allowed){reply({ok:false,code:'web_origin_denied'});return false;}
 chain=chain.then(async()=>{
  const {web_sync_grant:grant}=await chrome.storage.local.get('web_sync_grant');
  if(!grant||grant.tab_id!==sender.tab.id||grant.origin!==new URL(sender.tab.url).origin||grant.expires<Date.now())return {ok:false,code:'web_sync_permission_required'};
  if(message.type==='reader_web_start'){
   const page=collectionUrl(message.url);
   const tab=await chrome.tabs.create({url:page.url,active:true});
   const stored=await chrome.storage.local.get(['dataset','collection_session','product_archives']);
   const productTab={...tab,url:page.url};
 const selected=selectProductState(productTab,stored);
   const session=createSession(productTab,selected.dataset,{mode:message.mode,auto:true,previousSession:selected.collection_session});
   await chrome.storage.local.set({...selected,collection_session:session,web_sync_grant:{...grant,product_key:session.product_key}});
   if(tab.status==='complete'&&await installObserver(tab.id))await capture(tab.id,false,null,'web_start');
   return {ok:true,url:page.url};
  }
  if(message.type==='reader_web_ack'){
   if(collectionUrl(message.url).key!==grant.product_key)return {ok:false,code:'product_not_approved'};
   await chrome.storage.local.set({web_delivery:{at:new Date().toISOString(),ok:message.ok===true,count:message.count||0}});return {ok:true};
  }
  const state=await chrome.storage.local.get(['dataset','collection_session','web_delivery']);
  if(state.collection_session?.product_key!==grant.product_key)return {ok:false,code:'product_not_approved'};
  return {ok:true,...state};
 }).then(reply).catch(()=>reply({ok:false,code:'reader_bridge_failed'}));return true;
}
