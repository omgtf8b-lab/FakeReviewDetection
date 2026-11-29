"""All scale datasets here are synthetic; never evidence of marketplace collection."""
import pytest
from services.review_batches import merge_batches
from services.review_identity import prepare_collection
from services.link_analysis import analyze


def batch(start,count,stamp='2026-10-29T00:00:00Z',missing=False):
    return {'url':'https://www.lazada.vn/products/pdp-i123-s456.html','platform':'lazada',
        'source':'browser_page_import','client_captured_at':stamp,'reported_total':2000,
        'reviews':[{'id':str(i+1),'source_review_id':None if missing else str(i+1),
          'text':f'Nội dung tổng hợp tốt số {i}','language':'vi','rating':4} for i in range(start,start+count)]}


@pytest.mark.parametrize('n',[100,1000,2000])
@pytest.mark.parametrize('mode',['first_1000','all'])
def test_scope_counts_and_raw_evidence_are_not_fabricated(n,mode):
    data=prepare_collection(merge_batches([batch(i,min(100,n-i)) for i in range(0,n,100)],analysis_mode=mode))
    result=analyze(data)
    selected=min(n,1000) if mode=='first_1000' else n
    assert len(data['reviews'])==n
    assert len(result['reviews'])==selected
    assert result['scope']['collected_records']==n
    assert result['summary']['metadata_coverage']['ratings']==n
    assert result['summary']['metadata_coverage']['records']==n
    assert result['scope']['selected_records']==selected
    assert result['scope']['groups']['low_signals']==selected
    assert result['scope']['sentiment']['counts']['positive']==selected
    assert result['scope']['coverage_ratio']==n/2000
    assert result['scope']['purchase_recommendation'] is None
    assert result['scope']['trend_status']=='insufficient_model_or_sample_evidence'


def test_reimport_same_batch_is_idempotent_but_missing_ids_across_new_batches_preserve_evidence():
    one=batch(0,2,missing=True)
    base=prepare_collection(merge_batches([one]))
    same=merge_batches([one],base)
    assert len(same['reviews'])==2
    later=batch(0,2,stamp='2026-10-29T01:00:00Z',missing=True)
    result=analyze(prepare_collection(merge_batches([later],base,analysis_mode='all')))
    assert len(result['reviews'])==4
    assert result['scope']['coverage_ratio'] is None
    assert result['scope']['unique_source_ids']==0


def test_source_ids_deduplicate_across_batches_and_other_products_are_rejected():
    result=merge_batches([batch(0,100),batch(50,100)])
    assert len(result['reviews'])==150
    assert result['batch_source_duplicates_removed']==50
    bad=batch(0,1);bad['url']='https://www.lazada.vn/products/pdp-i999-s456.html'
    with pytest.raises(ValueError):merge_batches([batch(0,1),bad])


def test_csv_can_import_2000_short_records_and_still_has_a_request_bound():
    from services.review_csv import parse_review_csv
    assert len(parse_review_csv(b'text\n'+b'SYNTHETIC\n'*2000))==2000
    with pytest.raises(ValueError):parse_review_csv(b'text\n'+b'x\n'*20001)


def test_public_adapter_preserves_real_partial_records_without_retrying_restriction(monkeypatch):
    import json
    from services import marketplaces as m
    calls=[]
    def get(url,**kwargs):
        calls.append(url)
        if len(calls)>1:raise m.CollectionError('access_restricted','stop')
        return url,json.dumps({'data':{'ratings':[{'cmtid':i,'comment':'SYNTHETIC','rating_star':4} for i in range(50)]}}).encode(),'application/json'
    monkeypatch.setattr(m,'bounded_get',get)
    monkeypatch.setattr('time.sleep',lambda _:None)
    rows,total=m.shopee_reviews('https://shopee.vn/product/1/2',1000)
    assert len(rows)==50 and len(calls)==2


def test_append_to_legacy_single_snapshot_does_not_duplicate_same_missing_id_batch():
    raw=batch(0,5,missing=True)
    legacy=prepare_collection(raw)
    value=merge_batches([raw],legacy,analysis_mode='all')
    assert len(value['reviews'])==5
    assert len(value['batch_manifest'])==1



def test_extraction_fragments_do_not_consume_the_eligible_sample_budget():
    data=batch(0,1002)
    data['reviews'][0]['text']='Design:'
    result=analyze(prepare_collection(merge_batches([data])))
    assert result['scope']['collected_records']==1002
    assert result['scope']['selected_records']==1001
    assert result['scope']['analyzed_records']==1000
    assert result['scope']['groups']['uncertain']==1
