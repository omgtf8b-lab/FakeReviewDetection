"""Isolated authenticated API demonstration with labelled fixtures and optional public URL."""
import argparse
import json
import os
from pathlib import Path
import secrets
import uuid


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--model',type=Path,required=True)
    parser.add_argument('--public-lazada',action='store_true')
    parser.add_argument('--captured-file',type=Path)
    args=parser.parse_args()
    root=args.output.resolve()/('run-'+uuid.uuid4().hex[:10])
    if 'outputs' in (p.lower() for p in root.parts):parser.error('Production workspace prohibited')
    root.mkdir(parents=True)
    os.environ.update(DATABASE_URL='sqlite:///'+(root/'demo.sqlite').as_posix(),
        AUTO_CREATE_TABLES='true',APP_ENV='test',SECRET_KEY=secrets.token_urlsafe(48),
        MODEL_PATH=str(args.model.resolve()),REDIS_URL='',ELASTICSEARCH_URL='',
        FIREBASE_PROJECT_ID='',SMTP_HOST='',BROWSER_SCRAPING_ENABLED='false')
    from fastapi.testclient import TestClient
    from main import app
    from services.review_repository import encode,digest
    report={'production_accessed':False,'database':'isolated_sqlite','fixture_label':'synthetic_only',
            'checks':{}}
    with TestClient(app) as client:
        account={'email':'demo-'+uuid.uuid4().hex[:8]+'@example.com','password':secrets.token_urlsafe(20)}
        assert client.post('/api/auth/register',json=account).status_code==201
        response=client.post('/api/auth/login',json=account)
        assert response.status_code==200
        headers={'Authorization':'Bearer '+response.json()['access_token']}
        report['checks']['authentication']=True
        reviews=[{'id':f'fixture-{i}','source_review_id':None,
                  'text':'Sản phẩm rất tốt đúng mô tả' if i<3 else f'Mình dùng được {i} ngày, đường may ổn.',
                  'rating':4,'language':'vi'} for i in range(6)]
        # Repeated text without source IDs remains separate evidence.
        job=client.post('/api/product-links/import',headers=headers,json={
            'url':'https://shopee.vn/product/1/2','reviews':reviews,'product_name':'SYNTHETIC DEMO — không phải sản phẩm thực'}).json()
        value=client.get(f"/api/product-links/{job['id']}",headers=headers).json()
        assert value['status']=='completed', value['status']
        result=value['result'];sid=result['provenance']['snapshot_id']
        snapshot=client.get(f'/api/product-links/snapshots/{sid}',headers=headers).json()
        assert digest(encode(snapshot['dataset']))==snapshot['dataset_sha256']
        replay=client.post(f'/api/product-links/snapshots/{sid}/analyze',headers=headers).json()
        replayed=client.get(f"/api/product-links/{replay['id']}",headers=headers).json()['result']
        assert replayed['provenance']['sha256']==result['provenance']['sha256']
        assert all(r['source_review_id'] is None for r in result['reviews'])
        report['checks'].update(fixture_analysis=True,source_id_missing_explicit=True,
            snapshot_replay=True,history=len(client.get('/api/product-links',headers=headers).json())>=2,
            fixture_input_rows=6,fixture_stored_rows=len(result['reviews']))
        (root/'fixture-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        if args.captured_file:
            captured=json.loads(args.captured_file.read_text(encoding='utf-8'))
            fields={'id','source_review_id','text','author_id','rating','created_at','images','videos','language'}
            imported=client.post('/api/product-links/import',headers=headers,json={
                'url':captured['url'],'input_method':'file',
                'product_name':captured.get('product',{}).get('name',''),
                'reviews':[{k:v for k,v in r.items() if k in fields} for r in captured['reviews']]} )
            assert imported.status_code==202
            value=client.get(f"/api/product-links/{imported.json()['id']}",headers=headers).json()
            assert value['status']=='completed'
            real=value['result']
            assert real['summary']['observed_reviews']==len(captured['reviews'])
            assert real['source']=='user_supplied_review_import'
            report['captured_real_import']={'reviews':len(real['reviews']),
                'original_ids':sum(bool(r.get('source_review_id')) for r in real['reviews']),
                'source_label':real['source'],'fresh_collection':False,'persisted':real['storage']['persisted_before_analysis']}
            (root/'captured-real-result.json').write_text(json.dumps(real,ensure_ascii=False,indent=2),encoding='utf-8')
        if args.public_lazada:
            response=client.post('/api/product-links',headers=headers,json={
                'url':'https://www.lazada.vn/products/pdp-i13326005147-s116386241186.html',
                'limit':10,'collection_mode':'http'})
            assert response.status_code==202
            real=client.get(f"/api/product-links/{response.json()['id']}",headers=headers).json()
            assert real['status']=='completed'
            result=real['result']
            report['public_lazada']={'status':result['collection_status'],
                'actual_reviews':result['summary']['observed_reviews'],
                'original_ids':sum(bool(r.get('source_review_id')) for r in result['reviews']),
                'persisted':result['storage']['persisted_before_analysis']}
            (root/'public-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    report['ok']=all(v for k,v in report['checks'].items() if isinstance(v,bool))
    (root/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'report':str(root/'result.json'),**report},ensure_ascii=True,indent=2))


if __name__=='__main__':main()
