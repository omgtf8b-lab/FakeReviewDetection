import pytest
from services.reader_handoff import reader_payload,metadata_counts


def sample():
    return {'collector':'fake-review-reader-v1','platform':'lazada',
        'url':'https://www.lazada.vn/products/pdp-i13326005147-s116386241186.html',
        'captured_at':'2026-10-29T08:00:00Z','reviews':[
          {'id':'visible-local-key','source_review_id':None,'text':'SYNTHETIC text','author_id':None},
          {'id':'original','source_review_id':'original','text':'SYNTHETIC text','rating':4}]}


def test_explicit_missing_source_id_is_not_replaced_by_local_key():
    result=reader_payload(sample())
    assert result['reviews'][0]['source_review_id'] is None
    assert result['input_method']=='browser'
    assert metadata_counts(result['reviews'])['missing_source_ids']==1


def test_missing_source_field_requires_audit_instead_of_guessing():
    data=sample();del data['reviews'][0]['source_review_id']
    with pytest.raises(ValueError,match='not substituted'):reader_payload(data)


def test_platform_and_product_url_must_agree():
    data=sample();data['platform']='shopee'
    with pytest.raises(ValueError,match='does not match'):reader_payload(data)


def test_blank_id_is_normalized_to_missing_and_unknown_fields_are_excluded():
    data=sample();data['reviews'][0].update(source_review_id=' ',unknown='not imported')
    result=reader_payload(data)
    assert result['reviews'][0]['source_review_id'] is None
    assert 'unknown' not in result['reviews'][0]


def test_invalid_capture_date_and_empty_dataset_are_rejected():
    data=sample();data['captured_at']='not-a-date'
    with pytest.raises(ValueError,match='captured_at'):reader_payload(data)
    data=sample();data['reviews']=[]
    with pytest.raises(ValueError,match='1-200'):reader_payload(data)
