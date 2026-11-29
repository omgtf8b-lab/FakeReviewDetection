"""Focused pipeline/manifest checks with ORM-object doubles; no DB/network/services."""
from datetime import datetime,timezone
import operator,json
import pytest
import extended_models as ex
from services.crawl_pipeline import crawl_to_database,analyze_from_database
from services.review_repository import load_collection
from services.collection_stream import consume_events,StreamError


class Query:
    def __init__(self,rows):self.rows=list(rows)
    def filter(self,*conditions):
        for condition in conditions:
            assert condition.operator==operator.eq
            self.rows=[r for r in self.rows if getattr(r,condition.left.key)==condition.right.value]
        return self
    def filter_by(self,**values):
        self.rows=[r for r in self.rows if all(getattr(r,k)==v for k,v in values.items())];return self
    def yield_per(self,n):return iter(self.rows)
    def first(self):return self.rows[0] if self.rows else None
    def order_by(self,*args):self.rows.sort(key=lambda r:r.id);return self
    def all(self):return self.rows


class MemoryObjects:
    def __init__(self):self.tables={ex.CollectionSnapshot:[],ex.CollectedReview:[]};self.commits=0
    def query(self,model):return Query(self.tables[model])
    def add(self,row):
        table=self.tables[type(row)];row.id=len(table)+1;row.created_at=datetime.now(timezone.utc);table.append(row)
    def flush(self):pass
    def commit(self):self.commits+=1
    def refresh(self,row):pass


URL='https://www.lazada.vn/products/pdp-i13326005147-s116386241186.html'
def batch(ids,index=1):
    return {'platform':'lazada','url':URL,'source':'lazada_public_reviews_endpoint','reported_total':35,
        'data_kind':'synthetic','collection_status':'reviews_collected','collection_page':index,
        'reviews':[{'source_review_id':i,'text':'SYNTHETIC '+str(i),'rating':5,'language':'vi'} for i in ids]}


def collector(pages,fail=False):
    def run(url,limit,on_batch=None):
        rows=[]
        for p in pages:
            if on_batch:on_batch(p)
            rows.extend(p['reviews'])
        return {'platform':'lazada','url':URL,'source':'lazada_public_reviews_endpoint','data_kind':'synthetic',
            'collection_status':'access_restricted' if fail else 'reviews_collected',
            'collection_message':'SYNTHETIC denied page' if fail else 'SYNTHETIC collected',
            'reported_total':35,'reviews':[] if fail else rows}
    return run


def test_commits_pages_before_collector_returns_and_replays_whole_manifest():
    db=MemoryObjects();checkpoints=[];before=[]
    def run(url,limit,on_batch):
        on_batch(batch(['1','2'],1));before.append(db.commits)
        on_batch(batch(['2','3'],2));before.append(db.commits)
        return batch(['1','2','3'],2)
    snapshot=crawl_to_database(db,7,URL,collector=run,on_saved=lambda s:checkpoints.append(s.id))
    assert before==[1,2] and len(db.tables[ex.CollectedReview])==3
    _,data=load_collection(db,snapshot.id,7)
    assert [r['source_review_id'] for r in data['reviews']]==['1','2','3']
    assert data['storage_schema']=='review-page-manifest-v1' and len(data['page_snapshots'])==2
    assert snapshot._live_ingestion['review_rows_written_this_run']==3
    assert len(checkpoints)==3


def test_serial_retry_reuses_page_rows_and_manifest_without_rewriting_history():
    db=MemoryObjects();run=collector([batch(['1','2'],1),batch(['2','3'],2)])
    first=crawl_to_database(db,7,URL,collector=run);old={r.id:r.payload for r in db.tables[ex.CollectionSnapshot]}
    again=crawl_to_database(db,7,URL,collector=run)
    assert first.id==again.id and len(db.tables[ex.CollectedReview])==3
    assert old=={r.id:r.payload for r in db.tables[ex.CollectionSnapshot]}
    assert again._live_ingestion['review_rows_written_this_run']==0


def test_restriction_retains_committed_page_and_analysis_uses_db_records():
    db=MemoryObjects();snapshot=crawl_to_database(db,7,URL,collector=collector([batch(['1','2'])],fail=True))
    def analyze(data,inspect):
        assert len(data['reviews'])==2 and data['collection_stop_status']=='access_restricted'
        return {'count':len(data['reviews'])}
    _,result=analyze_from_database(db,snapshot.id,7,analyzer=analyze)
    assert result['count']==2 and result['storage']['persisted_before_analysis']


def test_worker_exception_leaves_last_checkpoint_replayable():
    db=MemoryObjects();saved=[]
    def run(url,limit,on_batch):
        on_batch(batch(['1']));raise StreamError('SYNTHETIC worker crash')
    with pytest.raises(StreamError):crawl_to_database(db,7,URL,collector=run,on_saved=lambda s:saved.append(s.id))
    assert len(saved)==1 and db.commits==1
    assert len(load_collection(db,saved[0],7)[1]['reviews'])==1


def test_foreign_owner_reference_and_corrupt_page_are_rejected():
    db=MemoryObjects();snapshot=crawl_to_database(db,7,URL,collector=collector([batch(['1'])]))
    with pytest.raises(LookupError):load_collection(db,snapshot.id,8)
    db.tables[ex.CollectedReview][0].payload='corrupt'
    with pytest.raises(ValueError):load_collection(db,snapshot.id,7)


def test_missing_ids_remain_null_and_multiplicity_is_preserved():
    db=MemoryObjects();snapshot=crawl_to_database(db,7,URL,collector=collector([batch([None,None],1),batch([None],2)]))
    rows=load_collection(db,snapshot.id,7)[1]['reviews']
    assert len(rows)==3 and all(r['source_review_id'] is None for r in rows)
    assert len({r['id'] for r in rows})==3


def test_frame_consumer_delivers_page_before_final_result_and_does_not_hide_db_error():
    events=iter([{'event':'page','data':batch(['1'])},{'event':'result','data':batch(['1'])},None]);seen=[]
    assert consume_events(lambda:next(events),lambda d:seen.append(d))['reviews']
    assert len(seen)==1
    events=iter([{'event':'page','data':batch(['1'])}])
    def failed(data):raise ValueError('SYNTHETIC DB write error')
    with pytest.raises(ValueError,match='SYNTHETIC DB'):consume_events(lambda:next(events),failed)


def test_unknown_final_records_not_emitted_as_page_are_not_silently_discarded():
    db=MemoryObjects()
    def run(url,limit,on_batch):
        on_batch(batch(['1']))
        return batch(['1',None])
    snap=crawl_to_database(db,7,URL,collector=run)
    rows=load_collection(db,snap.id,7)[1]['reviews']
    assert len(rows)==2 and rows[-1]['source_review_id'] is None


def test_different_product_final_response_cannot_relabel_saved_pages():
    db=MemoryObjects();saved=[]
    def run(url,limit,on_batch):
        on_batch(batch(['1']));return {**batch(['2']),'url':'https://www.lazada.vn/products/pdp-i999-s1.html'}
    with pytest.raises(ValueError,match='product mismatch'):
        crawl_to_database(db,7,URL,collector=run,on_saved=lambda s:saved.append(s.id))
    assert len(load_collection(db,saved[0],7)[1]['reviews'])==1


def test_jsonl_transport_real_child_is_synthetic_only_and_commits_before_final(monkeypatch):
    import subprocess,sys
    from services.collection_stream import collect_streamed
    original=subprocess.Popen
    child="import sys,json;json.load(sys.stdin);d="+repr(batch(['1']))+";print(json.dumps({'event':'page','data':d}),flush=True);print(json.dumps({'event':'result','data':d}),flush=True)"
    def spawn(args,**kwargs):
        assert args[1:]==['-m','services.collection_strategy','--stream']
        return original([sys.executable,'-c',child],**kwargs)
    monkeypatch.setattr(subprocess,'Popen',spawn)
    seen=[];result=collect_streamed(URL,1000,'auto',lambda p:seen.append(p),5)
    assert len(seen)==1 and result['data_kind']=='synthetic'


def test_job_function_path_checkpoint_then_analyze_persisted_manifest_without_db_service(monkeypatch):
    from routers import product_links as api
    db=MemoryObjects();job=ex.ProductLinkAnalysis(id=1,user_id=7,url=URL,platform='lazada',status='queued',created_at=datetime.now(timezone.utc))
    db.__class__.__enter__=lambda self:self
    db.__class__.__exit__=lambda self,*args:None
    db.get=lambda model,pk:job
    db.rollback=lambda:None
    states=[]
    def commit():
        db.commits+=1
        if job.result:states.append(json.loads(job.result))
        manifests=[x for x in db.tables[ex.CollectionSnapshot] if json.loads(x.payload).get('storage_schema')=='review-page-manifest-v1']
        if manifests and job.status=='running':
            assert json.loads(job.result)['snapshot_id']==manifests[-1].id
    db.commit=commit
    monkeypatch.setattr(api,'SessionLocal',lambda:db)
    monkeypatch.setattr(api,'collect',collector([batch(['1','2'],1),batch(['2','3'],2)]))
    api.run_job(1,api.LinkInput(url=URL))
    assert job.status=='completed'
    value=json.loads(job.result)
    assert value['summary']['observed_reviews']==3
    assert value['purchase_support']['score'] is None
    assert value['ingestion']['review_rows_written_this_run']==3
    assert value['provenance']['checksum_basis']=='page_manifest_and_verified_leaf_hashes'
    page_states=[s for s in states if s.get('stage')=='page_saved']
    counts=[s['review_count'] for s in page_states]
    assert counts[0]==2 and counts[-1]==3 and counts==sorted(counts) and set(counts)=={2,3}
    assert len(db.tables[ex.CollectedReview])==3


def test_running_api_output_exposes_committed_page_count_without_premature_analysis():
    from routers.product_links import output
    from types import SimpleNamespace
    row=SimpleNamespace(id=1,url=URL,platform='lazada',status='running',created_at=datetime.now(timezone.utc),
        result=json.dumps({'_job_checkpoint':True,'snapshot_id':123,'stage':'page_saved','review_count':10,'page_batches':1}))
    value=output(row)
    assert value['result'] is None and value['progress']['review_count']==10
    assert value['progress']['stage']=='page_saved'


def test_lazada_http_page_callback_is_saved_before_next_page_restriction(monkeypatch):
    from services import marketplaces
    from urllib.parse import urlsplit,parse_qs
    import time
    db=MemoryObjects();calls=[]
    def public_fixture(url,**kwargs):
        page=int(parse_qs(urlsplit(url).query)['pageNo'][0]);calls.append(page)
        if page==2:
            assert db.commits>=1
            raise marketplaces.CollectionError('access_restricted','SYNTHETIC next page denied')
        payload={'success':True,'model':{'item':{'itemTitle':'SYNTHETIC'},'paging':{'totalItems':35,'totalPages':4},'items':[
            {'reviewRateId':'synthetic-1','reviewContent':'SYNTHETIC one','rating':5},
            {'reviewRateId':'synthetic-2','reviewContent':'SYNTHETIC two','rating':4}]}}
        return url,json.dumps(payload).encode(),'application/json'
    monkeypatch.setattr(marketplaces,'bounded_get',public_fixture);monkeypatch.setattr(time,'sleep',lambda *_:None)
    def run(url,limit,on_batch):
        def save(data):on_batch({**data,'data_kind':'synthetic'})
        return {**marketplaces.collect(url,limit,on_batch=save),'data_kind':'synthetic'}
    snapshot=crawl_to_database(db,7,URL,collector=run)
    value=load_collection(db,snapshot.id,7)[1]
    assert calls==[1,2] and len(value['reviews'])==2
    assert value['collection_stop_reason']=='access_restricted'
    assert len(db.tables[ex.CollectedReview])==2


def test_existing_short_link_resolution_remains_supported_without_mixing_known_products():
    db=MemoryObjects()
    def run(url,limit):
        return {**batch(['1']),'platform':'shopee','url':'https://shopee.vn/product/1/2','source':'public_page_structured_data'}
    snapshot=crawl_to_database(db,7,'https://s.shopee.vn/abcd',collector=run)
    assert load_collection(db,snapshot.id,7)[1]['url']=='https://shopee.vn/product/1/2'


def test_snapshot_export_distinguishes_manifest_checksum_from_materialized_dataset_checksum():
    from routers.product_links import snapshot_data
    from services.review_repository import digest,encode
    from types import SimpleNamespace
    from datetime import timedelta
    db=MemoryObjects();snapshot=crawl_to_database(db,7,URL,collector=collector([batch(['1']),batch(['2'],2)]))
    snapshot.created_at=datetime(2026,11,1,10,0,tzinfo=timezone(timedelta(hours=7)))
    value=snapshot_data(snapshot.id,db=db,user=SimpleNamespace(id=7))
    assert value['sha256']==snapshot.sha256
    assert value['dataset_sha256']==digest(encode(value['dataset']))
    assert len(value['dataset']['reviews'])==2
    assert value['checksum_basis']=='page_manifest_and_verified_leaf_hashes'
    assert value['captured_at'].endswith('+07:00')


def test_checkpoint_is_staged_in_same_commit_as_page_and_manifest():
    db=MemoryObjects();staged=[];committed=[];notified=[]
    def stage(snapshot):
        staged.append(snapshot.id)
        assert len(load_collection(db,snapshot.id,7)[1]['reviews'])>=1
    def commit():
        assert staged, 'A page must not commit without its job checkpoint'
        committed.append(staged[-1]);db.commits+=1
    db.commit=commit
    crawl_to_database(db,7,URL,collector=collector([batch(['1']),batch(['2'],2)]),
        before_commit=stage,on_saved=lambda s:notified.append((s.id,committed[-1])))
    assert len(committed)==3
    assert all(snapshot_id==checkpoint_id for snapshot_id,checkpoint_id in notified)


def test_checkpoint_staging_failure_does_not_commit_or_acknowledge_page():
    db=MemoryObjects();notified=[]
    def rejected(snapshot):raise RuntimeError('SYNTHETIC checkpoint rejected')
    with pytest.raises(RuntimeError,match='checkpoint rejected'):
        crawl_to_database(db,7,URL,collector=collector([batch(['1'])]),
            before_commit=rejected,on_saved=lambda s:notified.append(s.id))
    assert db.commits==0 and notified==[]
    # ORM doubles retain pending objects; rollback/isolation requires PostgreSQL acceptance.


def test_interrupted_job_checkpoint_preserves_user_policy_for_replay(monkeypatch):
    from routers import product_links as api
    db=MemoryObjects()
    job=ex.ProductLinkAnalysis(id=1,user_id=7,url=URL,platform='lazada',status='queued',created_at=datetime.now(timezone.utc))
    db.__class__.__enter__=lambda self:self
    db.__class__.__exit__=lambda self,*args:None
    db.get=lambda model,pk:job
    db.rollback=lambda:None
    def interrupted(url,limit,on_batch):
        on_batch(batch(['1']))
        raise StreamError('SYNTHETIC worker interrupted after first page')
    monkeypatch.setattr(api,'SessionLocal',lambda:db)
    monkeypatch.setattr(api,'collect',interrupted)
    policy=api.PurchasePolicy(min_reviews=60)
    api.run_job(1,api.LinkInput(url=URL,analysis_mode='all',reference_threshold=65,purchase_policy=policy))
    assert job.status=='failed'
    failed=json.loads(job.result)
    assert failed['stored_review_count']==1
    _,data=load_collection(db,failed['snapshot_id'],7)
    assert data['analysis_mode']=='all'
    assert data['reference_threshold']==65
    assert data['purchase_policy']==policy.model_dump()
    assert data['reviews'][0]['source_review_id']=='1'


@pytest.mark.parametrize('fail_at',[1,2])
def test_postcommit_refresh_failure_recovers_durable_job_checkpoint(monkeypatch,fail_at):
    from routers import product_links as api
    db=MemoryObjects()
    job=ex.ProductLinkAnalysis(id=1,user_id=7,url=URL,platform='lazada',status='queued',created_at=datetime.now(timezone.utc))
    db.__class__.__enter__=lambda self:self
    db.__class__.__exit__=lambda self,*args:None
    db.get=lambda model,pk:job
    committed_result=[None];failed_once=[False];refresh_count=[0]
    def commit():
        db.commits+=1;committed_result[0]=job.result
    def rollback():job.result=committed_result[0]
    def refresh(obj):
        if not isinstance(obj,ex.CollectionSnapshot):return
        refresh_count[0]+=1
        if refresh_count[0]==fail_at:
            assert json.loads(committed_result[0])['snapshot_id']==obj.id
            failed_once[0]=True
            raise RuntimeError('SYNTHETIC postcommit refresh failed')
    db.commit=commit;db.rollback=rollback;db.refresh=refresh
    monkeypatch.setattr(api,'SessionLocal',lambda:db)
    monkeypatch.setattr(api,'collect',collector([batch(['1']),batch(['2'],2)]))
    api.run_job(1,api.LinkInput(url=URL))
    assert job.status=='failed' and failed_once[0]
    result=json.loads(job.result)
    assert result['stored_review_count']==fail_at
    assert len(load_collection(db,result['snapshot_id'],7)[1]['reviews'])==fail_at
