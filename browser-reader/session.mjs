import {mergeCaptures,productKey} from './merge.mjs';
export function collectionUrl(value){
 const u=new URL(value);if(u.protocol!=='https:'||u.username||u.password||u.port)throw Error('Dùng URL sản phẩm HTTPS của ba sàn được hỗ trợ.');
 const under=d=>u.hostname===d||u.hostname.endsWith('.'+d);
 const platform=under('shopee.vn')?'shopee':under('lazada.vn')?'lazada':under('tiktok.com')||under('tiktokshop.com')?'tiktok_shop':null;
 const valid=platform==='shopee'?/(-i\.\d+\.\d+|\/product\/\d+\/\d+)/.test(u.pathname):platform==='lazada'?/-i\d+/.test(u.pathname):platform==='tiktok_shop'&&/\/(pdp|product|view\/product)\//.test(u.pathname);
 if(!valid)throw Error('Mở link chi tiết sản phẩm Shopee, Lazada hoặc TikTok Shop.');
 u.search='';u.hash='';return {url:u.href,platform,key:productKey({url:u.href,platform})};
}
const SESSION_RECORD_LIMIT=20000;
const collectionTarget=session=>session.target===1000?SESSION_RECORD_LIMIT:session.target;

export function createSession(tab,dataset,{mode='first_1000',auto=false,previousSession=null}={}){
 const page=collectionUrl(tab.url);
 if(dataset?.reviews?.length&&productKey(dataset)!==page.key)throw Error('Đang giữ review sản phẩm khác. Xuất dữ liệu trước khi bắt đầu phiên mới.');
 if(dataset?.reviews?.length&&!dataset.reader_batch_id)throw Error('Xuất dữ liệu Reader cũ rồi bắt đầu batch mới trước khi dùng phiên tự động.');
 const prior=previousSession?.product_key===page.key?previousSession:null;
 const storedViews=(dataset?.reviews||[]).map(r=>Number(r.capture_context?.replace('view-',''))).filter(n=>Number.isInteger(n)&&n>=1);
 return {tab_id:tab.id,product_key:page.key,url:page.url,platform:page.platform,target:SESSION_RECORD_LIMIT,mode,auto,enabled:true,status:'waiting_for_user_navigation',view:Math.max(1,prior?.view||0,...storedViews),view_signatures:{...(prior?.view_signatures||{})},started_at:new Date().toISOString()};
}
export function resumeSession(tab,dataset,session,{auto=session?.auto}={}){
 if(!session||dataset?.reviews?.length&&!dataset.reader_batch_id)throw Error('Chưa có phiên tương thích để tiếp tục; bấm Bắt đầu.');
 const page=collectionUrl(tab.url);
 if(page.key!==session.product_key||dataset?.reviews?.length&&productKey(dataset)!==session.product_key)throw Error('Mở đúng sản phẩm của phiên đã lưu trước khi tiếp tục.');
 if((dataset?.reviews?.length||0)>=collectionTarget(session))throw Error('Đã đạt mục tiêu phiên. Xuất dữ liệu trước khi bắt đầu batch mới.');
 return {...session,target:collectionTarget(session),tab_id:tab.id,auto:Boolean(auto),enabled:true,status:'waiting_for_user_navigation',last_error:null,resumed_at:new Date().toISOString()};
}
export function advanceSession(session,previous,next,{manual=false,context=null,maxReviews=session?collectionTarget(session):SESSION_RECORD_LIMIT}={}){
 if(!session?.enabled&&!manual)return {session,dataset:previous};
 if(!next.reader_error&&(!Array.isArray(next.reviews)||!next.reviews.length))return {session:{...session,status:'no_accessible_reviews'},dataset:previous};
 if(next.reader_error)return {session:{...session,status:next.reader_error.code,last_error:next.reader_error.code},dataset:previous};
 if(productKey(next)!==session.product_key)return {session:{...session,enabled:false,status:'product_changed'},dataset:previous};
 const ids=next.reviews.map(r=>r.source_review_id).filter(x=>typeof x==='string'&&x.trim());
 if(!manual&&next.reader_content_method!=='visible_dom')return {session:{...session,status:'waiting_for_visible_dom'},dataset:previous};
 const known=new Set((previous?.reviews||[]).map(r=>r.source_review_id).filter(Boolean));
 const addedIds=ids.filter(x=>!known.has(x));const signature=JSON.stringify([...new Set(ids)].sort());
 const views={...(session.view_signatures||{})};
 let view=session.view||1;
 if(manual&&context&&/^view-[1-9]\d{0,5}$/.test(context)&&ids.length!==next.reviews.length)view=Number(context.slice(5));
 else if(Object.hasOwn(views,signature))view=views[signature];
 else if(addedIds.length&&previous?.reviews?.length)view=Math.max(view,...Object.values(views),0)+1;
 if(ids.length===next.reviews.length)views[signature]=view;
 const dataset=mergeCaptures(previous,next,{context:`view-${view}`,maxReviews});
 const reached=dataset.reviews.length>=maxReviews;
 if(reached)dataset.collection_progress.stop_reason='target_reached';
 dataset.collection_progress.view_basis=ids.length===next.reviews.length?'source_id_set_change':manual?'user_declared':'content_only_context_uncertain';
 if(ids.length!==next.reviews.length)dataset.merge_warning='Đang thu theo nội dung vì thiếu ID nguồn. Khi chưa biết ranh giới trang, nội dung giống hệt có thể thuộc các review khác nhau; số bản ghi không phải số người độc lập. Có thể khai báo mốc trang trong popup nếu cần giữ riêng các review giống nhau ở hai trang.';
 return {dataset,session:{...session,target:collectionTarget(session),view,view_signatures:views,enabled:session.enabled&&!reached,status:reached?'target_reached':'waiting_for_user_navigation',last_error:null,updated_at:new Date().toISOString()}};
}


// Only used after an explicit Start/Resume on the active product. No cross-product merge.
export function selectProductState(tab,state){
 const key=collectionUrl(tab.url).key,current=state.dataset;
 const archives={...(state.product_archives||{})};
 if(current&&productKey(current)===key)return {dataset:current,collection_session:state.collection_session,product_archives:archives};
 if(current?.reviews?.length){
  const oldKey=productKey(current);
  archives[oldKey]={dataset:current,collection_session:state.collection_session?.product_key===oldKey?state.collection_session:null};
 }
 const saved=archives[key];
 return {dataset:saved?.dataset||null,collection_session:saved?.collection_session||null,product_archives:archives};
}
