"""Decision explanations must follow evidence gates, not just star ratings."""
from services.purchase_support import annotate, purchase_summary
from services.product_conclusion import product_conclusion


def analyze(ratings, flagged=0, total=None, data_kind='synthetic'):
    rows = [annotate({'id': str(i), 'source_review_id': str(i),
        'text': f'Nhận xét sản phẩm có nội dung số {i}', 'rating': rating,
        'signals': [{'code': 'duplicate_text', 'message': 'Nội dung trùng lặp trong mẫu.'}] if i < flagged else []})
        for i, rating in enumerate(ratings)]
    support = purchase_summary({'reported_total': total or len(rows), 'data_kind': data_kind}, rows, rows)
    return product_conclusion(support, rows)


def test_favorable_decision_has_actual_positive_evidence_and_separate_negative_feedback():
    decision = analyze([5]*60+[3]*30+[1]*10)
    assert decision['status'] == 'CONSIDER'
    assert decision['favorable_evidence'][0]['rating'] == 5
    assert decision['critical_evidence'][0]['rating'] == 1
    assert decision['data_kind'] == 'synthetic'
    assert any('60/100' in text for text in decision['basis'])


def test_high_stars_with_duplicate_signals_do_not_become_favorable_recommendation():
    decision = analyze([5]*100, flagged=100)
    assert decision['status'] == 'CAUTION' and decision['average_rating'] == 5
    assert decision['favorable_evidence'] == []
    assert decision['risk_factors'][0]['count'] == 100
    assert 'chưa chứng minh' in decision['summary']


def test_small_or_incomplete_sample_cannot_force_a_purchase_recommendation():
    for ratings, total in [([5]*10,10), ([5]*30,1000), ([None]*40,40)]:
        decision = analyze(ratings,total=total)
        assert decision['status'] == 'INSUFFICIENT_EVIDENCE'
        assert decision['basis']


def test_mixed_sample_recommends_review_more_and_deduplicates_quotes():
    decision = analyze([5]*50+[1]*50, data_kind='user_supplied_unverified')
    assert decision['status'] == 'REVIEW_MORE'
    assert len(decision['favorable_evidence']) <= 3
    assert decision['data_kind'] == 'user_supplied_unverified'
