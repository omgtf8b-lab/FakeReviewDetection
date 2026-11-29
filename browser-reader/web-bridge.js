// Local Web receives evidence only; tokens never leave the Web page.
const origin=location.origin;
window.addEventListener('message',async event=>{
 if(event.source!==window||event.origin!==origin||event.data?.channel!=='frd-web')return;
 if(event.data.type==='ack'){chrome.runtime.sendMessage({type:'reader_web_ack',url:event.data.url,ok:event.data.ok,count:event.data.count}).catch(()=>{});return;}
 if(event.data.type!=='start')return;
 try{const response=await chrome.runtime.sendMessage({type:'reader_web_start',url:event.data.url,mode:event.data.mode});window.postMessage({channel:'frd-reader',type:'started',...response},origin);}catch{window.postMessage({channel:'frd-reader',type:'error',code:'extension_unavailable'},origin);}
});
let pending=false;
setInterval(async()=>{if(pending)return;pending=true;try{const value=await chrome.runtime.sendMessage({type:'reader_web_state'});window.postMessage({channel:'frd-reader',type:'state',...value},origin);}catch{}finally{pending=false;}},2000);
