import {collectionUrl} from './session.mjs';
import { mergeCaptures } from './merge.mjs';
const message=document.getElementById('message'),capture=document.getElementById('capture'),exportButton=document.getElementById('export');
const pageInput=document.getElementById('page-context');
let sessionSettingsRestored=false,tabInitialized=false,activeProductKey=null;
async function useActiveProduct(){
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
 if(!tab?.url)throw Error('Mở trang sản phẩm rồi bấm tiện ích trên đúng tab.');
 const page=collectionUrl(tab.url);activeProductKey=page.key;
 const input=document.getElementById('product-url');if(input)input.value=page.url;
 return page;
}
function status(text){const panel=document.getElementById('collection-status');if(panel)panel.textContent=text;}
function sessionStatus(session,dataset){
 const count=dataset?.reviews?.length||0;
 if(activeProductKey&&session?.product_key&&activeProductKey!==session.product_key)return `Bạn đang mở sản phẩm khác. ${count} review trước vẫn được giữ riêng. Bấm Bắt đầu để thu trên tab hiện tại; không trộn dữ liệu.`;
 if(!session)return `Chưa bật thu thập tự động. Đang lưu ${count} review. Bấm Bắt đầu thu thập.`;
 const active=session.enabled&&session.auto&&session.watch_status==='attached';
 let text=session.pagination?.status==='running'?`ĐANG TỰ CHUYỂN TRANG • Đã lưu ${count} review.`:
  active?`ĐÃ BẬT THEO DÕI • Đã lưu ${count} review / mục tiêu ${session.target}.`:
  session.status==='user_stopped'?`ĐÃ DỪNG • Giữ nguyên ${count} review. Bấm Tiếp tục để đọc thêm.`:
  `CHƯA THU TỰ ĐỘNG • Đang giữ ${count} review. Trạng thái: ${session.status}.`;
 if(active)text+='\nĐóng popup rồi bấm trang 2 trong phần đánh giá của sàn. Tiện ích chờ review mới; không tự chuyển trang.';
 if(session.status==='product_changed'||session.status==='product_tab_closed')text+='\nMở lại đúng trang sản phẩm rồi bấm Tiếp tục. Nếu sàn đang xác minh, chờ bình luận hiện trên trang trước.';
 if(session.status==='capture_permission_or_storage_error')text+='\nChrome chưa cho đọc tab hoặc không lưu được batch. Kiểm tra quyền truy cập trang của Reader và thử Tiếp tục. Nếu bộ nhớ đầy, xuất JSON trước khi bắt đầu batch mới.';
 if(session.pagination){
  const {pages,targetPages,totalPages,status:progress}=session.pagination;
  const labels={running:'đang thu',complete:'đã hoàn tất',last_page:'đã đến trang cuối',
   page_did_not_change:'danh sách chưa đổi sau khi chuyển trang',pagination_unavailable:'chưa nhận diện được nút trang tiếp theo',
   no_visible_reviews:'chưa có bình luận hiển thị',product_changed:'trang sản phẩm đã thay đổi',
   user_stopped:'đã dừng',target_reached:'đã đạt giới hạn bản lưu',
   capture_permission_or_storage_error:'không đọc hoặc lưu được trên tab sản phẩm'};
  text+=`\nTự thu: ${pages}/${targetPages??10} trang · ${labels[progress]||progress}${totalPages===null?' · chưa biết tổng số trang':totalPages?' · tổng '+totalPages+' trang':''}`;
 }
 const last=session.last_capture;
 if(last)text+=`\nLần kiểm tra cuối: đọc ${last.extracted_reviews}; thêm ${last.new_reviews}; tổng ${last.stored_reviews}.`;
 if(last?.error_code)text+=`\nTrạng thái đọc: ${last.error_code} · ứng viên DOM: ${last.visible_candidates??'chưa biết'}. Nếu review đã hiện, gửi dòng này để kiểm tra parser.`;
 if(session.status==='waiting_for_visible_dom')text+='\nĐang chờ nội dung bình luận hiển thị trong DOM; không yêu cầu ID nguồn.';
 if(session.status==='watch_permission_required')text+='\nMở đúng tab sản phẩm rồi bấm Tiếp tục để gắn lại theo dõi.';
 return text;
}
async function show(){
 if(!tabInitialized){tabInitialized=true;try{await useActiveProduct();}catch{}}
 const {dataset,collection_session:session}=await chrome.storage.local.get(['dataset','collection_session']);exportButton.disabled=!dataset?.reviews?.length;status(sessionStatus(session,dataset));
 if(session&&!sessionSettingsRestored){const mode=document.getElementById('collection-mode');if(mode)mode.value=session.mode||'first_1000';sessionSettingsRestored=true;}
 if(session)message.textContent=`Phiên: ${session.status}; observer: ${session.watch_status||'chưa gắn'}; mục tiêu ${session.target} bản thực nhận. Tự đọc theo ID: ${session.auto?'bật':'tắt'}.`;
 if(dataset){
  const p=dataset.collection_progress;
  message.textContent=`Đã lưu ${dataset.reviews.length} review trong batch này. Chỉ là mẫu đã tải, không phải toàn bộ đánh giá.`;
  if(p)message.textContent+=`\nLần đọc này: thấy ${p.latest_visible_reviews}; thêm ${p.latest_new_reviews}; trùng ID nguồn ${p.latest_duplicate_source_ids}; khớp bản đã đọc trong cùng mốc ${p.latest_same_view_matches}.\nCó dữ liệu kiểm tra: ${p.usable_for_rules??'chưa thống kê'}; có sao: ${p.rating_records??'chưa thống kê'}. Tổng sàn: chưa xác minh.\nĐã đọc ${p.captures} lần; ${p.declared_views} mốc trang/nhóm do bạn khai báo.`;
  if(p?.latest_read_method==='embedded_jsonld')message.textContent+='\nĐang đọc JSON-LD nhúng, không phải review DOM đang hiển thị. Đổi trang không chứng minh JSON-LD có dữ liệu mới; cần đối chiếu card DOM nếu số không tăng.';
  if(p?.latest_new_reviews===0&&!session?.auto)message.textContent+='\nChưa có bản mới: nếu đã chuyển trang thật sự và review thiếu ID, cập nhật số trang/nhóm trước khi đọc. Không đổi mốc chỉ để tăng số lượng.';
  if(dataset.truncated)message.textContent+=`\n${session?`Phiên có mục tiêu ${session.target}; vùng đọc mỗi lần tối đa 200 DOM.`:`Batch có giới hạn 200.`} Lần này có ${p?.unsaved_due_to_limit??0} bản đã đọc nhưng chưa còn chỗ lưu; ${p?.unprocessed_visible_candidates??0} container vượt vùng đọc, chưa biết nội dung hợp lệ. Xuất JSON rồi bắt đầu batch mới và đọc phần chưa lưu.`;
  if(pageInput&&dataset.current_capture_context&&dataset.current_capture_context!=='view-0')pageInput.value=dataset.current_capture_context.replace('view-','');
  if(dataset.reader_counts)message.textContent+=`\nDOM lần gần nhất: ${dataset.reader_counts.visible_candidates} ứng viên; trùng ID trong DOM đã bỏ: ${dataset.reader_counts.duplicate_source_nodes??0}; card nhiều vùng nội dung chưa rõ: ${dataset.reader_counts.ambiguous_bodies??0}.`;
  if(dataset.reader_metadata){const q=dataset.reader_metadata;message.textContent+=`\nBatch đọc gần nhất: ID nguồn ${q.source_ids}; rating ${q.ratings}; ngày ${q.dates}; author ID ${q.author_ids}. Thiếu trường không tự suy đoán.`;}
  if(session)message.textContent+=`\nPhiên: ${session.status}; observer: ${session.watch_status||'chưa gắn'}; mục tiêu ${session.target}. ${session.auto&&session.enabled&&session.watch_status==='attached'?'Theo dõi đã bật; đóng popup rồi chuyển trang đánh giá bằng giao diện sàn.':'Phiên chưa theo dõi; xem trạng thái phía trên.'} Mốc tự phát hiện là nhóm ID, không khẳng định số trang. Tổng nguồn chưa biết thì không tính độ phủ.`;
  if(session?.status==='waiting_for_visible_dom')message.textContent+='\nĐang chờ DOM có nội dung review. Chưa tăng số lượng; không dùng JSON-LD thay trang đánh giá mới.';
  if(session?.status==='watch_permission_required')message.textContent+='\nChưa gắn được theo dõi trên tab. Mở đúng tab sản phẩm rồi bấm Tiếp tục để cấp lại quyền; dữ liệu cũ vẫn giữ.';
  if(dataset.merge_warning)message.textContent+='\n'+dataset.merge_warning;
 }
 return dataset;
}
capture.addEventListener('click',async()=>{capture.disabled=true;message.textContent='Đang đọc phần bình luận đã tải…';try{
 const number=Number(pageInput?.value||1);
 if(!Number.isInteger(number)||number<1||number>999999)throw new Error('Số trang/nhóm phải từ 1 đến 999999.');
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
 if(!Number.isInteger(tab?.id))throw new Error('Không xác định được tab Chrome đang hoạt động [active_tab_missing]. Chưa inject hoặc sửa dữ liệu.');
 const {collection_session:session}=await chrome.storage.local.get('collection_session');
 if(session&&chrome.runtime){if(session.tab_id!==tab.id)throw new Error('Phiên đang gắn tab khác. Mở đúng tab phiên hoặc xuất dữ liệu trước khi đổi sản phẩm.');const value=await chrome.runtime.sendMessage({type:'reader_capture_session',context:`view-${number}`});await show();if(!value?.ok)message.textContent+='\n'+(value?.code||value?.status||'Không đọc được phiên');return;}
 const results=await chrome.scripting.executeScript({target:{tabId:tab.id},func:captureVisibleReviews});
 if(results[0]?.frameId!==undefined&&results[0].frameId!==0)throw new Error('Kết quả không thuộc document chính [unexpected_frame]. Chưa lưu dữ liệu mới.');
 const next=results[0]?.result;
 if(tab.url&&next?.url){const expected=new URL(tab.url),observed=new URL(next.url);if(expected.origin!==observed.origin||expected.pathname!==observed.pathname)throw new Error('Trang đã thay đổi giữa lúc chọn tab và đọc [document_changed]. Chưa gộp dữ liệu.');}
 if(next?.reader_error){const problem=next.reader_error,counts=problem.counts;
  const detail=counts?` Container hiển thị: ${counts.visible_candidates}; có vùng nội dung: ${counts.content_nodes}; vùng rỗng: ${counts.empty_nodes}; card nhiều vùng nội dung chưa rõ: ${counts.ambiguous_bodies??0}.`:'';
  const selectors=counts?.selector_counts?.map(x=>`${x.selector}: khớp ${x.matched}, hiển thị ${x.visible}`).join('; ');
  const listDetail=counts?.shopee_lists?`\nDanh sách Shopee: ${counts.shopee_lists}; phần tử con ứng viên: ${counts.shopee_direct_children} (chưa xác minh số review).`:'';
  throw new Error(`${problem.message} [${problem.code}]${detail}${listDetail}${selectors?'\n'+selectors:''}`);}
 if(!next?.reviews?.length)throw new Error('Không nhận được kết quả hợp lệ từ content script [injection_result_missing]. Chưa lưu dữ liệu mới.');
 const {dataset:old}=await chrome.storage.local.get('dataset');
 if(old?.reviews?.length&&!old.reader_batch_id)throw new Error('Bản lưu tiện ích là định dạng cũ. Xuất JSON cũ trước, bấm Batch mới rồi thu thập lại để nghiệm thu nhiều trang. Dữ liệu cũ chưa bị thay đổi.');
 const merged=mergeCaptures(old,next,{context:`view-${number}`});await chrome.storage.local.set({dataset:merged});await show();
}catch(e){message.textContent=e.message||'Không đọc được trang. Mở trang sản phẩm trong Chrome rồi thử lại.';}finally{capture.disabled=false;}});
exportButton.addEventListener('click',async()=>{const saved=await show();if(!saved)return;const {collection_session:s}=await chrome.storage.local.get('collection_session');const data=s?{...saved,reader_session:{mode:s.mode,target:s.target,auto:s.auto,enabled:s.enabled,status:s.status,watch_status:s.watch_status||null,last_capture:s.last_capture||null,pagination:s.pagination||null}}:saved;const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='reviews-'+data.platform+'-'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);message.textContent='Đã tạo file. Giữ nguyên batch để đọc thêm, hoặc bắt đầu batch mới sau khi đã lưu file. Web/Flutter có thể gộp nhiều JSON cùng sản phẩm.';});
document.getElementById('stop').addEventListener('click',async()=>{if(chrome.runtime)await chrome.runtime.sendMessage({type:'reader_stop_session'});const {dataset}=await chrome.storage.local.get('dataset');if(!dataset?.collection_progress)return;dataset.collection_progress.stop_reason='user_stopped';await chrome.storage.local.set({dataset});await show();message.textContent+='\nBạn đã dừng batch; dữ liệu được giữ để xuất JSON.';});
document.getElementById('clear').addEventListener('click',async()=>{if(!confirm('Chỉ bắt đầu batch mới sau khi bạn đã lưu file JSON. Xóa bản thu thập trong tiện ích và tiếp tục?'))return;if(chrome.runtime)await chrome.runtime.sendMessage({type:'reader_stop_session'});await chrome.storage.local.remove('collection_session');await chrome.storage.local.remove('dataset');message.textContent='Đã bắt đầu batch mới; dữ liệu JSON đã xuất không bị xóa.';exportButton.disabled=true;});show();
document.getElementById('open-product')?.addEventListener('click',async()=>{try{const page=collectionUrl(document.getElementById('product-url').value.trim());await chrome.tabs.create({url:page.url});message.textContent='Mở Đánh giá trên tab sản phẩm mới, bấm tiện ích rồi Bắt đầu phiên để cấp activeTab cho đúng trang.';}catch(e){message.textContent=e.message;}});
async function runSession(type){
 const button=document.getElementById(type==='reader_start_session'?'start-session':'resume-session');
 if(button)button.disabled=true;status('ĐANG BẮT ĐẦU… Đọc review hiện tại và bật theo dõi trang tiếp theo.');
 try{
  const active=await useActiveProduct();
  const result=await chrome.runtime.sendMessage({type,expected_url:active.url,mode:document.getElementById('collection-mode').value,auto:true,context:`view-${Number(pageInput.value||1)}`});
  await show();
  if(!result?.ok){const error=result?.message||result?.code||result?.status||'Chưa nhận được xác nhận từ worker';status('CHƯA BẮT ĐẦU ĐƯỢC: '+error+'\nDữ liệu đã lưu vẫn giữ nguyên.');message.textContent+='\n'+error;}
 }catch(e){status('CHƯA BẮT ĐẦU ĐƯỢC: '+(e.message||'Chưa kết nối worker. Reload tiện ích rồi thử lại.')+' Dữ liệu cũ được giữ.');}
 finally{if(button)button.disabled=false;}
}
document.getElementById('collect-ten-pages')?.addEventListener('click',async()=>{
 const autoStatus=document.getElementById('auto-page-status');
 const button=document.getElementById('collect-ten-pages');
 button.disabled=true;
 try{
  const page=await useActiveProduct();
  if(page.platform!=='shopee')throw Error('Tự thu theo tỷ lệ trang hiện dành cho Shopee.');
  const totalInput=document.getElementById('review-total-pages').value.trim();
  const totalPages=totalInput?Number(totalInput):null;
  if(totalPages!==null&&(!Number.isSafeInteger(totalPages)||totalPages<1))throw Error('Nhập tổng số trang là số nguyên dương.');
  autoStatus.textContent='Đang khởi động tự chuyển trang…';
  const result=await chrome.runtime.sendMessage({type:'reader_start_ten_pages',expected_url:page.url,total_pages:totalPages});
  await show();
  if(!result?.ok)autoStatus.textContent=`${result?.code==='target_reached'?'Sản phẩm đã có ít nhất 1.000 bình luận trong bản lưu.':result?.code||'Chưa bắt đầu được phiên.'}`;
  else autoStatus.textContent='Xem số trang đã tự đọc trong trạng thái phiên bên dưới.';
 }catch(error){autoStatus.textContent=error.message;}
 finally{button.disabled=false;}
});
document.getElementById('start-session')?.addEventListener('click',()=>runSession('reader_start_session'));
document.getElementById('resume-session')?.addEventListener('click',()=>runSession('reader_resume_session'));
chrome.storage.onChanged?.addListener((changes,area)=>{if(area==='local'&&(changes.dataset||changes.collection_session))show();});

chrome.storage.local.get('web_delivery').then(({web_delivery:d})=>{if(d)document.getElementById('message').textContent+=`\nWeb: ${d.ok?'Web xác nhận đã lưu DB':'chưa đồng bộ / gửi lỗi'} ${d.count} review · ${d.at}`;});

document.getElementById('allow-web').addEventListener('click',async()=>{
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
 let origin;try{origin=new URL(tab.url).origin;}catch{}
 if(!origin||!/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(origin)){message.textContent='Mở tab FRD Market trên localhost, bấm tiện ích rồi cho phép.';return;}
 const {collection_session:s}=await chrome.storage.local.get('collection_session');
 await chrome.storage.local.set({web_sync_grant:{tab_id:tab.id,origin,product_key:s?.product_key||null,expires:Date.now()+7200000}});
 message.textContent='Đã cho phép đúng tab Web này. Chỉ dùng Web dự án tin cậy; tab này có thể nhận review của phiên đã chọn. Chưa ghi PostgreSQL.';
});
document.getElementById('revoke-web').addEventListener('click',async()=>{await chrome.storage.local.remove('web_sync_grant');message.textContent='Đã ngừng chia sẻ; dữ liệu Reader vẫn giữ.';});
