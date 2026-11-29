"""Offline PostgreSQL DDL audit by default; explicit owned DEV database only with --execute."""
import argparse,hashlib,json,os,sys,uuid
from pathlib import Path

def approved_target(path):
    if not path or not path.is_file():raise ValueError('approved_dev_target_missing')
    c=json.loads(path.read_text(encoding='utf-8-sig'))
    if c.get('purpose')!='fake-review-dev-only' or c.get('approved_by_user') is not True:raise ValueError('dev_identity_marker_required')
    if c.get('host')!='127.0.0.1' or type(c.get('port')) is not int or c['port'] in (5432,55432) or not 1024<=c['port']<=65535:raise ValueError('protected_or_invalid_endpoint')
    if not str(c.get('database','')).startswith('frd_test_') or not str(c.get('username','')).startswith('frd_test_'):raise ValueError('dedicated_dev_database_and_role_required')
    # Published Docker ports preserve the listener port but SQL sees the container IP.
    # Require an explicit, independently observed address in the approved target.
    from ipaddress import ip_address
    address=ip_address(c.get('expected_server_address','127.0.0.1'))
    if not address.is_private or address.is_unspecified or address.is_multicast or address.is_link_local:
        raise ValueError('invalid_expected_server_address')
    if str(address)!='127.0.0.1' and c.get('connection_mode')!='docker_published':
        raise ValueError('non_loopback_sql_identity_requires_explicit_docker_mode')
    return c

def verify_api_replay(factory):
    """Reuse actual routes against the caller's isolated schema; synthetic data only."""
    from fastapi.testclient import TestClient
    from types import SimpleNamespace
    import main as application,database
    from config import settings
    from routers import product_links
    from database import get_db
    from auth import get_current_user
    app=application.app;overrides=dict(app.dependency_overrides)
    old_db_factory=database.SessionLocal;old_job_factory=product_links.SessionLocal;old_auto=settings.auto_create_tables
    def get_test_db():
        with factory() as db:yield db
    try:
        app.dependency_overrides[get_db]=get_test_db
        app.dependency_overrides[get_current_user]=lambda:SimpleNamespace(id=1,role='buyer')
        database.SessionLocal=factory;product_links.SessionLocal=factory;settings.auto_create_tables=False
        def batch(ids):return {'url':'https://shopee.vn/product/1/2','data_kind':'synthetic','input_method':'browser','reader_version':'1.2.0','captured_at':'2026-10-30T00:00:00Z','reviews':[{'source_review_id':'dev-source-'+str(i),'text':'SYNTHETIC '+str(i),'rating':5} for i in ids]}
        with TestClient(app) as client:
            reply=client.post('/api/product-links/import-batches',json={'analysis_mode':'all','batches':[batch([1,2]),batch([2,3])]})
            assert reply.status_code==202
            first=client.get('/api/product-links/'+str(reply.json()['id'])).json()['result']
            assert len(first['reviews'])==3 and len({r['source_review_id'] for r in first['reviews']})==3
            assert first['purchase_support']['score'] is None and first['purchase_support']['status']=='INSUFFICIENT_EVIDENCE'
            sid=first['provenance']['snapshot_id']
            assert len(client.get(f'/api/product-links/snapshots/{sid}').json()['dataset']['reviews'])==3
        with TestClient(app) as client:
            assert client.get('/api/product-links/'+str(reply.json()['id'])).json()['status']=='completed'
            replay=client.post(f'/api/product-links/snapshots/{sid}/analyze');assert replay.status_code==202
            again=client.get('/api/product-links/'+str(replay.json()['id'])).json()['result']
            assert again['provenance']['sha256']==first['provenance']['sha256']
            assert len(client.get('/api/product-links').json())>=2
        return {'api_multibatch':True,'api_source_id_dedup':True,'api_snapshot_checksum_replay':True,'api_history':True,'api_lifecycle_restart':True,'api_insufficient_score_null':True}
    finally:
        app.dependency_overrides.clear();app.dependency_overrides.update(overrides)
        database.SessionLocal=old_db_factory;product_links.SessionLocal=old_job_factory;settings.auto_create_tables=old_auto

def main():
    p=argparse.ArgumentParser();p.add_argument('--target',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--execute',action='store_true');a=p.parse_args()
    out=a.output.resolve()/('db-integration-'+uuid.uuid4().hex[:10]);out.mkdir(parents=True)
    os.environ.update(APP_ENV='test',DATABASE_URL='sqlite://',AUTO_CREATE_TABLES='false',MODEL_PATH=str(out/'no-model.joblib'))
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import models,extended_models as ex
    from database import Base
    from sqlalchemy.schema import CreateTable,CreateIndex
    from sqlalchemy.dialects import postgresql
    ddl='\n'.join(str(CreateTable(t).compile(dialect=postgresql.dialect()))+';' for t in Base.metadata.sorted_tables)
    ddl+='\n'+'\n'.join(str(CreateIndex(i).compile(dialect=postgresql.dialect()))+';' for t in Base.metadata.sorted_tables for i in t.indexes)
    (out/'schema-dry-run.sql').write_text(ddl,encoding='utf-8')
    report={'status':'BLOCKED','offline_ddl':'PASS','schema_change':'none; session/assessment additions use existing snapshot/result JSON','tables':len(Base.metadata.tables),'production_accessed':False,'deferred_staging_accessed':False,'database_connected':False,'initdb_called':False,'shutdown_requested':False,'stage':'approved_dev_target_required'}
    try:
      c=approved_target(a.target)
      if not a.execute:raise ValueError('explicit_execute_required')
      password=os.environ.get('FRD_PG_TEST_PASSWORD')
      if not password:raise ValueError('private_dev_password_missing')
      from sqlalchemy import create_engine,text,select,func
      from sqlalchemy.engine import URL
      from sqlalchemy.orm import sessionmaker
      from sqlalchemy.exc import IntegrityError
      from services.review_repository import save_collection,load_collection
      url=URL.create('postgresql+psycopg2',username=c['username'],password=password,host=c['host'],port=c['port'],database=c['database'])
      engine=create_engine(url,connect_args={'connect_timeout':5})
      report['stage']='readonly_dev_identity_gate'
      with engine.connect() as conn:
        identity=conn.execute(text('SELECT current_database(),current_user,inet_server_addr()::text,inet_server_port()')).one()
        role=conn.execute(text('SELECT rolsuper,rolcreaterole,rolcreatedb FROM pg_roles WHERE rolname=current_user')).one()
        if tuple(identity)!=(c['database'],c['username'],c.get('expected_server_address','127.0.0.1'),c['port']) or any(role):raise ValueError('dev_identity_or_role_mismatch')
      report['database_connected']=True
      schema='frd_verify_'+uuid.uuid4().hex[:12]
      with engine.begin() as conn:conn.execute(text('CREATE SCHEMA '+schema))
      engine=engine.execution_options(schema_translate_map={None:schema})
      Base.metadata.create_all(engine);factory=sessionmaker(bind=engine)
      with engine.connect() as connection:
        actual_tables=connection.execute(text("SELECT count(*) FROM information_schema.tables WHERE table_schema=:schema AND table_type='BASE TABLE'"),{'schema':schema}).scalar_one()
        assert actual_tables==len(Base.metadata.tables),'runtime_schema_table_count_mismatch'
      report['actual_schema_tables']=actual_tables
      with factory() as db:db.add(models.User(id=1,email='synthetic@example.test',password_hash='not-a-password',role='buyer'));db.commit()
      data={'platform':'shopee','url':'https://shopee.vn/product/1/2','source':'synthetic_dev','data_kind':'synthetic','reviews':[{'source_review_id':'source-1','text':'SYNTHETIC A','rating':5},{'source_review_id':'source-1','text':'SYNTHETIC A','rating':5},{'source_review_id':None,'text':'SYNTHETIC same'},{'source_review_id':None,'text':'SYNTHETIC same'}]}
      with factory() as db:
        snapshot=save_collection(db,1,data);db.commit();sid=snapshot.id
        _,loaded=load_collection(db,sid,1);assert len(loaded['reviews'])==3
        assert sum(r['source_review_id'] is None for r in loaded['reviews'])==2
        count=db.scalar(select(func.count()).select_from(ex.CollectedReview))
        db.add(ex.CollectedReview(snapshot_id=sid,source_review_id=loaded['reviews'][0]['id'],content='SYNTHETIC conflicting row',payload='{}',sha256='0'*64))
        try:db.commit();raise AssertionError('unique_constraint_not_enforced')
        except IntegrityError:db.rollback()
        assert db.scalar(select(func.count()).select_from(ex.CollectedReview))==count
        db.add(ex.CollectedReview(snapshot_id=-999,source_review_id='fk-test',content='',payload='{}',sha256='0'*64))
        try:db.commit();raise AssertionError('foreign_key_not_enforced')
        except IntegrityError:db.rollback()
      engine.dispose()
      with factory() as db:
        _,again=load_collection(db,sid,1);assert again['reviews']==loaded['reviews']
        before=db.scalar(select(func.count()).select_from(ex.CollectionSnapshot))
        save_collection(db,1,data);db.rollback()
        assert db.scalar(select(func.count()).select_from(ex.CollectionSnapshot))==before
      report['stage']='dev_api_replay'
      api_checks=verify_api_replay(factory)
      report['api_checks']=api_checks
      report.update(status='PASS',stage='completed',checks={'schema_create':True,'insert_read':True,'source_dedup':True,'missing_ids_preserved':True,'unique':True,'foreign_keys':True,'transaction_rollback':True,'engine_reconnect':True,'checksum_reload':True},retained_schema=schema,cleanup='Retained synthetic schema; no DROP/TRUNCATE. Cleanup requires separate review.')
      engine.dispose()
    except Exception as exc:
      report['exception_type']=type(exc).__name__
      if type(exc) is ValueError:report['reason']=str(exc)
      else:report['status']='FAIL' if report['database_connected'] else 'BLOCKED'
    (out/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps({'result':str(out/'result.json'),**report},indent=2));return 0 if report['status']=='PASS' else 3
if __name__=='__main__':raise SystemExit(main())
