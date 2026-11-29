"""Synthetic purchase support cases; not model accuracy or real marketplace evidence."""
from services.purchase_support import purchase_summary,annotate
from services.review_batches import merge_batches
from services.review_identity import prepare_collection


def rows(n):
    return [{'source_review_id':str(i),'text':f'SYNTHETIC review {i}','rating':5,'signals':[]} for i in range(n)]


def evaluate(data,total=None,**policy):
    source={'reported_total':total,'analysis_mode':'all','purchase_policy':policy}
    return purchase_summary(source,data,data)


def test_1000_joint_750_low_signal_600_positive_is_sixty_not_eighty():
    data=rows(1000)
    for r in data[600:750]:r['rating']=3
    for r in data[750:]:r['signals']=[{'code':'synthetic_signal'}]
    p=evaluate(data,1000)
    assert p['score']==60 and p['support_percent']==60
    assert p['denominator_joint_eligible']==1000 and p['numerator_positive_low_signal']==600
    assert p['low_signal_percent']==75 and p['positive_within_low_signal_joint_percent']==80
    assert p['status']=='CONSIDER' and p['confidence']=='limited_descriptive_sample'


def test_ten_of_two_thousand_has_half_percent_reference_coverage_but_no_score():
    p=evaluate(rows(10),2000)
    assert p['reference_coverage_ratio']==.005
    assert p['score'] is None and p['status']=='INSUFFICIENT_EVIDENCE'
    assert {'small_joint_sample','low_coverage'}<={r['code'] for r in p['reasons']}


def test_positive_suspicious_review_is_in_n_but_not_p():
    data=rows(30)
    for r in data:r['signals']=[{'code':'synthetic_signal'}]
    p=evaluate(data,30)
    assert p['denominator_joint_eligible']==30 and p['numerator_positive_low_signal']==0
    assert p['score']==0 and p['status']=='CAUTION'


def test_missing_rating_and_sentiment_never_infers_positive_from_words_or_or_cg():
    data=rows(30)
    for r in data:
        r['rating']=None;r['text']='Sản phẩm rất tốt, đẹp, excellent'
        r['model_analysis']={'task':'review_OR_CG','label':'OR','status':'analyzed'}
    p=evaluate(data,30)
    assert p['denominator_joint_eligible']==0 and p['score'] is None
    assert p['sentiment']['counts']['unassessed']==30


def test_empty_dataset_is_insufficient_not_zero_percent_bad_product():
    p=evaluate([])
    assert p['score'] is None and p['support_percent'] is None
    assert p['suspicious_percent'] is None and p['status']=='INSUFFICIENT_EVIDENCE'


def test_batch_missing_ids_are_preserved_and_same_export_is_idempotent():
    one={'url':'https://www.lazada.vn/products/pdp-i123.html','platform':'lazada','source':'browser_page_import',
        'client_captured_at':'2026-10-29T00:00:00Z','reviews':[dict(r,source_review_id=None) for r in rows(2)]}
    base=prepare_collection(merge_batches([one,one]));assert len(base['reviews'])==2
    other={**one,'client_captured_at':'2026-10-29T01:00:00Z'}
    all_rows=prepare_collection(merge_batches([other],base))['reviews'];assert len(all_rows)==4
    p=evaluate(all_rows,2000)
    assert p['score'] is None and p['missing_source_ids']==4
    assert p['identity_warning']
    assert any(r['code']=='small_joint_sample' for r in p['reasons'])


def test_configurable_thresholds_are_explicit_and_do_not_change_the_formula():
    data=rows(100)
    for r in data[60:]:r['rating']=1
    assert evaluate(data,100,consider_score=70)['status']=='REVIEW_MORE'
    assert evaluate(data,100,consider_score=50)['score']==60


def test_unknown_or_incomplete_content_is_not_joint_eligible_even_with_five_stars():
    data=[dict(r,text='Design:') for r in rows(30)]
    p=evaluate(data,30)
    assert p['denominator_joint_eligible']==0 and p['excluded_records']==30 and p['score'] is None
    assert annotate(data[0])['assessment_group']=='uncertain'

def test_inconsistent_declared_total_blocks_the_recommendation():
    p=evaluate(rows(100),50)
    assert p['score'] is None
    assert any(r['code']=='inconsistent_source_total' for r in p['reasons'])
    assert p['reported_total_basis']=='user_declared_total_not_independently_verified'


def test_small_sample_observation_is_useful_without_forcing_purchase_score():
    from services.purchase_support import purchase_summary
    rows=[{'text':'Nội dung nhận xét sản phẩm','source_review_id':str(i),'rating':5 if i<9 else 3,
           'signals':[{'message':'Dấu hiệu cần kiểm tra'}] if i<2 else []} for i in range(10)]
    p=purchase_summary({'reported_total':36},rows,rows)
    assert p['status']=='INSUFFICIENT_EVIDENCE' and p['score'] is None
    assert '9 phản hồi tích cực' in p['sample_observation']
    assert '2 review có dấu hiệu' in p['sample_observation']
    assert 'Chưa nên quyết định mua' in p['next_step']


def test_source_ids_are_optional_for_content_policy_but_uncertainty_remains():
    data=[{**r,'source_review_id':None} for r in rows(30)]
    p=evaluate(data,30)
    assert p['score'] is not None and p['missing_source_ids']==30
    assert p['identity_warning']
    strict=evaluate(data,30,require_source_ids=True)
    assert strict['score'] is None



def test_default_coverage_requires_half_of_reported_reviews():
    partial=evaluate(rows(249),500)
    assert partial['score'] is None
    assert partial['sample_target']['minimum_collected']==250
    assert partial['sample_target']['additional_collected']==1
    assert evaluate(rows(250),500)['status']=='CONSIDER'
