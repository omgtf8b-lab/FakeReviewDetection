from test_product_links import client


def test_missing_id_import_snapshot_replay_and_owner_access(client):
    c,_=client
    job=c.post('/api/product-links/import',json={
        'url':'https://shopee.vn/product/1/2','reviews':[
            {'source_review_id':None,'text':'Nội dung không có mã nguồn','language':'vi'},
            {'id':'original-1','text':'Sản phẩm đúng mô tả','language':'vi'}]}).json()
    result=c.get(f"/api/product-links/{job['id']}").json()['result']
    assert len(result['reviews'])==2
    assert result['reviews'][0]['source_review_id'] is None
    assert result['reviews'][1]['source_review_id']=='original-1'
    sid=result['provenance']['snapshot_id']
    saved=c.get(f'/api/product-links/snapshots/{sid}').json()
    assert saved['dataset']['reviews'][0]['id'].startswith('local-')
    replay=c.post(f'/api/product-links/snapshots/{sid}/analyze').json()
    repeated=c.get(f"/api/product-links/{replay['id']}").json()['result']
    assert repeated['provenance']['sha256']==result['provenance']['sha256']
    assert [r['id'] for r in repeated['reviews']]==[r['id'] for r in result['reviews']]


def test_manual_entry_does_not_claim_platform_id(client):
    c,_=client
    job=c.post('/api/product-links/import',json={'url':'https://shopee.vn/product/1/2',
        'input_method':'form','reviews':[{'id':'entry-123','text':'Rất đẹp','language':'vi'}]}).json()
    review=c.get(f"/api/product-links/{job['id']}").json()['result']['reviews'][0]
    assert review['source_review_id'] is None
