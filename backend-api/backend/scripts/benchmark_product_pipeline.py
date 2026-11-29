"""Reproducible local API benchmark. Synthetic scale cases are NOT marketplace evidence."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import sys
import time
import tracemalloc
import uuid


RUN_OUTPUT=None


def main():
    global RUN_OUTPUT
    parser=argparse.ArgumentParser()
    parser.add_argument('--reader-json',type=Path,required=True)
    parser.add_argument('--model-path',type=Path,required=True)
    args=parser.parse_args()
    backend=Path(__file__).resolve().parents[1]
    root=backend.parents[3]/'product-validation-next'/('acceptance-'+uuid.uuid4().hex[:10])
    root.mkdir(parents=True)
    RUN_OUTPUT=root
    os.environ.update(APP_ENV='test',DATABASE_URL='sqlite:///'+(root/'acceptance.sqlite').as_posix(),
        SECRET_KEY=secrets.token_urlsafe(48),AUTO_CREATE_TABLES='true',MODEL_PATH=str(args.model_path.resolve()),
        REDIS_URL='',ELASTICSEARCH_URL='',SMTP_HOST='',FIREBASE_PROJECT_ID='',BROWSER_SCRAPING_ENABLED='false')
    sys.path.insert(0,str(backend))
    from fastapi.testclient import TestClient
    from main import app
    from services.reader_handoff import reader_payload
    from services.review_identity import prepare_collection
    from services.review_batches import merge_batches
    from services.link_analysis import analyze
    report={'status':'FAIL','harness':'ASGI TestClient; not a native network/UI test',
        'production_accessed':False,'marketplaces_accessed':False,'postgresql_accessed':False,
        'python':platform.python_version(),'platform':platform.system(),'scale_cases':[]}
    raw=args.reader_json.read_bytes()
    report['real_input_sha256']=hashlib.sha256(raw).hexdigest()
    payload=reader_payload(json.loads(raw.decode('utf-8-sig')))
    def completed(client,job):
        assert job.status_code==202
        row=client.get('/api/product-links/'+str(job.json()['id'])).json()
        assert row['status']=='completed',row.get('status')
        return row
    def checksum(client,result):
        sid=result['provenance']['snapshot_id']
        snapshot=client.get(f'/api/product-links/snapshots/{sid}').json()
        encoded=json.dumps(snapshot['dataset'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
        assert hashlib.sha256(encoded).hexdigest()==snapshot['dataset_sha256']
        return sid,snapshot['dataset_sha256'],len(snapshot['dataset']['reviews'])
    with TestClient(app) as c:
        account={'email':'acceptance-'+uuid.uuid4().hex[:8]+'@example.com','password':secrets.token_urlsafe(24)}
        assert c.post('/api/auth/register',json=account).status_code==201
        login=c.post('/api/auth/login',json=account);assert login.status_code==200
        c.headers['Authorization']='Bearer '+login.json()['access_token']
        started=time.perf_counter()
        row=completed(c,c.post('/api/product-links/import-batches',json={'analysis_mode':'all','batches':[payload,payload]}))
        result=row['result'];sid,digest,stored=checksum(c,result)
        fields=lambda r:json.dumps([r.get(k) for k in ('source_review_id','text','author_id','rating','created_at','images','videos')],ensure_ascii=False,sort_keys=True)
        assert Counter(map(fields,payload['reviews']))==Counter(map(fields,result['reviews']))
        assert stored==len(payload['reviews'])==5
        assert result['source_category']=='chrome_reader' and not result['provenance']['fresh_collection_this_run']
        replay=completed(c,c.post(f'/api/product-links/snapshots/{sid}/analyze'))
        assert replay['result']['provenance']['sha256']==digest
        assert [r['id'] for r in replay['result']['reviews']]==[r['id'] for r in result['reviews']]
        report['real_reader']={'status':'PASS','job_id':row['id'],'snapshot_id':sid,'checksum':digest,
            'received':5,'stored':stored,'analyzed':result['scope']['analyzed_records'],
            'missing_source_ids':result['scope']['missing_source_ids'],'quality_label_fragments':result['summary']['label_only_fragments'],
            'repeat_identical_batch_idempotent':True,'replay':True,'seconds':round(time.perf_counter()-started,6),
            'verdict':result['summary']['verdict'],'UI':'NOT_RUN_by_this_script'}
        for n in (100,1000,2000):
            batches=[{'url':'https://www.lazada.vn/products/pdp-i123-s456.html','input_method':'file','data_kind':'synthetic','reported_total':n,
                'reviews':[{'source_review_id':str(i),'text':f'SYNTHETIC kiểm thử nội dung tốt số {i}','language':'vi','rating':4}
                    for i in range(start,min(start+100,n))]} for start in range(0,n,100)]
            for mode in ('first_1000','all'):
                request={'analysis_mode':mode,'batches':batches}
                tracemalloc.start();started=time.perf_counter()
                row=completed(c,c.post('/api/product-links/import-batches',json=request))
                elapsed=time.perf_counter()-started
                _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
                result=row['result'];sid,digest,stored=checksum(c,result)
                selected=min(n,1000) if mode=='first_1000' else n
                assert stored==n and len(result['reviews'])==selected
                started=time.perf_counter();replayed=completed(c,c.post(f'/api/product-links/snapshots/{sid}/analyze'))
                replay_seconds=time.perf_counter()-started
                assert replayed['result']['provenance']['sha256']==digest
                report['scale_cases'].append({'data_kind':'SYNTHETIC','mode':mode,'input':n,'stored':stored,
                    'analyzed':result['scope']['analyzed_records'],'duplicates':0,'failed':0,
                    'import_snapshot_analysis_seconds':round(elapsed,6),'reviews_per_second':round(n/elapsed,3),
                    'python_peak_allocated_bytes':peak,'replay_seconds':round(replay_seconds,6),'status':'PASS'})
        started=time.perf_counter();history=c.get('/api/product-links');assert history.status_code==200
        report['history']={'entries':len(history.json()),'seconds':round(time.perf_counter()-started,6),'status':'PASS'}
    report['status']='PASS'
    report['limitations']=['One run per case; not a statistical performance study.','Import timing includes validation, DB snapshots and analysis; not isolated DB latency.',
        'tracemalloc measures Python allocations, not browser memory or total process RSS.','No new live marketplace reviews collected.','ASGI harness does not prove native server or UI behavior.']
    (root/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    with (root/'scale.csv').open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(report['scale_cases'][0]));writer.writeheader();writer.writerows(report['scale_cases'])
    print(json.dumps({'status':report['status'],'result':str(root/'result.json'),'scale_cases':6,'real_reviews':5}))
    return 0

if __name__=='__main__':
    try:
        raise SystemExit(main())
    except Exception as exc:
        failure={'status':'FAIL','exception_type':type(exc).__name__,
            'production_accessed':False,'marketplaces_accessed':False,'postgresql_accessed':False}
        if RUN_OUTPUT is not None:
            (RUN_OUTPUT/'result.json').write_text(json.dumps(failure,indent=2),encoding='utf-8')
            failure['result']=str(RUN_OUTPUT/'result.json')
        # SQL exception text and raw review fields must not be printed.
        print(json.dumps(failure))
        raise SystemExit(1)