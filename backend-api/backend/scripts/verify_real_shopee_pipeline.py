"""Read an explicitly supplied Reader export through an isolated, persistent SQLite API."""
import argparse,hashlib,json,os,subprocess,sys,uuid
from pathlib import Path

def count_unique_source_ids(rows):
 return len({r.get('source_review_id') for r in rows if isinstance(r.get('source_review_id'),str) and r['source_review_id'].strip()})

def main():
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--platform',choices=['shopee','lazada','tiktok_shop'],default='shopee');args=p.parse_args()
 root=args.output.resolve()/('real-'+args.platform+'-'+uuid.uuid4().hex[:10]);root.mkdir(parents=True)
 dbfile=root/'api.sqlite'
 os.environ.update(APP_ENV='test',DATABASE_URL='sqlite:///'+dbfile.as_posix(),AUTO_CREATE_TABLES='true',MODEL_PATH=str(root/'model-not-supplied.joblib'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
 from fastapi.testclient import TestClient
 from types import SimpleNamespace
 import main as api,models,extended_models as ex
 from database import Base,engine,SessionLocal
 from auth import get_current_user
 from services.reader_handoff import reader_payload
 raw=json.loads(args.input.read_text(encoding='utf-8-sig'));payload=reader_payload(raw)
 assert raw['platform']==args.platform and raw.get('data_kind')!='synthetic'
 Base.metadata.create_all(engine)
 with SessionLocal() as db:db.add(models.User(id=1,email='isolated-audit@example.test',password_hash='not-a-login-password',role='buyer'));db.commit()
 api.app.dependency_overrides[get_current_user]=lambda:SimpleNamespace(id=1,role='buyer')
 try:
  with TestClient(api.app) as c:
   response=c.post('/api/product-links/import-batches',json={'analysis_mode':'all','batches':[payload]});assert response.status_code==202
   job=c.get('/api/product-links/'+str(response.json()['id'])).json();r=job['result'];sid=r['provenance']['snapshot_id']
   assert len(r['reviews'])==len(raw['reviews']) and r['purchase_support']['score'] is None
   assert r['purchase_support']['status']=='INSUFFICIENT_EVIDENCE'
   assert r['seller_assessment']['score'] is None
   source_ids=[x['source_review_id'] for x in r['reviews']]
   assert set(source_ids)=={x['source_review_id'] for x in raw['reviews']}
   assert c.get(f'/api/product-links/snapshots/{sid}').status_code==200
  engine.dispose()
  with TestClient(api.app) as c:
   assert c.get('/api/product-links/'+str(job['id'])).status_code==200
   replay=c.post(f'/api/product-links/snapshots/{sid}/analyze');assert replay.status_code==202
   again=c.get('/api/product-links/'+str(replay.json()['id'])).json()['result']
   assert again['provenance']['sha256']==r['provenance']['sha256']
   assert c.get('/api/product-links').status_code==200
  code="import sqlite3,json,sys; c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True); print(json.dumps({t:c.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ['product_link_analyses','collection_snapshots','collected_reviews']}))"
  rows=json.loads(subprocess.check_output([sys.executable,'-c',code,dbfile.as_posix()],text=True));assert rows['product_link_analyses']>=2 and rows['collected_reviews']>=len(raw['reviews'])
  # Private raw response is deliberately kept outside source/Git for UI acceptance.
  (root/'job.local.json').write_text(json.dumps(job,ensure_ascii=False),encoding='utf-8')
  report={'status':'PASS','evidence_kind':'actual_user_reader_file_NOT_fresh_collection','source_sha256':hashlib.sha256(args.input.read_bytes()).hexdigest(),'platform':raw['platform'],'reader_version':raw.get('reader_version'),'source_views':raw.get('collection_progress',{}).get('declared_views'),'collected':len(r['reviews']),'usable':r['purchase_support']['usable_reviews'],'source_ids':count_unique_source_ids(r['reviews']),'ratings':sum(x.get('rating') is not None for x in r['reviews']),'dates':sum(bool(x.get('created_at')) for x in r['reviews']),'authors':sum(bool(x.get('author_id')) for x in r['reviews']),'raw_image_references':sum(len(x.get('images',[])) for x in r['reviews']),'display_image_references':sum(len(x.get('display_images',[])) for x in r['reviews']),'purchase_support':r['purchase_support'],'seller_assessment':r['seller_assessment'],'checksum_replay':True,'testclient_lifecycle_restart':True,'separate_process_readonly_query':rows,'production_accessed':False,'postgresql_accessed':False,'real_multi_view':'NOT_RUN'}
  (root/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(str(root/'result.json'))
 finally:api.app.dependency_overrides.clear();engine.dispose()
 return 0
if __name__=='__main__':raise SystemExit(main())
