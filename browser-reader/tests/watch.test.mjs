import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {watchVisibleReviews} from '../watch.mjs';

function harness(reply={ok:true},requiredSelector=null){
 let cards=[],callback,options,sends=0,removed=0;const timers=new Map();let serial=0;
 const context=vm.createContext({document:{documentElement:{},querySelectorAll:selector=>!requiredSelector||selector.split(',').includes(requiredSelector)?cards:[]},
  MutationObserver:class{constructor(fn){callback=fn;}observe(_,opts){options=opts;}disconnect(){removed++;}},
  setTimeout:fn=>{timers.set(++serial,fn);return serial;},clearTimeout:id=>timers.delete(id),
  chrome:{runtime:{sendMessage:async()=>{sends++;return reply;}}}});
 const install=()=>vm.runInContext('('+watchVisibleReviews.toString()+')()',context);
 const tick=async()=>{const queued=[...timers.values()];timers.clear();for(const fn of queued)fn();await new Promise(resolve=>setImmediate(resolve));};
 const card=(id,text='SYNTHETIC '+id)=>({innerText:text,getClientRects:()=>[{}],getAttribute:name=>name==='data-cmtid'?id:null,querySelectorAll:()=>[]});
 install();return {set:values=>cards=values.map(([id,text])=>card(id,text)),mutate:()=>callback(),tick,install,
  count:()=>sends,pending:()=>timers.size,options:()=>options,removed:()=>removed,stop:()=>context.__frdReviewWatch.disconnect()};
}

test('serialized observer starts without a mutation and sees page 2 IDs',async()=>{
 const h=harness();h.set([['1','one']]);await h.tick();assert.equal(h.count(),1);
 h.set([['2','two']]);h.mutate();await h.tick();assert.equal(h.count(),2);
 h.mutate();await h.tick();assert.equal(h.count(),2);
 assert.equal(h.options().characterData,true);
});

test('IDs arriving before text do not suppress later content updates',async()=>{
 const h=harness();h.set([['7','']]);await h.tick();assert.equal(h.count(),1);
 h.set([['7','SYNTHETIC loaded after ID']]);h.mutate();await h.tick();assert.equal(h.count(),2);
});

test('continuous mutations do not reset the pending timer forever',async()=>{
 const h=harness();for(let i=0;i<100;i++)h.mutate();assert.equal(h.pending(),1);
 await h.tick();assert.equal(h.count(),1);
});

test('reinjection disconnects old observer and its pending timer; Stop cancels notifications',async()=>{
 const h=harness();h.install();assert.equal(h.removed(),1);assert.equal(h.pending(),1);
 h.stop();await h.tick();assert.equal(h.count(),0);assert.equal(h.pending(),0);
});

test('failed extraction can retry the unchanged DOM on the next mutation',async()=>{
 const h=harness({ok:false,status:'no_accessible_reviews'});await h.tick();h.mutate();await h.tick();assert.equal(h.count(),2);
});


for(const selector of ['.mod-reviews .item','[data-e2e="review-item"]','[data-testid="product-review-item"]'])test('SYNTHETIC observer tracks existing parser card boundary '+selector+' even without IDs',async()=>{
 const h=harness({ok:true},selector);h.set([[null,'SYNTHETIC first displayed body']]);await h.tick();
 h.set([[null,'SYNTHETIC next displayed body']]);h.mutate();await h.tick();
 assert.equal(h.count(),2);h.stop();
});
