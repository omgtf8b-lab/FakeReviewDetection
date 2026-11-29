async function captureVisibleReviews() {
 let readerStage='url_validation', readerCounts=null, readerPlatform=null;
 try {
 const u=new URL(location.href),host=u.hostname;
 const under=d=>host===d||host.endsWith('.'+d);
 const platform=under('shopee.vn')?'shopee':under('lazada.vn')?'lazada':under('tiktok.com')||under('tiktokshop.com')?'tiktok_shop':null;
 readerPlatform=platform;
 if(!platform)throw new Error('Chỉ hỗ trợ trang sản phẩm Shopee Việt Nam, Lazada Việt Nam hoặc TikTok Shop.');
 const product=platform==='shopee'?/(-i\.\d+\.\d+|\/product\/\d+\/\d+)/.test(u.pathname):platform==='lazada'?/-i\d+/.test(u.pathname):/\/(pdp|product|view\/product)\//.test(u.pathname);
 if(!product)throw new Error('Mở trang chi tiết sản phẩm trước khi thu thập.');
 readerStage='dom_read';
 const read=function(){
const platform=arguments[0], limit=arguments[1];
const selectors={
  shopee:['.shopee-product-comment-list > [data-cmtid]','.shopee-product-rating','[data-testid="review-item"]'],
  lazada:['.mod-reviews .item','[data-testid="review-item"]'],
  tiktok_shop:['[data-e2e="review-item"]','[data-testid="review-item"]','[data-testid="product-review-item"]']
};
const contentSelectors={
 shopee:['.shopee-product-rating__content','[data-testid="review-content"]'],
 lazada:['.item-content-main-content-reviews-item > span','.content','[data-testid="review-content"]'],
 tiktok_shop:['[data-e2e="review-content"]','[data-testid="review-content"]']
};
const selectorCounts=selectors[platform].map(selector=>({selector,matched:[...document.querySelectorAll(selector)].length,visible:[...document.querySelectorAll(selector)].filter(n=>n.getClientRects().length).length}));
const cleanSourceId=value=>{const v=String(value??'').trim();return v&&v.length<=150&&!/^0+$/.test(v)&&/^[A-Za-z0-9][A-Za-z0-9._:-]*$/.test(v)&&!/^(?:DA_AN|REDACTED|HIDDEN|NULL|NONE|UNKNOWN|UNDEFINED|TEXT_DA_AN)$/i.test(v)?v:null;};
const output=[],emittedSources=new Set();let contentNodes=0,emptyNodes=0,ambiguousBodies=0,duplicateSourceNodes=0;

const legacyNodes=[...new Set(selectors[platform].flatMap(selector=>[...document.querySelectorAll(selector)]))];
const shopeeLists=platform==='shopee'?[...document.querySelectorAll('.shopee-product-comment-list')]:[];
// Observed list boundary only. Children are candidates, NOT proven independent reviews.
const directChildren=[...new Set(shopeeLists.filter(n=>n.getClientRects().length).flatMap(n=>[...(n.children||[])]))];
const extraCandidates=directChildren.filter(child=>!legacyNodes.some(n=>n===child||child.contains?.(n)));
const candidates=[...new Set([...legacyNodes,...extraCandidates])];
const nodes=candidates.filter(node=>node.getClientRects().length&&!candidates.some(parent=>parent!==node&&parent.getAttribute('data-cmtid')!==null&&parent.contains?.(node)));
for(const node of nodes.slice(0,limit)){
 if(!node.getClientRects().length)continue;
 let content=null,groupText=null;
 const modernBody=platform==='shopee'?node.querySelector('.meQyXP .YNedDV'):null;
 const modernShopee=Boolean(modernBody);
 if(modernShopee){
  const bodies=[...node.querySelectorAll('.meQyXP .YNedDV')].filter(x=>x.getClientRects().length);
  if(bodies.length>1){ambiguousBodies++;continue;}
  content=bodies[0]||modernBody;
  if(!content||!content.getClientRects().length)continue;
 }

 if(platform==='lazada'){
  const groups=[...node.querySelectorAll('.item-content-main-content-reviews-item')]
   .filter(x=>x.getClientRects().length);
  const roots=groups.filter(x=>!groups.some(parent=>parent!==x&&parent.contains(x)));
  if(roots.length)groupText=roots.map(x=>(x.innerText||'').trim()).filter(Boolean).join('\n');
 }
 if(groupText===null&&!content){for(const selector of contentSelectors[platform]){content=node.querySelector(selector);if(content)break;}}
 if(!content&&groupText===null)continue;
 contentNodes++;
 const rawText=(groupText===null?content.innerText:groupText)||'';
 const labelOnly=/^[\p{L}\p{N}_\s/–-]{1,40}:$/u.test(rawText.trim());
 const text=labelOnly?'':rawText.trim().slice(0,5000);
 const author=node.querySelector('[data-user-id]');
 const date=node.querySelector('time,.shopee-product-rating__time,.top .date');
 const label=node.getAttribute('data-rating')||(modernShopee?node.querySelector('.d72He7 [aria-label]')?.getAttribute('aria-label'):node.querySelector('[aria-label*="out of 5"],[aria-label*="/5"]')?.getAttribute('aria-label'))||'';
 const match=String(label).trim().match(/^(?:rated\s+)?(\d+(?:\.\d+)?)(?:\s*(?:out of|\/)\s*5)?(?:\s*(?:stars?|sao))?$/i);
 const mediaRoot=modernShopee?node.querySelector('.rating-media-list'):node;
 const mediaAllowed=url=>{try{const u=new URL(url);return u.protocol==='https:'&&!u.username&&!u.password&&!/\[|\]|DA_AN|REDACTED|placeholder|loading|avatar/i.test(url);}catch{return false;}};
 const imageUrl=x=>modernShopee?[x.currentSrc,x.getAttribute('data-src'),x.src].find(mediaAllowed)||'':x.getAttribute('data-src')||x.currentSrc||x.src||'';
 const images=[...(mediaRoot?.querySelectorAll('img')||[])].filter(x=>{
  if(modernShopee&&(x.closest?.('.rating-media-list__video-cover')||/icon|loading|spinner/i.test((x.className||'')+' '+(x.alt||''))))return false;
  if(/avatar/i.test((x.className||'')+' '+(x.alt||'')))return false;
  const source=imageUrl(x);
  const size=source.split(/[?#]/)[0].match(/[-_](\d{1,3})[-_](\d{1,3})\.(?:png|gif|webp)$/i);
  const intrinsic=x.naturalWidth>0&&x.naturalHeight>0&&x.naturalWidth<=32&&x.naturalHeight<=32;
  return !(intrinsic||(size&&Number(size[1])>0&&Number(size[1])<=32&&Number(size[2])>0&&Number(size[2])<=32));
 }).map(imageUrl).filter(x=>x?.startsWith('https://')).slice(0,modernShopee?200:10);
 const videos=[...(mediaRoot?.querySelectorAll('video,video source')||[])].map(x=>x.src).filter(x=>x?.startsWith('https://')).slice(0,modernShopee?200:3);
 if(!text&&!images.length&&!videos.length){emptyNodes++;continue;}
 let rating=match&&Number(match[1])>=1&&Number(match[1])<=5?Number(match[1]):null;
 if(modernShopee&&rating===null&&!String(label).trim()){
  const stars=node.querySelector('.d72He7 .rGdC5O');
  const icons=[...(stars?.querySelectorAll('svg')||[])];
  // Only the supplied five-solid layout is observed. Other icon layouts remain unknown.
  const solid=icons.filter(x=>(x.getAttribute('class')||'').split(/\s+/).includes('icon-rating-solid'));
  const partial=stars?.querySelector('[style*="clip"],[style*="width"],[class*="half"],[class*="partial"]');
  if(icons.length===5&&solid.length===5&&!partial)rating=5;
 }

 const imageAliases=new Map();
 for(const value of images.filter(mediaAllowed)){
  let key=value;
  const parsed=new URL(value);
  if(modernShopee&&(parsed.hostname==='susercontent.com'||parsed.hostname.endsWith('.susercontent.com')))key=parsed.origin+parsed.pathname.replace(/@resize_w\d+_nl\.webp$/,'')+parsed.search+parsed.hash;
  const old=imageAliases.get(key);if(!old||old.includes('@resize_')&&!value.includes('@resize_'))imageAliases.set(key,value);
 }
 const reviewImages=modernShopee?[...imageAliases.values()].slice(0,10):images;
 const reviewVideos=modernShopee?[...new Set(videos.filter(mediaAllowed))].slice(0,3):videos;
 let sourceId=modernShopee?cleanSourceId(node.getAttribute('data-cmtid')):node.getAttribute('data-review-id')||node.getAttribute('data-review-rate-id')||null;
 if(sourceId!==null&&!String(sourceId).trim())sourceId=null;
 if(modernShopee&&!text&&!reviewImages.length&&!reviewVideos.length){emptyNodes++;continue;}
 if(sourceId!==null&&emittedSources.has(sourceId)){duplicateSourceNodes++;continue;}
 if(sourceId!==null)emittedSources.add(sourceId);
 output.push({id:sourceId,text,author_id:modernShopee?cleanSourceId(node.getAttribute('data-user-id')||node.querySelector('.d72He7 [data-user-id]')?.getAttribute('data-user-id')):node.getAttribute('data-user-id')||author?.getAttribute('data-user-id')||null,
  created_at:modernShopee?null:(date?.getAttribute('datetime')||date?.innerText||'').trim().slice(0,100)||null,
  rating,images:reviewImages,videos:reviewVideos,language:'unknown'});
}
return {counts:{visible_candidates:nodes.length,content_nodes:contentNodes,empty_nodes:emptyNodes,ambiguous_bodies:ambiguousBodies,duplicate_source_nodes:duplicateSourceNodes,selector_counts:selectorCounts,shopee_lists:shopeeLists.length,shopee_direct_children:directChildren.length},reviews:output,truncated:nodes.length>limit,name:(document.querySelector('h1')?.innerText||'').trim().slice(0,300)};
};
 let data=read(platform,200);let readMethod='visible_dom';readerCounts=data.counts;
 if(!data.reviews.length) {
  readMethod='embedded_jsonld';
  const seen=new Set();let visited=0;
  const walk=(v,depth=0)=>{
   if(++visited>10000||depth>30||!v||typeof v!=='object')return;
   if(Array.isArray(v)){for(const x of v.slice(0,500))walk(x,depth+1);return;}
   const types=Array.isArray(v['@type'])?v['@type']:[v['@type']];
   if(types.includes('Review')&&typeof v.reviewBody==='string'&&data.reviews.length>=200)data.truncated=true;
   if(types.includes('Review')&&typeof v.reviewBody==='string'&&data.reviews.length<200){
    const text=v.reviewBody.trim().slice(0,5000),date=String(v.datePublished||'').slice(0,100);
    const raw=v['@id']||v.identifier;
    const key=typeof raw==='string'||typeof raw==='number'?String(raw):null;
    const author=v.author;const authorKey=author&&typeof author==='object'?(author['@id']||author.identifier):null;
    const urls=value=>(Array.isArray(value)?value:[value]).map(x=>typeof x==='string'?x:x?.contentUrl||x?.url).filter(x=>typeof x==='string'&&x.startsWith('https://')&&x.length<=2000);
    if(text&&(key===null||!seen.has(key))){if(key!==null)seen.add(key);const rating=Number(v.reviewRating?.ratingValue);data.reviews.push({id:key,source_review_id:key,text,author_id:typeof authorKey==='string'||typeof authorKey==='number'?String(authorKey):null,created_at:date||null,rating:rating>=1&&rating<=5?rating:null,images:urls(v.image).slice(0,10),videos:urls(v.video).slice(0,3),language:'unknown'});}
   }
   for(const x of Object.values(v))walk(x,depth+1);
  };
  for(const node of [...document.querySelectorAll('script[type="application/ld+json"]')].slice(0,30)){
   if(node.textContent.length>2000000)continue;
   try{walk(JSON.parse(node.textContent));}catch{}
  }
 }
 readerStage='no_accessible_reviews';
 if(!data.reviews.length&&platform==='shopee'&&data.counts?.shopee_direct_children){readerStage='review_content_structure_required';throw new Error('Đã nhận diện danh sách Shopee nhưng chưa xác minh vùng nội dung một card.');}
 if(!data.reviews.length)throw new Error('Chưa tìm thấy review. Mở phần Đánh giá, cuộn để bình luận tải xong rồi thử lại. Nếu trang yêu cầu xác minh, hãy hoàn tất trên sàn trước.');
 readerStage='identity_normalization';
 const occurrences=new Map();
 for(const r of data.reviews){
  if(!Object.hasOwn(r,'source_review_id'))r.source_review_id=r.id!==null&&r.id!==undefined&&String(r.id).trim()?String(r.id):null;
  if(r.source_review_id!==null&&!String(r.source_review_id).trim())r.source_review_id=null;
  if(r.source_review_id===null || !r.id || String(r.id).length>150){const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify([r.source_review_id,r.author_id,r.text,r.created_at,r.rating,r.images,r.videos])));const base='visible-'+Array.from(new Uint8Array(bytes),x=>x.toString(16).padStart(2,'0')).join('');const occurrence=(occurrences.get(base)||0)+1;occurrences.set(base,occurrence);r.id=base+'-'+occurrence;}
  else r.id=String(r.id).slice(0,150);
  if(r.author_id)r.author_id=String(r.author_id).slice(0,150);
  r.images=(r.images||[]).filter(x=>x.length<=2000);r.videos=(r.videos||[]).filter(x=>x.length<=2000);
 }
 u.search='';u.hash='';
 return {reader_context:{hostname:host,ready_state:document.readyState||'unknown',top_frame:typeof window==='undefined'?null:window===window.top},reader_content_method:readMethod,reader_version:'1.3.13',reader_counts:data.counts||readerCounts,reader_metadata:{source_ids:data.reviews.filter(r=>r.source_review_id!==null).length,ratings:data.reviews.filter(r=>r.rating!==null).length,dates:data.reviews.filter(r=>Boolean(r.created_at)).length,author_ids:data.reviews.filter(r=>Boolean(r.author_id)).length},collector:'fake-review-reader-v1',truncated:Boolean(data.truncated),url:u.href,platform,product_name:data.name||'',captured_at:new Date().toISOString(),reviews:data.reviews,note:'Bản chụp trang do người dùng cung cấp; chỉ gồm review đã tải, chưa xác minh nguồn hoặc tính thật/giả.'};
 } catch(error) {
  const messages={
   url_validation:'Mở đúng trang chi tiết sản phẩm Shopee/Lazada/TikTok Shop trước khi đọc.',
   dom_read:'Không thực thi được phần đọc DOM review trên trang này.',
   review_content_structure_required:'Đã thấy danh sách Shopee và ứng viên card nhưng chưa nhận diện vùng nội dung. Cần outerHTML đúng một card; không coi số phần tử con là số review.',
   no_accessible_reviews:'Chưa nhận diện được review đã tải. Cần đối chiếu một DOM review đang hiển thị.',
   identity_normalization:'Đã đọc DOM nhưng chưa chuẩn hóa được bản ghi; chưa lưu dữ liệu mới.'
  };
  return {reader_error:{platform:readerPlatform,code:readerStage,message:messages[readerStage]||'Không đọc được review.',
    counts:readerCounts}};
 }
}
