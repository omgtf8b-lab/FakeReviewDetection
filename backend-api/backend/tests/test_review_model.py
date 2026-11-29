from services.review_model import EnglishLegacyModel, ReviewInput


def test_vietnamese_has_no_invented_ai_probability():
    result=EnglishLegacyModel().infer(ReviewInput('source-1','sản phẩm rất tốt','vi'))
    assert result['status']=='unsupported_language'
    assert result['score'] is None
    assert result['label'] is None


def test_unknown_language_does_not_claim_model_support():
    assert EnglishLegacyModel().infer(ReviewInput('x','tot lam nha','unknown'))['score'] is None


def test_unsupported_result_has_explicit_task_language_and_score_semantics():
    result=EnglishLegacyModel().infer(ReviewInput('id-vi','sản phẩm tốt','vi'))
    assert result['review_id']=='id-vi'
    assert result['task']=='review_OR_CG'
    assert result['language']=='vi'
    assert result['score_semantics'] is None
    assert result['score'] is None
    assert result['model_version'] is None


def test_short_input_analysis_retains_complete_model_contract():
    from services.link_analysis import analyze
    result=analyze({'url':'https://www.lazada.vn/products/pdp-i123.html',
        'reviews':[{'id':'r1','text':'tốt','language':'vi'}]},inspect_media=False)
    model=result['reviews'][0]['model_analysis']
    assert model['status']=='insufficient_text'
    assert model['review_id']=='r1'
    assert model['task']=='review_OR_CG'
    assert model['language']=='vi'
    assert model['score'] is None and model['score_semantics'] is None
