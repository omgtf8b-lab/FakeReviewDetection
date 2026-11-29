import pytest
from test_incremental_page_pipeline import MemoryObjects,batch,URL
from services.reader_sync import persist_reader_batch
from services.review_repository import load_collection,save_live_collection
import extended_models as ex

def reader(ids):return {**batch(ids),'source':'browser_page_import'}

def test_reader_pages_retry_manifest_and_analysis_input_are_stable():
    db=MemoryObjects()
    first,s1=persist_reader_batch(db,7,reader(['1','2']))
    second,s2=persist_reader_batch(db,7,reader(['1','2','3']),first.id)
    retry,s3=persist_reader_batch(db,7,reader(['1','2','3']),second.id)
    assert s1['new_reviews']==2 and s2['new_reviews']==1 and s3['new_reviews']==0
    assert s3['review_rows_written']==0
    assert len(db.tables[ex.CollectedReview])==3
    assert len(load_collection(db,retry.id,7)[1]['reviews'])==3
    assert db.commits==0 # caller must commit evidence + job checkpoint atomically

def test_reader_append_http_preserves_provenance_without_combined_row_copies():
    db=MemoryObjects();base=save_live_collection(db,7,batch(['1','2']))
    root,stats=persist_reader_batch(db,7,reader(['2','3']),base.id)
    _,data=load_collection(db,root.id,7)
    assert len(data['reviews'])==3 and len(db.tables[ex.CollectedReview])==3
    assert [r['collection_method'] for r in data['reviews']]==['lazada_public_reviews_endpoint']*2+['browser_page_import']
    assert stats['source_duplicates']==1 and stats['new_reviews']==1
    assert data['source']=='user_supplied_batch_import'

def test_reader_null_ids_same_batch_retry_and_owner_boundary():
    db=MemoryObjects();data=reader([]);data['reviews']=[{'text':'same','source_review_id':None}]*2
    root,_=persist_reader_batch(db,7,data)
    again,stats=persist_reader_batch(db,7,data,root.id)
    assert stats['new_reviews']==0
    assert len(load_collection(db,again.id,7)[1]['reviews'])==2
    assert all(r['source_review_id'] is None for r in load_collection(db,again.id,7)[1]['reviews'])
    with pytest.raises(LookupError):persist_reader_batch(db,8,data,root.id)

def test_cross_product_rejected_before_new_rows():
    db=MemoryObjects();root,_=persist_reader_batch(db,7,reader(['1']))
    before=len(db.tables[ex.CollectedReview]);other={**reader(['2']),'url':'https://www.lazada.vn/products/pdp-i999-s456.html'}
    with pytest.raises(ValueError):persist_reader_batch(db,7,other,root.id)
    assert len(db.tables[ex.CollectedReview])==before


def test_authenticated_sync_commits_job_and_snapshot_before_analysis_failure(monkeypatch):
    from types import SimpleNamespace
    from routers import product_links as api
    db=MemoryObjects();db.tables[ex.ProductLinkAnalysis]=[];jobs=[];committed=[]
    def commit():
        db.commits+=1
        for job in db.tables[ex.ProductLinkAnalysis]:
            import json
            if job.result and json.loads(job.result).get('_job_checkpoint'):
                sid=json.loads(job.result)['snapshot_id']
                assert load_collection(db,sid,job.user_id)[1]['reviews']
                committed.append(sid)
    db.commit=commit;db.rollback=lambda:None
    db.get=lambda model,key:next((j for j in db.tables.get(model,[]) if j.id==key),None)
    db.__class__.__enter__=lambda self:self;db.__class__.__exit__=lambda self,*args:None
    tasks=SimpleNamespace(add_task=lambda *args:jobs.append(args))
    body=api.ReaderSyncInput(url=URL,input_method='browser',consent_to_store=True,data_kind='synthetic',
        reviews=[{'source_review_id':'1','text':'SYNTHETIC evidence','rating':5}])
    result=api.sync_reader(body,tasks,db,SimpleNamespace(id=7))
    assert committed and result['reader_sync']['stored_reviews']==1
    monkeypatch.setattr(api,'SessionLocal',lambda:db)
    monkeypatch.setattr(api,'analyze',lambda *args:(_ for _ in ()).throw(RuntimeError('SYNTHETIC model failure')))
    fn,*args=jobs[0];fn(*args)
    import json
    job=db.tables[ex.ProductLinkAnalysis][0];failure=json.loads(job.result)
    assert job.status=='failed' and failure['stored_review_count']==1
    assert failure['reader_sync']['snapshot_id']==committed[0]
    assert load_collection(db,committed[0],7)[1]['reviews'][0]['source_review_id']=='1'
