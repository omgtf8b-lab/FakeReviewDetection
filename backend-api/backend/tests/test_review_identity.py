import json
from services.review_identity import identify_review, prepare_collection
from services.marketplaces import parse_page


def test_original_jsonld_id_is_preserved():
    html='<script type="application/ld+json">'+json.dumps({'@type':'Review','@id':'original-987','reviewBody':'Nội dung thật từ nguồn'})+'</script>'
    assert parse_page(html)[1][0]['source_review_id']=='original-987'


def test_missing_source_id_has_explicit_local_key():
    row=identify_review({'text':'Review không có ID nguồn'})
    assert row['source_review_id'] is None
    assert row['id'].startswith('local-')
    assert identify_review(row)==row


def test_long_source_uri_is_retained_while_storage_key_is_bounded():
    source='https://example.test/review/'+('a'*200)
    row=identify_review({'id':source,'text':'Đúng mô tả'})
    assert row['source_review_id']==source
    assert len(row['id'])<=150
    assert row['identity_method']=='source_hash'


def test_explicit_null_does_not_promote_local_key_to_source():
    row=identify_review({'id':'reader-generated-123','source_review_id':None,'text':'Một nội dung'})
    assert row['source_review_id'] is None
    assert row['id'].startswith('local-')


def test_provenance_and_dedup_without_mutating_input():
    row={'id':'source-12','text':'Bình luận'}
    original={'url':'https://shopee.vn/product/1/2','source':'public_page_structured_data','reviews':[row,row.copy()]}
    value=prepare_collection(original)
    assert len(value['reviews'])==1
    assert value['duplicate_records_removed']==1
    assert value['reviews'][0]['product_id']=='2'
    assert value['reviews'][0]['source_review_id']=='source-12'
    assert value['reviews'][0]['captured_at']
    assert 'platform' not in row


def test_identical_text_without_ids_does_not_hide_repetition():
    row={'source_review_id':None,'text':'Nội dung giống nhau'}
    data=prepare_collection({'url':'https://shopee.vn/product/1/2','reviews':[row,row.copy()]})
    assert len(data['reviews'])==2
    assert data['reviews'][0]['id']!=data['reviews'][1]['id']
    assert identify_review(data['reviews'][1])['id']==data['reviews'][1]['id']


def test_lazada_missing_id_is_retained_without_fabrication():
    from services.marketplaces import parse_lazada_review_page
    payload={'success':True,'model':{'items':[{'reviewContent':'Nội dung không có ID','rating':4}]}}
    row=parse_lazada_review_page(payload)[1][0]
    assert row['source_review_id'] is None
    assert row['text']=='Nội dung không có ID'


def test_legacy_generated_key_is_not_promoted_to_original_id():
    row=identify_review({'id':'page-'+'a'*24,'text':'Nội dung cũ'})
    assert row['source_review_id'] is None
    explicit=identify_review({'id':'page-'+'a'*24,'source_review_id':'page-'+'a'*24,'text':'Explicit source'})
    assert explicit['source_review_id']=='page-'+'a'*24


def test_mixed_public_page_and_reader_batch_keep_per_review_provenance():
    from services.review_batches import merge_batches
    from services.review_identity import prepare_collection
    url='https://www.lazada.vn/products/pdp-i13326005147-s116386241186.html'
    base={'url':url,'platform':'lazada','source':'lazada_public_reviews_endpoint',
          'reviews':[{'source_review_id':'live-1','text':'A public source review','rating':5}]}
    reader={'url':url,'platform':'lazada','source':'browser_page_import',
            'reviews':[{'source_review_id':'live-1','text':'same review','rating':5},
                       {'source_review_id':'reader-2','text':'Reader page two','rating':4}]}
    merged=prepare_collection(merge_batches([reader],base))
    assert [r['source_review_id'] for r in merged['reviews']]==['live-1','reader-2']
    assert [r['collection_method'] for r in merged['reviews']]==[
        'lazada_public_reviews_endpoint','browser_page_import']
    assert merged['batch_source_duplicates_removed']==1
    assert merged['source']=='user_supplied_batch_import'
