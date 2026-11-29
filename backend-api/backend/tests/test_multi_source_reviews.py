from datetime import datetime,timedelta,timezone
import pytest
from test_product_links import client
from services.authorized_reviews import ReviewGrant,collect_authorized
from services.marketplaces import CollectionError
from services.dataset_audit import audit_rows
from services.review_csv import parse_review_csv


def test_csv_api_provenance_checksum_replay_and_owner(client):
    c,_=client
    csv='source_review_id,text,rating,language\noriginal-1,"Nội dung, có dấu",4,vi\n,"Nội dung giống nhau",5,vi\n,"Nội dung giống nhau",5,vi\n'
    reply=c.post('/api/product-links/import-csv',data={'url':'https://shopee.vn/product/1/2'},
        files={'file':('reviews.csv',csv.encode(),'text/csv')})
    assert reply.status_code==202
    result=c.get('/api/product-links/'+str(reply.json()['id'])).json()['result']
    assert result['source']=='user_supplied_csv_import'
    assert result['source_category']=='imported_csv'
    assert result['provenance']['fresh_collection_this_run'] is False
    assert len(result['reviews'])==3 and result['summary']['source_review_ids']==1
    sid=result['provenance']['snapshot_id']
    replay=c.post(f'/api/product-links/snapshots/{sid}/analyze').json()
    repeated=c.get('/api/product-links/'+str(replay['id'])).json()['result']
    assert repeated['provenance']['sha256']==result['provenance']['sha256']
    assert repeated['provenance']['fresh_collection_this_run'] is False


@pytest.mark.parametrize('payload',[b'url\nhttps://shopee.vn/product/1/2',b'text,text\na,b',b'text\na,b'])
def test_csv_rejects_url_only_duplicate_headers_or_wrong_columns(payload):
    with pytest.raises(ValueError):parse_review_csv(payload)


def test_csv_rejects_too_many_rows_and_oversize():
    with pytest.raises(ValueError):parse_review_csv(b'text\n'+b'x\n'*20001)
    with pytest.raises(ValueError):parse_review_csv(b'x'*2_000_001)


def test_capability_endpoint_does_not_claim_an_active_official_connection(client):
    c,_=client
    value=c.get('/api/product-links/capabilities').json()
    assert value['authorized_api_status']=='not_configured'
    assert not value['arbitrary_product_access']


def test_authorized_provider_is_not_called_without_grant_or_with_wrong_owner():
    class Provider:
        def fetch_reviews(self,*args):pytest.fail('Unauthorized provider call')
    with pytest.raises(CollectionError):collect_authorized('https://shopee.vn/product/1/2',10,1,provider=Provider())
    grant=ReviewGrant(2,'shopee',frozenset({'2'}),datetime.now(timezone.utc)+timedelta(hours=1),True,'1')
    with pytest.raises(CollectionError):collect_authorized('https://shopee.vn/product/1/2',10,1,grant,Provider())


def test_authorized_provider_receives_only_approved_product():
    class Provider:
        def fetch_reviews(self,product_id,limit):
            assert product_id=='2' and limit==10
            return {'reviews':[{'id':'synthetic-api-id','text':'Synthetic adapter fixture'}]}
    grant=ReviewGrant(1,'shopee',frozenset({'2'}),datetime.now(timezone.utc)+timedelta(hours=1),True,'1')
    assert collect_authorized('https://shopee.vn/product/1/2',10,1,grant,Provider())['source']=='authorized_api'


def test_dataset_audit_flags_unicode_duplicates_crossing_splits_without_exposing_text():
    value=audit_rows([{'Comment':'Rất tốt 👍','Label':0,'SpamLabel':0,'type':'train'},
                      {'Comment':'RẤT  TỐT 👍','Label':0,'SpamLabel':0,'type':'dev'}])
    assert value['normalized_text_groups_crossing_splits']==1
    assert value['product_leakage_verification']=='UNVERIFIED'
    assert not value['training_approved']
    assert 'Rất tốt' not in str(value)


def test_dataset_audit_checks_label_mapping_and_product_overlap():
    value=audit_rows([{'Comment':'One','Label':0,'SpamLabel':3,'type':'train'},
                     {'Comment':'Two','Label':1,'SpamLabel':1,'type':'train','product_id':'same'},
                     {'Comment':'Three','Label':1,'SpamLabel':1,'type':'test','product_id':'same'}])
    assert value['invalid_label_or_split_rows']==1
    assert value['product_groups_crossing_splits']==1


@pytest.mark.parametrize('change',[{'reviews_read':False},{'allowed_product_ids':frozenset({'other'})},
    {'shop_id':'other'},{'expires_at':datetime.now(timezone.utc)-timedelta(hours=1)}])
def test_inadequate_grants_never_call_provider(change):
    from dataclasses import replace
    class Provider:
        def fetch_reviews(self,*args):pytest.fail('Out-of-scope call')
    grant=ReviewGrant(1,'shopee',frozenset({'2'}),datetime.now(timezone.utc)+timedelta(hours=1),True,'1')
    with pytest.raises(CollectionError):collect_authorized('https://shopee.vn/product/1/2',10,1,replace(grant,**change),Provider())


def test_import_cannot_claim_authorized_api_provenance(client):
    c,_=client
    reply=c.post('/api/product-links/import',json={'url':'https://shopee.vn/product/1/2',
        'source':'authorized_api','reviews':[{'id':'source-1','text':'Imported fixture'}]})
    result=c.get('/api/product-links/'+str(reply.json()['id'])).json()['result']
    assert result['source']=='user_supplied_review_import'
    assert result['source_category']=='imported_json'


def test_dataset_audit_counts_author_overlap_without_exporting_ids():
    value=audit_rows([{'Comment':'Text one','Label':0,'type':'train','author_id':'private-author'},
                     {'Comment':'Text two','Label':0,'type':'test','author_id':'private-author'}])
    assert value['author_groups_crossing_splits']==1
    assert 'private-author' not in str(value)
