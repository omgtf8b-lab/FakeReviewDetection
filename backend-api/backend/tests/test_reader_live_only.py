from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from routers import product_links as api

def test_url_job_contract_is_preserved(monkeypatch):
    sentinel=SimpleNamespace(id=42)
    called=[]
    monkeypatch.setattr(api,'reserve',lambda *args:sentinel)
    monkeypatch.setattr(api,'output',lambda row:{'id':row.id})
    tasks=SimpleNamespace(add_task=lambda *args:called.append(args))
    result=api.submit(api.LinkInput(url='https://www.lazada.vn/products/pdp-i123-s456.html'),tasks,None,None)
    assert result['id']==42 and called[0][0] is api.run_job

def test_reader_sync_requires_explicit_consent_before_db_access():
    body=api.ReaderSyncInput(url='https://www.lazada.vn/products/pdp-i123-s456.html',reviews=[{'text':'Test'}])
    with pytest.raises(HTTPException) as error:api.sync_reader(body,None,None,None)
    assert error.value.status_code==403

def test_reader_analysis_has_no_database_or_collector(monkeypatch):
    def fail(*args,**kwargs):raise AssertionError('Forbidden collector or DB call')
    monkeypatch.setattr(api,'SessionLocal',fail)
    body=api.ReviewImport(url='https://www.lazada.vn/products/pdp-i123-s456.html',input_method='browser',
        reviews=[{'source_review_id':'observed-1','text':'Nội dung mẫu kiểm thử','rating':5}])
    result=api.analyze_reader(body,SimpleNamespace(id=7))
    assert result['provenance']['persisted'] is False
    assert result['purchase_support']['score'] is None
    assert result['reviews'][0]['source_review_id']=='observed-1'


def test_anonymous_reader_progress_is_accepted_without_source_ids():
    progress={'view_basis':'content_only_context_uncertain','captures':1,'declared_views':1,
        'latest_visible_reviews':1,'latest_new_reviews':1,'latest_duplicate_source_ids':0,
        'latest_same_view_matches':0,'stored_in_batch':1,'unsaved_due_to_limit':0,
        'stop_reason':'waiting_for_user_navigation'}
    body=api.ReaderSyncInput(url='https://www.lazada.vn/products/pdp-i123-s456.html',
        input_method='browser',reviews=[{'source_review_id':None,'text':'Nội dung bình luận'}],reader_progress=progress)
    assert body.reader_progress.view_basis=='content_only_context_uncertain'
    assert body.reviews[0].source_review_id is None
