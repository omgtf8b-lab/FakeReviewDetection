import assert from 'node:assert/strict';
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {createServer} from 'vite';
const root=fileURLToPath(new URL('..',import.meta.url)),input=path.resolve(process.argv[2]),out=path.resolve(process.argv[3]);mkdirSync(out,{recursive:true});
const job=JSON.parse(readFileSync(input,'utf8')),result=job.result;
assert.equal(result.reviews.length,6);assert.equal(result.purchase_support.score,null);
const server=await createServer({root,cacheDir:path.join(out,'vite-cache'),server:{middlewareMode:true,hmr:false},appType:'custom',logLevel:'error'});
try{
 const {default:Purchase}=await server.ssrLoadModule('/src/components/PurchaseSupport.jsx');
 const {default:Seller}=await server.ssrLoadModule('/src/components/SellerAssessment.jsx');
 const {default:Progress}=await server.ssrLoadModule('/src/components/CollectionProgress.jsx');
 const html=renderToStaticMarkup(React.createElement('main',null,React.createElement('h1',null,'Kết quả mẫu Shopee thực — bản nhập Reader'),React.createElement(Purchase,{result}),React.createElement(Seller,{result}),React.createElement(Progress,{result})));
 assert.match(html,/CHƯA ĐỦ DỮ LIỆU/);assert.match(html,/Đã thu: 6/);assert.match(html,/Shop: CHƯA ĐỦ DỮ LIỆU/);assert.match(html,/5 sao: 6/);assert.match(html,/Chưa có AI sentiment hợp lệ/);
 assert.doesNotMatch(html,/ĐIỂM HỖ TRỢ CÂN NHẮC MUA:|100% nên mua|Accuracy/);
 const css=readFileSync(path.join(root,'src/pages/inspector.css'),'utf8');
 writeFileSync(path.join(out,'index.html'),'<!doctype html><html lang="vi"><meta charset="utf-8"><title>Shopee — mẫu 6 review</title><style>body{max-width:1000px;margin:30px auto;padding:20px;font:16px/1.6 system-ui;color:#17243d}section{padding:20px;border:1px solid #ccd5e3;border-radius:16px;margin:20px 0}h3{color:#915800}'+css+'</style>'+html+'</html>');
 const report={status:'PASS',assertions:6,evidence:'Actual user Reader file -> isolated API persisted job -> React SSR summary; NOT interactive browser E2E',source_reviews:6,score:null,seller_score:null};
 writeFileSync(path.join(out,'result.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
}finally{await server.close();}
