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
from database import Base, get_db
from routers import product_links
from services.marketplaces import identify_url, CollectionError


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
