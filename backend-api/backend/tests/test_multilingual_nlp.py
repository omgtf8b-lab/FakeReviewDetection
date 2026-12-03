from services.review_model import ReviewInput
from services.multilingual_nlp import MultilingualReviewModel


def test_missing_vi_artifact_never_becomes_zero_or_non_spam(monkeypatch):
    model = MultilingualReviewModel()
    def fail():
        raise FileNotFoundError('weights unavailable')
    monkeypatch.setattr(model, '_load_vi', fail)
    values = model.infer_batch([ReviewInput('a', 'sản phẩm dùng khá tốt', 'vi')])
    assert values[0]['status'] == 'model_unavailable'
    assert values[0]['score'] is None and values[0]['label'] is None


def test_cached_repeated_text_preserves_review_ids_and_unknown_abstains():
    model = MultilingualReviewModel()
    model.cache['sản phẩm khá tốt'] = {'status': 'analyzed', 'task': 'review_spam', 'score': .17}
    values = model.infer_batch([ReviewInput('a', 'sản phẩm khá tốt', 'vi'),
                               ReviewInput('b', 'sản phẩm khá tốt', 'vi'),
                               ReviewInput('c', 'xyz abc def', 'unknown')])
    assert [r['review_id'] for r in values] == ['a', 'b', 'c']
    assert values[0]['score'] == values[1]['score'] == .17
    assert values[2]['status'] == 'unsupported_language' and values[2]['score'] is None


def test_pipeline_counts_vi_ai_and_adds_warning_without_replacing_rating(monkeypatch):
    import services.review_model as boundary
    from services.link_analysis import analyze
    class FakeModel:
        def infer_batch(self, reviews):
            return [{'review_id': r.review_id, 'status': 'analyzed', 'language': 'vi',
                     'task': 'review_spam', 'score': .92 if r.review_id == 'a' else .12,
                     'legacy_prediction': None} for r in reviews]
    monkeypatch.setattr(boundary, 'review_model', FakeModel())
    source = {'url': 'frd-marketplace://product/p1', 'platform': 'frd_marketplace',
              'source': 'internal_demo', 'data_kind': 'synthetic',
              'analysis_mode': 'all', 'reviews': [
                  {'id': 'a', 'text': 'Máy hoạt động khá êm', 'language': 'vi', 'rating': 5},
                  {'id': 'b', 'text': 'Đóng gói chắc chắn lắm', 'language': 'vi', 'rating': 4}]}
    result = analyze(source)
    assert result['summary']['nlp_reviews'] == 2
    assert any(s['code'] == 'vietnamese_spam_model' for s in result['reviews'][0]['signals'])
    assert not result['reviews'][1]['signals']
    assert result['calculation_details']['rating']['average'] == 4.5
    assert result['reviews'][0]['text'] == source['reviews'][0]['text']
