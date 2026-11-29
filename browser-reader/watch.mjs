// Self-contained: Chrome serializes this function into the authorized isolated tab world.
// Observe only already-loaded DOM; no navigation, requests, credentials or endpoint calls.
export function watchVisibleReviews(){
 if(globalThis.__frdReviewWatch)globalThis.__frdReviewWatch.disconnect();
 let disconnected=false,timer=null,previous=null,inFlight=false,dirty=false;
 const signature=()=>{
  // Same card boundaries already used by capture.js; do not require an ID merely to detect DOM changes.
  const selectors='.shopee-product-comment-list > *,.shopee-product-rating,.mod-reviews .item,[data-e2e="review-item"],[data-testid="review-item"],[data-testid="product-review-item"],[data-review-id],[data-review-rate-id]';
  const cards=[...new Set(document.querySelectorAll(selectors))].filter(n=>n.getClientRects().length).slice(0,200);
  // IDs can arrive BEFORE review text, images or rating. Changes to those must retry extraction.
  return JSON.stringify(cards.map(n=>[n.getAttribute('data-cmtid')||n.getAttribute('data-review-id')||n.getAttribute('data-review-rate-id')||null,
   (n.innerText||'').trim().slice(0,6000),n.getAttribute('data-rating'),
   [...n.querySelectorAll('[aria-label]')].slice(0,10).map(x=>x.getAttribute('aria-label')),
   [...n.querySelectorAll('img,video,video source')].slice(0,12).map(x=>x.getAttribute('src')||x.getAttribute('data-src'))]).sort((a,b)=>String(a[0]).localeCompare(String(b[0]))));
 };
 const flush=()=>{
  timer=null;if(disconnected)return;
  if(inFlight){dirty=true;return;}
  const next=signature();if(next===previous)return;
  // Mark acknowledged only after the worker accepts delivery. Its persisted ID merge is authoritative.
  const sent=next;inFlight=true;
  Promise.resolve(chrome.runtime.sendMessage({type:'reader_dom_changed'})).then(reply=>{
   if(disconnected)return;
   if(reply?.ok)previous=sent;
   else if(['watch_not_active','product_changed','session_not_active'].includes(reply?.code))disconnect();
  }).catch(()=>disconnect()).finally(()=>{
   inFlight=false;if(dirty){dirty=false;schedule();}
  });
 };
 // A bounded debounce: continuous unrelated page mutations must not postpone reads forever.
 const schedule=()=>{if(!disconnected&&timer===null)timer=setTimeout(flush,800);};
 const observer=new MutationObserver(schedule);
 function disconnect(){disconnected=true;observer.disconnect();if(timer!==null)clearTimeout(timer);timer=null;}
 observer.observe(document.documentElement,{subtree:true,childList:true,characterData:true,attributes:true,
  attributeFilter:['data-cmtid','data-review-id','data-review-rate-id','data-rating','aria-label','class','style','src','data-src']});
 globalThis.__frdReviewWatch={disconnect};
 // Covers DOM changes between initial extraction and observer attachment, and restored documents.
 schedule();
 return {attached:true};
}
