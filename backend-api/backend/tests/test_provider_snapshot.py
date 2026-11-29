import json
import pytest
import httpx
from services.provider_snapshot import BrightDataSnapshotProvider
from services.marketplaces import CollectionError
URL='https://www.lazada.vn/products/pdp-i13326005147-s116386241186.html'
C={'product_url':'product','text':'body','source_review_id':'rid','rating':'stars'}
def provider(rows):
    def transport(request):
        assert request.method=='GET' and request.url.host=='api.brightdata.com'
        assert '/snapshot/' in request.url.path
        return httpx.Response(200,json=rows)
    return BrightDataSnapshotProvider(URL,'approved-snapshot','TEST_NOT_SECRET',C,httpx.MockTransport(transport))
def test_completed_export_id_dedup_and_nulls_no_collection_trigger():
    rows=[{'product':URL,'body':'SYNTHETIC','rid':x,'stars':5} for x in ['1','1',None,None]]
    value=provider(rows).fetch_reviews('13326005147',10)
    assert len(value['reviews'])==3
    assert value['reviews'][1]['source_review_id'] is None
    assert value['provider_metadata']['collection_triggered_by_app'] is False
    assert 'TEST_NOT_SECRET' not in repr(provider(rows))
def test_wrong_product_rejected():
    p=provider([{'product':'https://www.lazada.vn/products/pdp-i999-s123.html','body':'SYNTHETIC','rid':'1'}])
    with pytest.raises(CollectionError):p.fetch_reviews('13326005147',10)
def test_unverified_schema_never_makes_request():
    p=BrightDataSnapshotProvider(URL,'approved','TEST',{})
    with pytest.raises(CollectionError) as e:p.fetch_reviews('13326005147',10)
    assert e.value.code=='provider_schema_unverified'
def test_rating_not_fabricated():
    p=provider([{'product':URL,'body':'SYNTHETIC','rid':'1','stars':'5 stars'}])
    with pytest.raises(CollectionError):p.fetch_reviews('13326005147',10)
