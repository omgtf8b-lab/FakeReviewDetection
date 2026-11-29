"""Actual Reader JS export -> isolated API/storage contract; all input is synthetic."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import pytest
from test_product_links import client
from services.review_repository import digest,encode


def test_reader_javascript_export_snapshot_and_replay(client):
    node=os.environ.get('FRD_NODE') or shutil.which('node')
    if not node:pytest.skip('Node required to execute Reader JavaScript contract')
    repo=Path(__file__).resolve().parents[3]
    javascript=r"""
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
import { webcrypto } from 'node:crypto';
import { mergeCaptures } from './browser-reader/merge.mjs';
const row={'@type':'Review',identifier:'SYNTHETIC-original-1',reviewBody:'Sản phẩm mẫu để kiểm thử',
 author:{'@id':'SYNTHETIC-author-1'},reviewRating:{ratingValue:4},datePublished:'2026-10-26',
 image:'https://example.test/source-image.jpg',video:{contentUrl:'https://example.test/source-video.mp4'}};
const missing={'@type':'Review',reviewBody:'Nội dung tổng hợp trùng nhau'};
const document={querySelector:()=>({innerText:'SYNTHETIC READER CONTRACT'}),
 querySelectorAll:s=>s.startsWith('script[')?[{textContent:JSON.stringify([row,missing,missing])}]:[]};
const context=vm.createContext({URL,document,location:{href:'https://www.lazada.vn/products/pdp-i123-s456.html'},crypto:webcrypto,TextEncoder});
const data=await vm.runInContext(readFileSync('browser-reader/capture.js','utf8')+';captureVisibleReviews()',context);
console.log(JSON.stringify(mergeCaptures(data,data)));
"""
    run=subprocess.run([node,'--input-type=module','-e',javascript],cwd=repo,
        capture_output=True,text=True,encoding='utf-8',timeout=15,check=True)
    exported=json.loads(run.stdout)
    assert exported['collector']=='fake-review-reader-v1'
    assert len(exported['reviews'])==3
    c,_=client
    job=c.post('/api/product-links/import',json={
        'url':exported['url'],'product_name':exported['product_name'],
        'input_method':'browser','captured_at':exported['captured_at'],
        'reviews':exported['reviews']})
    assert job.status_code==202
    result=c.get('/api/product-links/'+str(job.json()['id'])).json()['result']
    assert result['source_category']=='chrome_reader'
    assert result['provenance']['fresh_collection_this_run'] is False
    assert result['summary']['observed_reviews']==3
    assert result['summary']['source_review_ids']==1
    assert result['summary']['missing_source_review_ids']==2
    assert result['reviews'][0]['author_id']=='SYNTHETIC-author-1'
    assert result['reviews'][0]['rating']==4
    assert result['reviews'][0]['created_at']=='2026-10-26'
    assert result['reviews'][0]['images']==['https://example.test/source-image.jpg']
    assert result['reviews'][0]['videos']==['https://example.test/source-video.mp4']
    assert all(r['model_analysis']['score'] is None for r in result['reviews'])
    assert any(r['signals'] for r in result['reviews'])
    sid=result['provenance']['snapshot_id']
    snapshot=c.get(f'/api/product-links/snapshots/{sid}').json()
    assert snapshot['dataset_sha256']==digest(encode(snapshot['dataset']))
    replay=c.post(f'/api/product-links/snapshots/{sid}/analyze').json()
    again=c.get('/api/product-links/'+str(replay['id'])).json()['result']
    assert again['provenance']['sha256']==result['provenance']['sha256']
    assert [r['source_review_id'] for r in again['reviews']]==[r['source_review_id'] for r in result['reviews']]
    assert len(c.get('/api/product-links').json())==2
