"""Additional cases loaded only by the explicit approved-staging runner."""

def test_missing_ids_and_duplicate_text_survive_postgres_replay(context):
    from services.review_repository import save_collection,load_collection
    from services.crawl_pipeline import analyze_from_database
    runtime,users=context
    value={'platform':'shopee','url':'https://shopee.vn/product/1/2','source':'synthetic_staging',
           'reviews':[{'source_review_id':None,'text':'Nội dung giống nhau','language':'vi','rating':4}]*2}
    with runtime['factory']() as db:
        snapshot=save_collection(db,users[0],value);db.commit()
        _,loaded=load_collection(db,snapshot.id,users[0])
        assert len(loaded['reviews'])==2
        assert all(r['source_review_id'] is None for r in loaded['reviews'])
        assert len({r['id'] for r in loaded['reviews']})==2
        _,result=analyze_from_database(db,snapshot.id,users[0])
        assert result['summary']['reviews_with_signals']==2
        assert result['summary']['nlp_reviews']==0


def test_long_original_id_and_metadata_survive_postgres(context):
    from services.review_repository import save_collection,load_collection
    runtime,users=context;original='https://example.test/review/'+('a'*250)
    with runtime['factory']() as db:
        snapshot=save_collection(db,users[0],{'platform':'lazada','url':'https://www.lazada.vn/products/pdp-i123-s456.html',
            'source':'synthetic_staging','reviews':[{'id':original,'author_id':'synthetic-author-7',
            'text':'Đúng mô tả 👍','created_at':'2026-10-23','rating':4}]});db.commit()
        _,loaded=load_collection(db,snapshot.id,users[0]);row=loaded['reviews'][0]
        assert row['source_review_id']==original and len(row['id'])<=150
        assert row['author_id']=='synthetic-author-7' and row['created_at']=='2026-10-23'
        assert row['product_id']=='123' and row['collection_method']=='synthetic_staging'


def test_source_id_dedup_and_recollection_are_separate_snapshots(context):
    from services.review_repository import save_collection,load_collection
    runtime,users=context
    value={'platform':'shopee','url':'https://shopee.vn/product/1/2','source':'synthetic_staging',
           'reviews':[{'id':'original-1','text':'Nội dung thứ nhất'}]*2}
    with runtime['factory']() as db:
        first=save_collection(db,users[0],value);second=save_collection(db,users[0],value);db.commit()
        assert first.id!=second.id
        assert len(load_collection(db,first.id,users[0])[1]['reviews'])==1
        assert len(load_collection(db,second.id,users[0])[1]['reviews'])==1


def test_csv_import_has_explicit_provenance_and_replays_on_postgres(context):
    from fastapi.testclient import TestClient
    from auth import get_current_user
    from types import SimpleNamespace
    runtime,users=context;app=runtime['main'].app
    app.dependency_overrides[get_current_user]=lambda:SimpleNamespace(id=users[0],role='buyer')
    try:
        with TestClient(app) as client:
            reply=client.post('/api/product-links/import-csv',data={'url':'https://shopee.vn/product/1/2'},
                files={'file':('fixture.csv','source_review_id,text,language\noriginal-1,Nội dung mẫu,vi\n'.encode(),'text/csv')})
            assert reply.status_code==202
            result=client.get('/api/product-links/'+str(reply.json()['id'])).json()['result']
            assert result['source_category']=='imported_csv'
            assert result['provenance']['fresh_collection_this_run'] is False
            sid=result['provenance']['snapshot_id']
            replay=client.post(f'/api/product-links/snapshots/{sid}/analyze').json()
            repeated=client.get('/api/product-links/'+str(replay['id'])).json()['result']
            assert repeated['provenance']['sha256']==result['provenance']['sha256']
    finally:app.dependency_overrides.clear()


def test_legacy_generated_key_is_stored_as_missing_source_identity(context):
    from services.review_repository import save_collection,load_collection
    runtime,users=context
    with runtime['factory']() as db:
        snapshot=save_collection(db,users[0],{'platform':'shopee','url':'https://shopee.vn/product/1/2',
            'source':'synthetic_staging','reviews':[{'id':'page-'+'a'*24,'text':'Dữ liệu cũ tổng hợp'}]});db.commit()
        _,data=load_collection(db,snapshot.id,users[0])
        assert data['reviews'][0]['source_review_id'] is None
