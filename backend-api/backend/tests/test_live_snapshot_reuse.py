import pytest
"""Repository doubles only: no SQLite/PostgreSQL database is created or connected."""
import copy
import json
from types import SimpleNamespace
from services import review_repository as repo
from services.review_identity import prepare_collection


def data(ids=('a','b')):
    return {'url':'https://www.lazada.vn/products/pdp-i13326005147-s116386241186.html','platform':'lazada',
            'source':'lazada_public_reviews_endpoint','reviews':[{'source_review_id':i,'text':'SYNTHETIC '+str(i),'rating':5} for i in ids],
            'reported_total':35,'collection_status':'reviews_collected'}


class Query:
    def __init__(self,rows):self.rows=rows
    def filter(self,*args):return self
    def yield_per(self,n):return iter(self.rows)


class DB:
    def __init__(self,rows=()):self.rows=list(rows)
    def query(self,*args):return Query(self.rows)


def previous(value):
    payload=repo.encode({**prepare_collection(value),'storage_schema':'review-rows-v1'})
    return SimpleNamespace(id=123,payload=payload,sha256=repo.digest(payload))


def setup(monkeypatch,rows):
    writes=[]
    monkeypatch.setattr(repo,'save_collection',lambda db,uid,value:(writes.append(value) or SimpleNamespace(id=456)))
    monkeypatch.setattr(repo,'load_collection',lambda db,sid,uid:(None,None))
    return DB(rows),writes


def test_same_ids_same_evidence_reuses_snapshot_ignoring_only_observation_time(monkeypatch):
    old=data();old['captured_at']='2026-10-30T00:00:00Z';db,writes=setup(monkeypatch,[previous(old)])
    fresh=data();fresh['captured_at']='2026-11-01T00:00:00Z';snapshot=repo.save_live_collection(db,1,fresh)
    assert snapshot.id==123 and writes==[]
    assert snapshot._live_ingestion['new_source_ids']==0 and snapshot._live_ingestion['review_rows_written_this_run']==0


def test_new_id_counts_overlap_and_preserves_changed_snapshot(monkeypatch):
    db,writes=setup(monkeypatch,[previous(data())]);snapshot=repo.save_live_collection(db,1,data(('b','c')))
    assert len(writes)==1 and snapshot._live_ingestion['new_source_ids']==1
    assert snapshot._live_ingestion['previously_seen_source_ids']==1


def test_changed_text_never_reuses_old_evidence(monkeypatch):
    db,writes=setup(monkeypatch,[previous(data())]);value=data();value['reviews'][0]['text']='SYNTHETIC changed review'
    repo.save_live_collection(db,1,value);assert len(writes)==1


def test_missing_ids_are_not_guessed_as_same_review(monkeypatch):
    value=data((None,));db,writes=setup(monkeypatch,[previous(value)])
    snapshot=repo.save_live_collection(db,1,value);assert len(writes)==1 and snapshot._live_ingestion['missing_source_ids']==1


def test_other_product_and_synthetic_evidence_do_not_hide_new_ids(monkeypatch):
    other=data();other['url']='https://www.lazada.vn/products/pdp-i999-s1.html'
    synthetic=data();synthetic['data_kind']='synthetic'
    db,writes=setup(monkeypatch,[previous(other),previous(synthetic)])
    result=repo.save_live_collection(db,1,data());assert result._live_ingestion['new_source_ids']==2


def test_corrupt_snapshot_never_reused(monkeypatch):
    bad=previous(data());bad.sha256='invalid';db,writes=setup(monkeypatch,[bad])
    result=repo.save_live_collection(db,1,data());assert len(writes)==1 and not result._live_ingestion['snapshot_reused']


@pytest.mark.parametrize('count',[1,6,10])
def test_accessible_small_batches_do_not_wait_for_purchase_threshold(monkeypatch,count):
    db,writes=setup(monkeypatch,[])
    result=repo.save_live_collection(db,1,data(tuple(str(i) for i in range(count))))
    assert len(writes[0]['reviews'])==count
    assert result._live_ingestion['review_rows_written_this_run']==count


def test_job_failure_after_analysis_does_not_discard_saved_snapshot_checkpoint(monkeypatch):
    from routers import product_links as api
    from datetime import datetime,timezone
    row=SimpleNamespace(id=7,user_id=1,status='queued',result=None)
    snapshot=SimpleNamespace(id=123,created_at=datetime.now(timezone.utc),sha256='synthetic-sha',source='synthetic_test')
    commits=[]
    class DBJob:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def get(self,*args):return row
        def commit(self):commits.append(row.result)
        def refresh(self,*args):pass
        def rollback(self):pass
        def query(self,*args):return self
        def filter_by(self,**kwargs):return self
        def first(self):return snapshot
    db=DBJob();stored=[]
    monkeypatch.setattr(api,'SessionLocal',lambda:db)
    monkeypatch.setattr(api,'crawl_to_database',lambda *args,**kwargs:(stored.append(snapshot) or snapshot))
    def fail_analysis(*args,**kwargs):
        assert json.loads(commits[-1])['snapshot_id']==123
        raise ValueError('SYNTHETIC failed model')
    monkeypatch.setattr(api,'analyze_from_database',fail_analysis)
    monkeypatch.setattr(api,'load_collection',lambda *args:(snapshot,{'reviews':[]}))
    api.run_job(7,api.LinkInput(url=data()['url']))
    assert stored==[snapshot] and row.status=='failed'
    assert json.loads(row.result)['snapshot_id']==123


@pytest.mark.parametrize('source,expected',[('lazada_public_reviews_endpoint','12345'),('shopee_public_reviews_endpoint','12345'),('user_written_review',None),('browser_page_import',None)])
def test_legacy_ids_need_verified_transport_provenance(source,expected):
    from services.review_identity import historical_source_id
    assert historical_source_id({'source':source},{'id':12345})==expected
    assert historical_source_id({'source':source},{'id':12345,'source_review_id':None}) is None
    assert historical_source_id({'source':source},{'id':'local-12345'}) is None
