from collections import Counter
from services.demo_review_fixture import fixture
from routers.marketplace import review_author
from types import SimpleNamespace
from services.reviewer_audit import caution_product_count,product_slot


def test_mixed_shop_profiles_and_noncolliding_slots():
    shops=[f'{sector}-{i}' for sector,count in [('home',7),('fashion',6),('beauty',6),('cooling',6)] for i in range(1,count+1)]
    assert len(shops)==25
    assert sum(caution_product_count(shop)>=5 for shop in shops)==5
    assert sum(caution_product_count(shop)<5 for shop in shops)==20
    assert len({product_slot(f'{shop}-p{i}') for shop in shops for i in range(1,26)})==625
    assert product_slot('cooling-5-p25')==499


def test_catalog_has_unique_ordinary_text_and_repeated_warning_accounts():
    total=1888
    values=[fixture('fashion-1-p1',f'fashion-1-p1-r{i+1}',[5,5,4,5,4,3,5,2,4,1][i%10],total) for i in range(total)]
    normal=[v for v in values if v['scenario']=='ordinary_usage']
    flagged=[v for v in values if v['scenario']=='repeated_advertising']
    assert len(normal)==len({v['content'] for v in normal})
    assert len(flagged)==415
    assert len({v['author_id'] for v in flagged})==28
    assert len({v['author_id'] for v in values})==1501
    for i,value in enumerate(values[:10]):
        row=SimpleNamespace(id=f'fashion-1-p1-r{i+1}',product_id='fashion-1-p1',content=value['content'],
            rating=5,user_id=None,data_kind='synthetic',source='internal_demo')
        assert review_author(row,total)['author_id']==value['author_id']


def test_fixture_does_not_claim_unknown_products():
    assert fixture('real-product','real-review',5,20) is None
