// Run only inside the selected Shopee document, on the review paginator.
export function inspectReviewPagination(expectedUrl, advance=false){
 const expected=new URL(expectedUrl);
 if(location.origin!==expected.origin||location.pathname!==expected.pathname)return 'product_changed';
 const list=document.querySelector('.shopee-product-comment-list')||document.querySelector('.shopee-product-rating');
 const visible=node=>node.getClientRects().length>0;
 for(let section=list?.parentElement;section&&section!==document.body;section=section.parentElement){
  const namedPagers=[...section.querySelectorAll('.shopee-page-controller')].filter(visible);
  if(namedPagers.length>1)return 'pagination_unavailable';
  // Some layouts mark the active numbered page but omit the Shopee controller class.
  const controlSelector='button, [role="button"], a';
  let pager=namedPagers[0]||section;
  const controls=[...pager.querySelectorAll(controlSelector)].filter(visible);
  if(!namedPagers.length){
   const active=controls.filter(node=>/^\d+$/.test(node.textContent.trim())&&
    ['page','true'].includes(node.getAttribute('aria-current')));
   if(active.length!==1)continue;
   const group=active[0].closest('nav, [role="navigation"], [data-testid*="pagination"]');
   if(!group||!section.contains(group))continue;
   const pageControls=[...group.querySelectorAll(controlSelector)].filter(visible);
   if(pageControls.filter(node=>/^\d+$/.test(node.textContent.trim())).length<2)continue;
   pager=group;
   controls.splice(0,controls.length,...pageControls);
  }
  const disabled=node=>node.disabled||node.getAttribute('aria-disabled')==='true'||node.classList.contains('shopee-icon-button--disabled');
  const numbered=controls.filter(node=>/^\d+$/.test(node.textContent.trim()));
  const current=numbered.find(node=>['page','true'].includes(node.getAttribute('aria-current'))||
   node.classList.contains('shopee-button-solid--primary'));
  const next=controls.filter(node=>node.classList.contains('shopee-icon-button--right')||
   /^(next(?: page)?|trang (?:kế|tiếp)(?: tiếp| theo)?)$/i.test((node.getAttribute('aria-label')||node.getAttribute('title')||node.textContent).trim()));
  if(!advance){
   const declared=pager.getAttribute?.('data-total-pages')?.trim();
   if(/^\d+$/.test(declared||'')&&Number.isSafeInteger(Number(declared))&&Number(declared)>0)return Number(declared);
   const lastControl=controls.find(node=>/^(last page|trang cuối)$/i.test((node.getAttribute('aria-label')||node.getAttribute('title')||'').trim()));
   const explicitLast=lastControl?.getAttribute('data-page')?.trim()||lastControl?.textContent.trim();
   if(/^\d+$/.test(explicitLast||'')&&Number.isSafeInteger(Number(explicitLast))&&Number(explicitLast)>0)return Number(explicitLast);
   if(current&&next.length===1&&disabled(next[0]))return Number(current.textContent.trim());
   // A moving window of numbered buttons does not establish the final page.
   return null;
  }
  const nextNumber=current?Number(current.textContent.trim())+1:null;
  const numberedNext=numbered.filter(node=>Number(node.textContent.trim())===nextNumber);
  const arrow=next.length===1?next[0]:null;
  const numberButton=numberedNext.length===1?numberedNext[0]:null;
  const button=arrow&&!disabled(arrow)?arrow:numberButton||arrow;
  if(!button)return 'pagination_unavailable';
  if(disabled(button))return 'last_page';
  button.click();
  return 'advanced';
 }
 return 'pagination_unavailable';
}

export async function collectReviewPages({read,next,save,stopped,pause,targetPages}){
 let previousSignature=null;
 for(let page=1;page<=targetPages;page++){
  let result, pendingSignature=null;
  for(let attempt=0;attempt<12&&!stopped();attempt++){
   const candidate=await read();
   if(candidate?.reader_content_method==='visible_dom'&&candidate.reviews?.length){
    const signature=JSON.stringify(candidate.reviews.map(row=>row.source_review_id??row.id).sort());
    if(signature!==previousSignature&&signature===pendingSignature){
     previousSignature=signature;
     result=candidate;
     break;
    }
    pendingSignature=signature;
   }else pendingSignature=null;
   await pause();
  }
  if(stopped())return 'user_stopped';
  if(!result)return page===1?'no_visible_reviews':'page_did_not_change';
  const sampleSize=Math.ceil(result.reviews.length*4/5);
  if(await save({...result,reviews:result.reviews.slice(0,sampleSize)},page))return 'target_reached';
  if(page===targetPages)return 'complete';
  let status='pagination_unavailable';
  for(let attempt=0;attempt<6;attempt++){
   await pause();
   if(stopped())return 'user_stopped';
   status=await next();
   if(status!=='pagination_unavailable'&&status!=='last_page')break;
  }
  if(status!=='advanced')return status;
 }
}
