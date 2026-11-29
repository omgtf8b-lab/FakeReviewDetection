from test_product_links import client


def test_batch_api_preserves_snapshots_modes_and_owner_boundary(client):
    c,_=client
    def batch(start,n):
        return {'url':'https://www.lazada.vn/products/pdp-i123-s456.html','input_method':'browser',
            'captured_at':'2026-10-29T00:00:00Z','reported_total':2000,
            'reviews':[{'source_review_id':str(i+1),'text':f'Nội dung tổng hợp tốt {i}','language':'vi'} for i in range(start,start+n)]}
    job=c.post('/api/product-links/import-batches',json={'analysis_mode':'first_1000','batches':[batch(0,1000),batch(1000,1000)]})
    assert job.status_code==202
    result=c.get('/api/product-links/'+str(job.json()['id'])).json()['result']
    assert result['scope']['collected_records']==2000
    assert len(result['reviews'])==1000
    sid=result['provenance']['snapshot_id']
    raw=c.get(f'/api/product-links/snapshots/{sid}').json()
    assert len(raw['dataset']['reviews'])==2000
    again=c.post('/api/product-links/import-batches',json={'analysis_mode':'all','base_snapshot_id':sid,'batches':[batch(0,1000)]})
    full=c.get('/api/product-links/'+str(again.json()['id'])).json()['result']
    assert len(full['reviews'])==2000
    assert full['provenance']['fresh_collection_this_run'] is False
    missing=c.post('/api/product-links/import-batches',json={'base_snapshot_id':999999,'batches':[batch(0,1)]})
    assert missing.status_code==404
