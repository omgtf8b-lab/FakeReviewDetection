"""Audit the supplied Reader file on a fresh SQLite/API process; never collect from a marketplace."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
import uuid
import httpx
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from services.reader_handoff import reader_payload,metadata_counts


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--reader-json',type=Path,required=True)
    parser.add_argument('--api-url',choices=['http://127.0.0.1:8029'])
    args=parser.parse_args()
    backend=Path(__file__).resolve().parents[1]
    repo=backend.parents[1]
    root=repo.parents[1]/'product-validation-next'/('reader-file-'+uuid.uuid4().hex[:10])
    root.mkdir(parents=True)
    report={'status':'BLOCKED','input_kind':'user_supplied_reader_export_not_independently_authenticated',
        'production_accessed':False,'marketplaces_accessed':False,'postgresql_accessed':False,
        'ui_verification':'PENDING_WEB_AND_FLUTTER','stage':'input_validation'}
    process=None
    try:
        raw=args.reader_json.read_bytes()
        if len(raw)>2_000_000:raise ValueError('Reader JSON exceeds 2 MB')
        report['input_sha256']=hashlib.sha256(raw).hexdigest()
        payload=reader_payload(json.loads(raw.decode('utf-8-sig')))
        report['input_counts']=metadata_counts(payload['reviews'])
        with socket.socket() as probe:
            probe.bind(('127.0.0.1',0));port=probe.getsockname()[1]
        env={**os.environ,'APP_ENV':'test','DATABASE_URL':'sqlite:///'+(root/'reader.sqlite').as_posix(),
            'AUTO_CREATE_TABLES':'true','SECRET_KEY':secrets.token_urlsafe(48),
            'PYTHONPATH':str(backend),'PYTHONDONTWRITEBYTECODE':'1','PYTHONIOENCODING':'utf-8',
            'REDIS_URL':'','ELASTICSEARCH_URL':'','SMTP_HOST':'','FIREBASE_PROJECT_ID':'',
            'BROWSER_SCRAPING_ENABLED':'false','NO_PROXY':'localhost,127.0.0.1','no_proxy':'localhost,127.0.0.1'}
        # Only the existing trusted model may load; no model from the input file is used.
        trusted=Path(r'C:\Users\ADMIN\Documents\Codex\FakeReviewDetection-deployment\releases\collector-5da4cf4-preflight-d6cb84d4\models\fake_review_model.joblib')
        env['MODEL_PATH']=str(trusted)
        report['stage']='isolated_api_startup'
        with (root/'api.log').open('w',encoding='utf-8') as log:
            if not args.api_url:process=subprocess.Popen([sys.executable,'-B','-m','uvicorn','main:app','--host','127.0.0.1','--port',str(port)],
                cwd=backend,env=env,stdout=log,stderr=log,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            with httpx.Client(base_url=args.api_url or f'http://127.0.0.1:{port}',timeout=8,trust_env=False) as client:
                ready=False
                for _ in range(60):
                    if process is not None and process.poll() is not None:break
                    try:ready=client.get('/health').status_code==200
                    except httpx.HTTPError:pass
                    if ready:break
                    time.sleep(.5)
                if not ready:raise TimeoutError('Isolated API startup did not finish')
                report['stage']='reader_import_and_replay'
                account={'email':'reader-'+uuid.uuid4().hex[:10]+'@example.com','password':secrets.token_urlsafe(24)}
                assert client.post('/api/auth/register',json=account).status_code==201
                login=client.post('/api/auth/login',json=account);assert login.status_code==200
                client.headers['Authorization']='Bearer '+login.json()['access_token']
                response=client.post('/api/product-links/import',json=payload)
                if response.status_code!=202:raise ValueError('Reader JSON rejected by API schema')
                def complete(job):
                    for _ in range(100):
                        row=client.get('/api/product-links/'+str(job['id'])).json()
                        if row.get('status')=='completed':return row['result']
                        if row.get('status')=='failed':raise ValueError('Analysis failed')
                        time.sleep(.2)
                    raise TimeoutError('Analysis did not finish')
                result=complete(response.json())
                assert result['source_category']=='chrome_reader'
                assert result['provenance']['fresh_collection_this_run'] is False
                expected_sources={r['source_review_id'] for r in payload['reviews'] if r['source_review_id'] is not None}
                assert {r['source_review_id'] for r in result['reviews'] if r['source_review_id'] is not None}==expected_sources
                # Verify original fields for every genuine source ID, plus missing-ID multiplicity.
                expected={}
                for r in payload['reviews']:
                    if r['source_review_id'] is not None:expected.setdefault(r['source_review_id'],r)
                for r in result['reviews']:
                    if r['source_review_id'] is not None:
                        source=expected[r['source_review_id']]
                        for key in ('text','author_id','rating','created_at','images','videos'):
                            if key in source:assert r.get(key)==source[key]
                def evidence(r):
                    return json.dumps([r.get('text',''),r.get('author_id'),r.get('rating'),r.get('created_at'),r.get('images',[]),r.get('videos',[])],ensure_ascii=False,sort_keys=True)
                assert Counter(evidence(r) for r in result['reviews'] if r['source_review_id'] is None)==Counter(evidence(r) for r in payload['reviews'] if r['source_review_id'] is None)
                assert sum(r['source_review_id'] is None for r in result['reviews'])==sum(r['source_review_id'] is None for r in payload['reviews'])
                sid=result['provenance']['snapshot_id']
                snapshot=client.get(f'/api/product-links/snapshots/{sid}').json()
                encoded=json.dumps(snapshot['dataset'],ensure_ascii=False,sort_keys=True,separators=(',',':'))
                assert hashlib.sha256(encoded.encode()).hexdigest()==snapshot['dataset_sha256']
                replay=complete(client.post(f'/api/product-links/snapshots/{sid}/analyze').json())
                assert replay['provenance']['sha256']==result['provenance']['sha256']==snapshot['dataset_sha256']
                assert [r['id'] for r in replay['reviews']]==[r['id'] for r in result['reviews']]
                history=client.get('/api/product-links').json();assert len(history)==2
                report.update(status='PASS',stage='api_contract_complete_ui_pending',api_port=8029 if args.api_url else port,
                    purchase_support=result.get('purchase_support'),result_counts=metadata_counts(result['reviews']),analysis_review_count=result['summary'].get('analysis_review_count'),
                    label_only_fragments=result['summary'].get('label_only_fragments'),excluded_small_image_references=result.get('media',{}).get('excluded_small_image_references'),
                    reviews_with_signals=result['summary']['reviews_with_signals'],verdict=result['summary']['verdict'],snapshot_checksum=True,replay=True,history_entries=2,
                    duplicate_source_records_removed=len(payload['reviews'])-len(result['reviews']))
    except Exception as exc:
        report.update(exception_type=type(exc).__name__)
        if isinstance(exc,(AssertionError,ValueError)):report['status']='FAIL'
        # Do not print raw reviews, identifiers, credentials, connection strings or exception values.
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                # This handle belongs only to the API launched above, never to an existing server.
                process.kill();process.wait(timeout=5)
        report['isolated_api_stopped']=None if process is None else process.poll() is not None
    report['api_process_owned_by_runner']=process is not None
    report['api_process_stopped_by_runner']=process is not None and process.poll() is not None
    path=root/'result.json';path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'result':str(path),**report},indent=2))
    return 0 if report['status']=='PASS' else 1


if __name__=='__main__':raise SystemExit(main())
