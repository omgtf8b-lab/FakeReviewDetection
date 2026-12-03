import json
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import main, models, database
import marketplace_models as m
import extended_models as ex
from auth import get_current_user
from auth import hash_password
from database import Base, get_db
from routers import product_links
from services.marketplaces import identify_url, CollectionError
from services.reviewer_audit import classify, warning_count, product_slot


@pytest.fixture
def market(monkeypatch):
    engine = create_engine('sqlite://', connect_args={'check_same_thread':False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    with factory() as db:
        db.add_all([models.User(id=index, email=f'user{index}@example.com', password_hash='test',
            role=role) for index, role in [(1,'admin'),(2,'seller'),(3,'buyer'),(4,'engineer'),(5,'seller')]])
        db.commit()
        db.add(m.MarketShop(id='shop-a',name='Shop A',category='Gia dụng',owner_id=2))
        db.flush()
        db.add(m.MarketProduct(id='product-a',shop_id='shop-a',name='Product A',category='Gia dụng',price=100))
        db.flush()
        db.add_all([m.MarketReview(id=f'review-{index}', product_id='product-a', author='Internal author',
            content=f'Nội dung nhận xét sản phẩm tiếng Việt {index}',rating=4,source='internal_demo',
            data_kind='synthetic',status='approved') for index in range(35)])
        db.commit()
    actor = {'id':1}
    def user():
        with factory() as db:
            return db.get(models.User, actor['id'])
    def session():
        with factory() as db:
            yield db
    main.app.dependency_overrides[get_current_user] = user
    main.app.dependency_overrides[get_db] = session
    monkeypatch.setattr(product_links,'SessionLocal',factory)
    monkeypatch.setattr(database,'SessionLocal',factory)
    monkeypatch.setattr(main,'engine',engine)
    with TestClient(main.app) as client:
        yield client, factory, actor
    main.app.dependency_overrides.clear()
    engine.dispose()


def test_internal_analysis_uses_saved_rows_and_shared_history(market):
    client,factory,actor = market
    response=client.post('/api/marketplace/analyses',json={'product_id':'product-a','analysis_mode':'all','data_kind':'synthetic'})
    assert response.status_code==202,response.text
    job=client.get('/api/product-links/'+str(response.json()['id'])).json()
    assert job['status']=='completed',job
    result=job['result']
    assert result['identity']['platform']=='frd_marketplace'
    assert result['scope']['collected_records']==35
    assert result['summary']['nlp_reviews']==0
    assert result['storage']['persisted_before_analysis'] is True
    sid=result['provenance']['snapshot_id']
    raw=client.get(f'/api/product-links/snapshots/{sid}').json()
    assert len(raw['dataset']['reviews'])==35
    assert raw['dataset']['data_kind']=='synthetic'
    actor['id']=3
    assert client.get(f'/api/product-links/snapshots/{sid}').status_code==404
    assert client.get('/api/product-links/'+str(job['id'])).status_code==404
    with pytest.raises(CollectionError):
        identify_url('frd-marketplace://product/product-a')


def test_shop_overview_uses_all_active_products_and_lists_low_ratings_without_ids(market, monkeypatch):
    import services.review_model as boundary
    class NoNLP:
        def infer_batch(self, rows):
            raise AssertionError('Shop overview must not pretend to run NLP for all products')
    monkeypatch.setattr(boundary, 'review_model', NoNLP())
    client, factory, actor = market
    with factory() as db:
        db.add_all([m.MarketProduct(id='bad-product',shop_id='shop-a',name='Sản phẩm sao thấp',category='Gia dụng',price=100),
            m.MarketProduct(id='no-reviews',shop_id='shop-a',name='Chưa có bình luận',category='Gia dụng',price=100),
            m.MarketProduct(id='not-public',shop_id='shop-a',name='Ẩn',category='Gia dụng',price=100,status='inactive')])
        db.flush()
        db.add_all([m.MarketReview(id=f'bad-review-{i}',product_id='bad-product',author='Khách',content=f'Sản phẩm hoạt động không tốt ở lần dùng số {i}',rating=1,source='internal_demo',data_kind='user_supplied_unverified',status='approved',user_id=3 if i==0 else None) for i in range(30)])
        db.commit()
    actor['id']=3
    response=client.get('/api/marketplace/shops/shop-a/assessment')
    assert response.status_code==200,response.text
    result=response.json()
    assert result['total_products']==3 and result['products_with_reviews']==2
    assert result['risky_products']==1 and result['risky_percentage']==33.33
    assert result['warning'] is True and result['low_rated_products']==1
    assert result['low_rated_items'][0]['id']=='bad-product'
    assert result['low_rated_items'][0]['average_stars']==1
    assert 'author_id' not in response.text and 'user_id' not in response.text
    with factory() as db:
        db.get(m.MarketProduct,'bad-product').status='inactive';db.commit()
    updated=client.get('/api/marketplace/shops/shop-a/assessment').json()
    assert updated['total_products']==2 and updated['risky_products']==0 and not updated['warning']
    assert client.get('/api/marketplace/shops/missing/assessment').status_code==404


def test_owner_boundary_and_moderation(market):
    client,factory,actor = market
    body={'name':'Changed','shopId':'shop-a','category':'Gia dụng','price':10,'stock':1}
    actor['id']=5
    assert client.put('/api/marketplace/products/product-a',json=body).status_code==403
    actor['id']=2
    assert client.put('/api/marketplace/products/product-a',json=body).status_code==200
    assert client.patch('/api/marketplace/reviews/review-0',json={'status':'rejected'}).status_code==403
    actor['id']=4
    assert client.patch('/api/marketplace/reviews/review-0',json={'status':'rejected'}).status_code==200
    assert client.delete('/api/marketplace/users/3').status_code==403
    actor['id']=3
    added=client.post('/api/marketplace/reviews',json={'productId':'product-a','rating':5,'content':'Nhận xét mới do khách hàng gửi.'})
    assert added.status_code==201
    assert added.json()['data_kind']=='user_supplied_unverified'
    with factory() as db:
        assert db.get(m.MarketReview,added.json()['id']).user_id==3


def test_invalid_data_and_self_lock(market):
    client,_,actor=market
    assert client.post('/api/marketplace/analyses',json={'product_id':'product-a','reviews':[{'text':'tamper'}]}).status_code==422
    assert client.put('/api/marketplace/users/1',json={'name':'Admin','email':'user1@example.com','role':'CUSTOMER','status':'inactive'}).status_code==409
    assert client.delete('/api/marketplace/shops/shop-a').status_code==409
    assert client.post('/api/marketplace/products',json={'name':'Bad','shopId':'shop-a','category':'Other','price':1}).status_code==422


def test_cross_shop_activity_alone_is_not_spam():
    rows = [dict(shop_id=f'shop-{i%3}',content=f'Trải nghiệm độc lập số {i}',date=f'2026-11-{i+1:02}',rating=5) for i in range(6)]
    assert classify(rows) == ([], 0)
    repeated = [dict(row, content='Nội dung giống nhau') for row in rows]
    reasons, flagged = classify(repeated)
    assert reasons and flagged == 6
    assert classify([dict(row, shop_id='one-shop') for row in repeated]) == ([],0)
    burst = [dict(row,date='2026-11-30') for row in rows]
    assert classify(burst)[1] == 6


def test_existing_short_password_login_does_not_relax_registration(market):
    client, factory, _ = market
    with factory() as db:
        db.get(models.User, 3).password_hash = hash_password('123456')
        db.commit()
    body = {'email':'user3@example.com','password':'123456'}
    assert client.post('/api/auth/login',json=body).status_code == 200
    assert client.post('/api/login',json=body).status_code == 200
    assert client.post('/api/auth/login',json={**body,'password':'wrong'}).status_code == 401
    assert client.post('/api/auth/register',json={'email':'new@example.com','password':'123456'}).status_code == 422


def test_reviewer_audit_access_search_and_evidence(market):
    client, factory, actor = market
    with factory() as db:
        for i in range(3):
            db.add(m.MarketShop(id=f'audit-shop-{i}', name=f'Shop {i}',category='Gia dụng',owner_id=2))
            db.flush()
            db.add(m.MarketProduct(id=f'audit-product-{i}',shop_id=f'audit-shop-{i}',name=f'Sản phẩm {i}',category='Gia dụng',price=100))
            db.flush()
            for j in range(2):
                db.add(m.MarketReview(id=f'audit-review-{i}-{j}',product_id=f'audit-product-{i}',user_id=3,
                    author='Khách',content='Nội dung lặp lại của tài khoản cần kiểm tra',rating=5,
                    source='internal_demo',data_kind='user_supplied_unverified',status='approved'))
        db.commit()
    value=client.get('/api/marketplace/reviewer-audit?mode=live&q=user003').json()
    assert value['total']==1 and value['items'][0]['id']=='003'
    row=value['items'][0]
    assert row['shop_count']==3 and row['reviews']==6 and row['status']=='suspicious'
    assert 'evidence' not in row
    detail=client.get('/api/marketplace/reviewer-audit?mode=live&account_id=3').json()['items'][0]
    assert len(detail['evidence'])==6 and detail['average_stars']==5
    actor['id']=3
    assert client.get('/api/marketplace/reviewer-audit').status_code==403
    actor['id']=4
    assert client.get('/api/marketplace/reviewer-audit?mode=live').status_code==200
    assert client.post('/api/marketplace/users',json={'name':'Escalate','email':'new@example.com','role':'SUPER_ADMIN','status':'active','password':'password123'}).status_code==403
    actor['id']=5
    assert client.get('/api/marketplace/reviewer-audit?mode=live').json()['total']==0
    assert client.get('/api/marketplace/reviewer-audit?mode=demo').status_code==403


def test_demo_audit_matches_shared_warning_id_fixture(market):
    from services.demo_review_fixture import fixture
    client, factory, _ = market
    with factory() as db:
        db.add(m.MarketProduct(id='home-1-p1',shop_id='shop-a',name='Demo',category='Gia dụng',price=100,sold=1250,data_kind='synthetic'))
        db.flush()
        db.add_all([m.MarketReview(id=f'home-1-p1-r{i+1}',product_id='home-1-p1',author='Demo',
            content=fixture('home-1-p1',f'home-1-p1-r{i+1}',5,1000)['content'],rating=5,source='internal_demo',data_kind='synthetic',status='approved') for i in range(1000)])
        db.commit()
    value=client.get('/api/marketplace/reviewer-audit?mode=demo').json()
    assert value['total']==28 and value['summary']['reviews']==220
    assert sum(row['reviews'] for row in value['items'])==220
    assert value['items'][0]['identity_key']=='demo-cluster-001'
    assert value['items'][0]['data_kind']=='synthetic'
    assert product_slot('home-1-p1')==0 and product_slot('cooling-5-p25')==499
    assert warning_count('home-1-p1',1000)==220


def test_internal_default_uses_all_approved_rows_beyond_1000_and_preserves_actual_account_ids(market):
    client,factory,_ = market
    with factory() as db:
        db.add_all([m.MarketReview(id=f'extra-{index}', product_id='product-a', author='Khách hàng',
            user_id=3 if index < 3 else None, content=f'Nhận xét tiếng Việt khác số {index}', rating=5,
            source='internal_demo', data_kind='user_supplied_unverified',status='approved') for index in range(1010)])
        db.add(m.MarketReview(id='hidden-row',product_id='product-a',author='Khách',content='Không đưa vào phân tích',
            rating=1,source='internal_demo',data_kind='synthetic',status='rejected'))
        db.commit()
    response = client.post('/api/marketplace/analyses',json={'product_id':'product-a','analysis_mode':'first_1000'})
    assert response.status_code == 202
    result = client.get('/api/product-links/'+str(response.json()['id'])).json()['result']
    assert result['analysis_mode'] == 'all'
    assert result['scope']['selected_records'] == 1045
    assert result['data_composition'] == {'synthetic':35,'user_supplied_unverified':1010}
    account = result['calculation_details']['accounts']
    assert account['unique_ids'] == 1 and account['reviews_with_id'] == 3
    assert account['missing_id_reviews'] == 1042
    assert account['top_repeated'][0]['user_id'] == '3'
    assert all(not str(row.get('author_id')).startswith('seed-') for row in result['reviews'])
