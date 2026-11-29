"""Authenticated live demo API check; imported real evidence stays labelled imported."""
import argparse
import csv
import io
import json
from pathlib import Path
import secrets
import time
import uuid
import httpx


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--captured-file',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    root=args.output.resolve()/('api-multisource-'+uuid.uuid4().hex[:10]);root.mkdir(parents=True)
    captured=json.loads(args.captured_file.read_text(encoding='utf-8'))
    fields=['source_review_id','author_id','text','rating','created_at','language','images','videos']
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
    for review in captured['reviews']:
        row={key:review.get(key,'') for key in fields}
        row['source_review_id']=review.get('source_review_id',review.get('id'))
        for key in ('images','videos'):row[key]=json.dumps(review.get(key,[]),ensure_ascii=False)
        writer.writerow(row)
    from services.review_repository import digest,encode
    with httpx.Client(base_url='http://127.0.0.1:8012',timeout=15,trust_env=False) as client:
        assert client.get('/health').status_code==200
        account={'email':'phase2-'+uuid.uuid4().hex[:10]+'@example.com','password':secrets.token_urlsafe(24)}
        assert client.post('/api/auth/register',json=account).status_code==201
        login=client.post('/api/auth/login',json=account);assert login.status_code==200
        client.headers['Authorization']='Bearer '+login.json()['access_token']
        def completed(job):
            for _ in range(120):
                result=client.get('/api/product-links/'+str(job['id'])).json()
                if result['status']=='completed':return result['result']
                if result['status']=='failed':raise ValueError('demo_analysis_failed')
                time.sleep(.25)
            raise TimeoutError('demo_job_not_complete')
        response=client.post('/api/product-links/import-csv',data={'url':captured['url']},
            files={'file':('captured-real.csv',stream.getvalue().encode(),'text/csv')})
        assert response.status_code==202
        real=completed(response.json());sid=real['provenance']['snapshot_id']
        assert real['source_category']=='imported_csv' and not real['provenance']['fresh_collection_this_run']
        assert len(real['reviews'])==len(captured['reviews'])
        assert {r['source_review_id'] for r in real['reviews']}=={r.get('source_review_id',r.get('id')) for r in captured['reviews']}
        exported=client.get(f'/api/product-links/snapshots/{sid}').json()
        assert digest(encode(exported['dataset']))==exported['dataset_sha256']
        replay=completed(client.post(f'/api/product-links/snapshots/{sid}/analyze').json())
        assert replay['provenance']['sha256']==real['provenance']['sha256']
        reader=completed(client.post('/api/product-links/import',json={
            'url':'https://shopee.vn/product/1/2','input_method':'browser','product_name':'SYNTHETIC READER-SHAPED FIXTURE',
            'reviews':[{'source_review_id':None,'text':'Nội dung tổng hợp để kiểm thử','language':'vi'}],
            'captured_at':'2026-10-23T00:00:00Z'}).json())
        assert reader['source_category']=='chrome_reader' and not reader['provenance']['fresh_collection_this_run']
        capability=client.get('/api/product-links/capabilities').json()
        assert capability['authorized_api_status']=='not_configured'
        report={'ok':True,'production_accessed':False,'api_port':8012,'authentication':True,
            'imported_real_csv_reviews':len(real['reviews']),'original_ids':real['summary']['source_review_ids'],
            'metadata_coverage':real['summary']['metadata_coverage'],'fresh_collection':False,
            'checksum':True,'replay':True,'reader_shaped_fixture_labelled':True,
            'official_api_not_called':True,'history_entries':len(client.get('/api/product-links').json())}
    (root/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'result':str(root/'result.json'),**report},indent=2))


if __name__=='__main__':main()
