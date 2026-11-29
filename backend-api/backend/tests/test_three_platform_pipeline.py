"""SYNTHETIC contracts: not evidence of marketplace capture."""
import pytest
from test_product_links import client

@pytest.mark.parametrize('platform,url',[('shopee','https://shopee.vn/product/1/2'),('lazada','https://www.lazada.vn/products/pdp-i123-s456.html'),('tiktok_shop','https://shop.tiktok.com/vn/pdp/shirt/123')])
def test_shared_pipeline(client,platform,url):
 c,_=client
 def batch(page):
  return {'url':url,'data_kind':'synthetic','input_method':'browser','reader_version':'1.1.5','captured_at':f'2026-10-29T12:0{page}:00Z','reviews':[
   {'source_review_id':f'synthetic-{page}','text':f'SYNTHETIC page {page}','rating':4,'author_id':f'author-{page}','created_at':'2026-10-29','reader_batch_id':'synthetic-batch','reader_record_key':f'record-{page}','capture_context':f'view-{page}'},
   {'source_review_id':None,'text':f'SYNTHETIC missing ID {page}','rating':None,'author_id':None,'created_at':None,'reader_batch_id':'synthetic-batch','reader_record_key':f'record-{page+2}','capture_context':f'view-{page}'}]}
 response=c.post('/api/product-links/import-batches',json={'analysis_mode':'all','batches':[batch(1),batch(2)]})
 assert response.status_code==202
 result=c.get('/api/product-links/'+str(response.json()['id'])).json()['result']
 assert result['platform']==platform and len(result['reviews'])==4
 assert result['scope']['missing_source_ids']==2
 assert result['purchase_support']['score'] is None
 sid=result['provenance']['snapshot_id']
 snapshot=c.get(f'/api/product-links/snapshots/{sid}').json()
 assert len(snapshot['dataset']['reviews'])==4
 assert snapshot['dataset']['data_kind']=='synthetic'
 replay=c.post(f'/api/product-links/snapshots/{sid}/analyze')
 again=c.get('/api/product-links/'+str(replay.json()['id'])).json()['result']
 assert again['provenance']['sha256']==result['provenance']['sha256']
 assert [r['source_review_id'] for r in again['reviews']]==[r['source_review_id'] for r in result['reviews']]
 assert c.get('/api/product-links').status_code==200
