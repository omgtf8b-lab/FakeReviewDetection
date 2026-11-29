from services.purchase_support import annotate, purchase_summary
from services.review_metrics import metrics


def test_counts_distinct_flagged_reviews_separately_from_signal_hits_and_account_ids():
    rows = [annotate({'id': str(i), 'text': 'Nội dung nhận xét', 'rating': 5 if i < 3 else 1,
            'author_id': '7' if i < 3 else 'seed-review',
            'signals': [{'code': 'duplicate_text'}, {'code': 'repeated_author'}] if i < 2 else []}) for i in range(4)]
    source = {'reported_total': 4, 'platform': 'frd_marketplace'}
    purchase = purchase_summary(source, rows, rows)
    actual = metrics(source, rows, purchase)
    assert actual['abnormal']['flagged_reviews'] == 2
    assert actual['abnormal']['signal_hits'] == 4
    assert actual['abnormal']['percent'] == 50
    assert actual['rating'] == {'sum':16,'count':4,'average':4.,'distribution':{'1':1,'2':0,'3':0,'4':0,'5':3},
        'formula':'Tổng số sao hợp lệ / số bình luận có sao hợp lệ (1–5).'}
    assert actual['accounts']['unique_ids'] == 1
    assert actual['accounts']['missing_id_reviews'] == 1
    assert actual['accounts']['top_repeated'][0] == {'user_id':'7','reviews':3,'flagged_reviews':2}


def test_high_abnormal_ratio_overrides_buying_recommendation_only_for_internal_marketplace():
    rows = [annotate({'text':f'Bình luận số {i}', 'rating':5,
        'signals':[{'code':'duplicate_text'}] if i < 40 else []}) for i in range(100)]
    internal = purchase_summary({'platform':'frd_marketplace','reported_total':100},rows,rows)
    assert internal['score'] == 60 and internal['status'] == 'CAUTION'
    assert internal['warning_reasons'][0]['code'] == 'high_abnormal_ratio'
    external = purchase_summary({'reported_total':100},rows,rows)
    assert external['score'] == 60 and external['status'] == 'CONSIDER'


def test_empty_data_has_no_fabricated_average_or_percentage():
    source = {'platform':'frd_marketplace'}
    result = metrics(source,[],purchase_summary(source,[],[]))
    assert result['rating']['average'] is None
    assert result['abnormal']['percent'] is None
    assert result['accounts']['unique_ids'] == 0
