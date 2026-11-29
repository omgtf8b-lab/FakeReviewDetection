import assert from 'node:assert/strict';
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {createServer} from 'vite';
const root=fileURLToPath(new URL('..',import.meta.url));
const out=path.resolve(process.argv[2]);mkdirSync(out,{recursive:true});
const server=await createServer({root,cacheDir:path.join(out,'vite-cache'),server:{middlewareMode:true,hmr:false},appType:'custom',logLevel:'error'});
try {
 const {default:Panel}=await server.ssrLoadModule('/src/components/PurchaseSupport.jsx');
 const cases=JSON.parse(readFileSync(new URL('./fixtures/purchase-cases.json',import.meta.url),'utf8'));
 const results=[];
 for(const key of ['synthetic_1000','synthetic_10_of_2000','real_reader_5']) {
  const html=renderToStaticMarkup(React.createElement(Panel,{result:cases[key]}));
  if(key==='synthetic_1000'){assert.match(html,/60\/100/);assert.match(html,/75\.0%/);assert.match(html,/DỮ LIỆU TỔNG HỢP/);}
  else {assert.match(html,/CHƯA ĐỦ DỮ LIỆU/);assert.doesNotMatch(html,/ĐIỂM HỖ TRỢ CÂN NHẮC MUA:/);}
  if(key==='real_reader_5'){assert.match(html,/Đã thu: 5/);assert.match(html,/Đủ nội dung kiểm tra: 4/);}
  assert.doesNotMatch(html,/Accuracy|Precision|Recall|F1-score/);
  writeFileSync(path.join(out,key+'.html'),'<!doctype html><meta charset="utf-8">'+html,'utf8');
  results.push({case:key,status:'PASS',kind:key.startsWith('synthetic')?'SYNTHETIC':'actual_reader_input_summary_only'});
 }
 const {default:Quality}=await server.ssrLoadModule('/src/components/ReviewDataQuality.jsx');
 const legacy={...cases.real_reader_5,scope:{...cases.real_reader_5.scope,sentiment:{method:'lexicon_unvalidated_not_AI',counts:{positive:999}}}};
 const legacyHtml=renderToStaticMarkup(React.createElement(Quality,{result:legacy}));
 assert.match(legacyHtml,/Bản lưu cũ chưa có phân nhóm thái độ hợp lệ/);
 assert.doesNotMatch(legacyHtml,/999|Thái độ theo sao nguồn/);
 results.push({case:'legacy_keyword_snapshot',status:'PASS',kind:'synthetic_compatibility_check'});
 writeFileSync(path.join(out,'result.json'),JSON.stringify({status:'PASS',harness:'React server-rendered HTML; not browser screenshot or full E2E',cases:results},null,2));
 console.log(JSON.stringify({status:'PASS',cases:results.length,result:path.join(out,'result.json')}));
} finally {await server.close();}