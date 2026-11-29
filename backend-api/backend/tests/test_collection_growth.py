"""All HTTP responses and Reader rows in this file are SYNTHETIC regression evidence."""
import json
import pytest
from services import marketplaces as m
from services.review_batches import merge_batches
from services.review_identity import prepare_collection


def http_pages(monkeypatch,pages,total=None,missing=False,restrict_after=None):
    calls=[]
    def get(url,**kwargs):
        from urllib.parse import urlsplit,parse_qs
        page=int(parse_qs(urlsplit(url).query)['pageNo'][0]);calls.append(page)
        if restrict_after and page>restrict_after:raise m.CollectionError('access_restricted','stop')
        count=pages[page-1] if page<=len(pages) else 0
        items=[{'reviewRateId':None if missing else str(page*100+i),'reviewContent':f'SYNTHETIC {page} {i}'} for i in range(count)]
        body={'success':True,'model':{'items':items,'paging':{'totalPages':len(pages),'totalItems':total or sum(pages)}}}
        return url,json.dumps(body).encode(),'application/json'
    monkeypatch.setattr(m,'bounded_get',get);monkeypatch.setattr('time.sleep',lambda _:None)
    return calls


def test_http_does_not_assume_ten_readable_reviews_per_page(monkeypatch):
    calls=http_pages(monkeypatch,[3]*10)
    log=[];rows,total,_,pages,_=m.lazada_reviews('https://www.lazada.vn/products/pdp-i123.html',20,progress=log)
    assert len(rows)==20 and pages==7 and calls==list(range(1,8))
    assert log[-1]['stop_reason']=='target_reached'
    assert [r['new_reviews'] for r in log]==[3,3,3,3,3,3,2]


def test_http_missing_ids_do_not_end_pagination_after_two_pages(monkeypatch):
    calls=http_pages(monkeypatch,[5]*6,missing=True)
    log=[];rows,_,_,pages,_=m.lazada_reviews('https://www.lazada.vn/products/pdp-i123.html',25,progress=log)
    assert len(rows)==25 and pages==5 and calls==[1,2,3,4,5]
    assert all(r['source_review_id'] is None for r in rows)


def test_http_restriction_preserves_completed_pages_and_exact_stop_reason(monkeypatch):
    calls=http_pages(monkeypatch,[5]*6,restrict_after=2)
    log=[];rows,_,_,pages,warning=m.lazada_reviews('https://www.lazada.vn/products/pdp-i123.html',1000,progress=log)
    assert len(rows)==10 and pages==2 and warning and calls==[1,2,3]
    assert log[-1]['stop_reason']=='access_restricted' and log[-1]['retained']==10


def reader_batch(n,stamp=1):
    return {'url':'https://www.lazada.vn/products/pdp-i123.html','platform':'lazada','source':'browser_page_import',
        'client_captured_at':f'2026-10-29T00:0{stamp}:00Z',
        'reviews':[{'source_review_id':None,'reader_batch_id':'batch-one','reader_record_key':f'record-{i+1}',
            'capture_context':f'view-{i//10+1}','text':f'SYNTHETIC {i}','rating':None,'images':[],'videos':[]} for i in range(n)]}


def test_cumulative_exports_grow_10_20_30_without_double_counting_local_reader_records():
    data=merge_batches([reader_batch(10,1),reader_batch(20,2),reader_batch(30,3)])
    assert len(data['reviews'])==30
    assert data['collection_progress']['input_records_this_request']==60
    assert data['collection_progress']['local_reader_matches_this_request']==30
    assert data['collection_progress']['reader_declared_views']==3
    assert data['collection_progress']['reader_batches']==1
    assert all(r['source_review_id'] is None for r in data['reviews'])


def test_append_cumulative_export_to_snapshot_does_not_replace_or_inflate():
    first=prepare_collection(merge_batches([reader_batch(10)]))
    second=merge_batches([reader_batch(20,2)],first)
    assert len(second['reviews'])==20 and second['collection_progress']['new_records_this_request']==10


def test_conflicting_local_keys_are_rejected_instead_of_silently_losing_review():
    one=reader_batch(10);two=reader_batch(20,2);two['reviews'][0]['text']='CONFLICTING SYNTHETIC TEXT'
    with pytest.raises(ValueError):merge_batches([one,two])


def test_distinct_reader_batches_keep_equal_missing_id_reviews_and_warn():
    one=reader_batch(10);two=reader_batch(10,2)
    for r in two['reviews']:r['reader_batch_id']='batch-two'
    data=merge_batches([one,two]);assert len(data['reviews'])==20
    assert data['collection_progress']['reader_batches']==2 and data['batch_warning']

def test_lazada_parent_budget_covers_http_and_browser_without_changing_other_platforms(monkeypatch):
    import io
    from services import collection_strategy as s
    observed=[]
    class Worker:
        stdin=io.StringIO();stdout=io.StringIO();returncode=0
        def communicate(self,body,timeout):
            observed.append(timeout)
            return json.dumps({'reviews':[]}),None
        def wait(self,timeout):return 0
    monkeypatch.setattr(s.subprocess,'Popen',lambda *a,**kw:Worker())
    s.collect_bounded('https://www.lazada.vn/products/pdp-i123.html',1000,mode='http')
    s.collect_bounded('https://shopee.vn/product/1/2',1000,mode='http')
    assert observed==[300,105]
    assert m.LAZADA_HTTP_BUDGET_SECONDS>=100 and m.LAZADA_HTTP_BUDGET_SECONDS+65<300