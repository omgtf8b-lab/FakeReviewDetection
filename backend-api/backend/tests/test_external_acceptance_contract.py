"""Backend bridge for upstream offline gates; synthetic functional cases are NOT live evidence."""
import importlib.util
from pathlib import Path
import pytest
from pydantic import ValidationError
from routers.product_links import SourceReview,ReviewImport
from services.purchase_support import purchase_summary,annotate,DEFAULT_POLICY
from services.review_identity import identify_review,prepare_collection
from services.review_media_display import display_review_images

ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('external_frd_audit',ROOT/'qa/acceptance_gates_20261030/upstream/scripts/audit_exports.py');qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)

def sample(n,missing=0,total=None):
    rows=[{'source_review_id':None if i<missing else str(i+1),'text':f'SYNTHETIC review {i}','rating':5,'signals':[],'images':[],'videos':[]} for i in range(n)]
    return rows,purchase_summary({'data_kind':'synthetic','reported_total':total},rows,rows)

@pytest.mark.parametrize('n,total',[(0,None),(6,None),(1000,None),(30,10000)])
def test_default_gate_and_backend_agree_when_sample_or_coverage_insufficient(n,total):
    rows,p=sample(n,total=total)
    assert qa.purchase_gate(n,n,total,1)['status']=='NOT_READY'
    assert p['score'] is None and p['status']=='INSUFFICIENT_EVIDENCE'

def test_minimum_boundary_uses_backend_score_not_a_parallel_qa_score():
    rows,p=sample(30,missing=6,total=600)
    assert qa.purchase_gate(30,24,600,1)['status']=='NECESSARY_CHECKS_ONLY_NOT_A_SCORE'
    assert p['score']==100 and p['denominator_joint_eligible']==30
    assert p['policy']==DEFAULT_POLICY

def test_missing_identity_above_twenty_percent_blocks_both():
    rows,p=sample(30,missing=7,total=600)
    assert qa.purchase_gate(30,23,600,1)['status']=='NOT_READY' and p['score'] is None

def test_collected_minimum_is_only_necessary_backend_requires_joint_minimum():
    rows,_=sample(30,total=30);rows[0]['rating']=None
    p=purchase_summary({'reported_total':30},rows,rows)
    assert qa.purchase_gate(30,30,30,29/30)['status']=='NECESSARY_CHECKS_ONLY_NOT_A_SCORE'
    assert p['denominator_joint_eligible']==29 and p['score'] is None

@pytest.mark.parametrize('value',[True,False])
def test_boolean_is_not_a_numeric_rating_or_total(value):
    with pytest.raises(ValidationError):SourceReview(text='SYNTHETIC',rating=value)
    with pytest.raises(ValidationError):ReviewImport(url='https://shopee.vn/product/1/2',reported_total=value,reviews=[{'text':'SYNTHETIC'}])

@pytest.mark.parametrize('value',['[DA_AN]','000','NONE','UNKNOWN','REDACTED'])
def test_placeholder_never_becomes_real_source_identity(value):
    assert qa.source_id(value) is None
    assert identify_review({'source_review_id':value,'text':'SYNTHETIC'})['source_review_id'] is None

def test_missing_ids_preserve_duplicate_text_and_legacy_local_key_is_not_source_id():
    data=prepare_collection({'url':'https://shopee.vn/product/1/2','source':'synthetic','reviews':[{'source_review_id':None,'id':'local-1','text':'SYNTHETIC same'},{'source_review_id':None,'id':'local-2','text':'SYNTHETIC same'}]})
    assert len(data['reviews'])==2 and all(r['source_review_id'] is None for r in data['reviews'])

def test_documented_stricter_qa_id_and_rating_contract_must_not_destroy_backend_evidence():
    original='https://example.test/review/'+('a'*200)
    assert qa.source_id(original) is None
    row=identify_review({'source_review_id':original,'text':'SYNTHETIC'})
    assert row['source_review_id']==original and len(row['id'])<=150
    assert SourceReview(text='SYNTHETIC',rating=5.0).rating==5.0
    assert qa.audit({'platform':'shopee','url':'https://shopee.vn/product/1/2','reviews':[{'rating':5.0,'source_review_id':'1'}]},'synthetic')['ratings_present']==0

def test_display_alias_heuristic_is_not_url_rewrite_or_binary_verification():
    original='https://down-vn.img.susercontent.com/file/synthetic';thumb=original+'@resize_w72_nl.webp'
    assert qa.media_base(original)==qa.media_base(thumb)
    assert display_review_images([thumb,original],'shopee')==[original]
    assert display_review_images([thumb],'shopee')==[thumb]
