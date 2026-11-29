import test from 'node:test';
import assert from 'node:assert/strict';
import {collectReviewPages} from '../pagination.mjs';

function reader({stuck=false}={}){
 let page=1, clicks=0;
 const saved=[];
 const run=()=>collectReviewPages({
  read:async()=>({reader_content_method:'visible_dom',reviews:Array.from({length:14},(_,i)=>({source_review_id:page+'-'+i}))}),
  next:async()=>{clicks++;if(!stuck)page++;return 'advanced';},
  save:async(data)=>{saved.push(data.reviews);},
  targetPages:Math.ceil(12*4/5),
  stopped:()=>false,
  pause:async()=>{}
 });
 return {run,saved,clicks:()=>clicks};
}

test('counts the open page and rounds up 80 percent on each of ten pages',async()=>{
 const capture=reader();
 assert.equal(await capture.run(),'complete');
 assert.equal(capture.clicks(),9);
 assert.deepEqual(capture.saved.map(rows=>rows.length),Array(10).fill(12));
});

test('stops without saving the same page twice when the next click has no effect',async()=>{
 const capture=reader({stuck:true});
 assert.equal(await capture.run(),'page_did_not_change');
 assert.equal(capture.clicks(),1);
 assert.equal(capture.saved.length,1);
});
test('Shopee pager can advance by accessible label or by the next numbered button',async()=>{
 const {inspectReviewPagination}=await import('../pagination.mjs');
 let clicked=null;
 const button=(text,attrs={})=>({textContent:text,getClientRects:()=>[{}],
  getAttribute:key=>attrs[key]??null,classList:{contains:()=>false},
  click:()=>{clicked=text;}});
 const body={};
 let controls=[button('1',{'aria-current':'page'}),button('2'),button('3')];
 const pager={getClientRects:()=>[{}],querySelectorAll:()=>controls};
 globalThis.document={body,querySelector:()=>({parentElement:{parentElement:body,querySelectorAll:()=>[pager]}})};
 globalThis.location=new URL('https://shopee.vn/product/1/2');
 try{
  assert.equal(inspectReviewPagination(location.href),null);
  assert.equal(inspectReviewPagination(location.href,true),'advanced');
  assert.equal(clicked,'2');
  controls.push(button('Sau',{'aria-label':'Trang tiếp theo'}));
  assert.equal(inspectReviewPagination(location.href,true),'advanced');
  assert.equal(clicked,'Sau');
  controls=[button('1',{'aria-current':'page'}),button('Sau',{'aria-label':'Trang tiếp theo'})];
  assert.equal(inspectReviewPagination(location.href),null);
 }finally{delete globalThis.document;delete globalThis.location;}
});
test('Shopee review navigation works without the legacy controller class',async()=>{
 const {inspectReviewPagination}=await import('../pagination.mjs');
 const body={};
 let clicked=false;
 const node=(text,current=false)=>({
  textContent:text,getClientRects:()=>[{}],classList:{contains:()=>false},
  getAttribute:key=>key==='aria-current'&&current?'page':null,
  closest:()=>group,click:()=>{clicked=true;}
 });
 const controls=[node('1',true),node('2')];
 const group={querySelectorAll:()=>controls};
 const section={parentElement:body,contains:item=>item===group,
  querySelectorAll:selector=>selector==='.shopee-page-controller'?[]:controls};
 globalThis.document={body,querySelector:()=>({parentElement:section})};
 globalThis.location=new URL('https://shopee.vn/product/1/2');
 try{
  assert.equal(inspectReviewPagination(location.href),null);
  assert.equal(inspectReviewPagination(location.href,true),'advanced');
  assert.equal(clicked,true);
 }finally{delete globalThis.document;delete globalThis.location;}
});
