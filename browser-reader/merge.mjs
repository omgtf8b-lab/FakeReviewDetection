function originalId(row) {
  const value=Object.hasOwn(row,'source_review_id')?row.source_review_id:/^(visible|local|page)-/.test(String(row.id))?null:row.id;
  return value===null||value===undefined||!String(value).trim()?null:String(value);
}
function evidenceKey(row){return JSON.stringify([row.author_id??null,row.text??'',row.created_at??null,row.rating??null,row.images??[],row.videos??[]]);}
function usableForRules(row){
 const text=String(row.text||'').trim();
 const meaningful=text&&!/^[\p{L}\p{N}_\s/–-]{1,40}:$/u.test(text);
 const image=(row.images||[]).some(url=>{
  const m=String(url).split(/[?#]/)[0].match(/[-_](\d{1,3})[-_](\d{1,3})\.(?:png|gif|webp)$/i);
  return !(m&&Number(m[1])>0&&Number(m[1])<=32&&Number(m[2])>0&&Number(m[2])<=32);
 });
 return Boolean(meaningful||image||row.videos?.length);
}
export function productKey(data){
 try{
  const u=new URL(data.url),p=u.pathname;
  const m=data.platform==='shopee'?(p.match(/\/product\/(\d+)\/(\d+)/)||p.match(/-i\.(\d+)\.(\d+)/)):
   data.platform==='lazada'?p.match(/-i(\d+)/):p.match(/\/(?:pdp|product|view\/product)\/(?:[^/]+\/)?(\d+)(?:\/|$)/);
  return m?JSON.stringify([data.platform,...m.slice(1)]):JSON.stringify([data.platform,u.hostname,p]);
 }catch{return JSON.stringify([data.platform,data.url]);}
}
export function mergeCaptures(previous,next,options={}){
 const cap=Number.isInteger(options.maxReviews)&&options.maxReviews>=1&&options.maxReviews<=20000?options.maxReviews:200;
 const same=Boolean(previous&&productKey(previous)===productKey(next));
 if(same&&previous.reader_content_method&&next.reader_content_method&&previous.reader_content_method!==next.reader_content_method&&previous.reviews.some(r=>originalId(r)===null))throw new Error('Phương pháp đọc đổi giữa DOM và JSON-LD khi thiếu ID. Giữ bản cũ; chờ DOM tải xong để đọc lại, hoặc xuất JSON trước khi bắt đầu batch mới.');
 const requestedContext=/^view-\d{1,6}$/.test(options.context||'')?options.context:'view-1';
 const context=next.reader_content_method==='embedded_jsonld'?'view-0':requestedContext;
 const batchId=same&&previous.reader_batch_id?previous.reader_batch_id:(next.reader_batch_id||crypto.randomUUID());
 const result=[],sourceIds=new Set(),missingCounts=new Map();let serial=0;
 for(const raw of same?previous.reviews||[]:[]){
  const match=String(raw.reader_record_key||'').match(/^record-(\d+)$/);if(match)serial=Math.max(serial,Number(match[1]));
 }
 const stamp=raw=>({...raw,source_review_id:originalId(raw),reader_batch_id:batchId,
  reader_record_key:raw.reader_record_key||`record-${++serial}`,capture_context:raw.capture_context||'view-1'});
 for(const raw of same?previous.reviews||[]:[]){
  const row=stamp(raw);result.push(row);
  if(row.source_review_id!==null)sourceIds.add(row.source_review_id);
  else {const key=JSON.stringify([row.capture_context,evidenceKey(row)]);missingCounts.set(key,(missingCounts.get(key)||0)+1);}
 }
 const occurrence=new Map();let added=0,sourceDuplicates=0,sameViewMatches=0,unsaved=0;
 for(const raw of next.reviews||[]){
  const source=originalId(raw);
  if(source!==null&&sourceIds.has(source)){sourceDuplicates++;continue;}
  if(source===null){
   const key=JSON.stringify([context,evidenceKey(raw)]),count=(occurrence.get(key)||0)+1;occurrence.set(key,count);
   if(count<=(missingCounts.get(key)||0)){sameViewMatches++;continue;}
  }
  if(result.length>=cap){unsaved++;continue;}
  const row=stamp({...raw,source_review_id:source,reader_record_key:null,capture_context:context});result.push(row);added++;
  if(source!==null)sourceIds.add(source);
 }
 const captures=(same?(previous.capture_batches||1):0)+1;
 const log=same?[...(previous.capture_log||[])]:[];
 const reason=unsaved||next.truncated?'batch_limit':added===0?'no_new_records':'waiting_for_user_navigation';
 log.push({capture_no:captures,context,captured_at:next.captured_at||new Date().toISOString(),
  read_method:next.reader_content_method||null,visible_reviews:(next.reviews||[]).length,added,duplicate_source_ids:sourceDuplicates,same_view_matches:sameViewMatches,
  stored_in_batch:result.length,unsaved_due_to_limit:unsaved,stop_reason:reason});
 const retained=log.slice(-128),missing=result.filter(r=>r.source_review_id===null).length;
 return {...next,reviews:result,reader_batch_id:batchId,current_capture_context:context,capture_batches:captures,
  first_captured_at:same?previous.first_captured_at||previous.captured_at:next.captured_at,
  capture_log:retained,capture_log_omitted:(same?previous.capture_log_omitted||0:0)+Math.max(0,log.length-128),
  collection_progress:{captures,declared_views:new Set(result.filter(r=>r.capture_context!=='view-0').map(r=>r.capture_context)).size,
   unprocessed_visible_candidates:next.reader_content_method==='visible_dom'?Math.max(0,(next.reader_counts?.visible_candidates||0)-200):0,
   latest_read_method:next.reader_content_method||null,latest_visible_reviews:(next.reviews||[]).length,latest_visible_candidates:next.reader_counts?.visible_candidates??null,
   latest_new_reviews:added,latest_duplicate_source_ids:sourceDuplicates,latest_same_view_matches:sameViewMatches,
   stored_in_batch:result.length,usable_for_rules:result.filter(usableForRules).length,
   rating_records:result.filter(r=>typeof r.rating==='number'&&r.rating>=1&&r.rating<=5).length,unsaved_due_to_limit:unsaved,stop_reason:reason},
  missing_source_ids:missing,truncated:Boolean(next.truncated||(same&&previous.truncated)||unsaved),
  merge_policy:'source_ids_global; missing_ids_max_multiplicity_per_user_declared_view; local_record_keys_are_not_source_ids',
  merge_warning:missing?'Thiếu ID nguồn: mốc trang/nhóm do bạn khai báo, chưa xác minh danh tính. Giữ nguyên mốc khi đọc lặp; chỉ đổi mốc sau khi chuyển sang nhóm review mới.':null};
}