"""Synthetic export produced by the Shopee parser tests; NOT a live marketplace sample."""
import json
from pathlib import Path
from test_product_links import client
from services.reader_handoff import reader_payload


def test_new_shopee_reader_export_import_snapshot_checksum_replay(client):
    data=json.loads((Path(__file__).resolve().parents[3]/'browser-reader/tests/fixtures/shopee-modern-export.synthetic.json').read_text(encoding='utf-8'))
    assert data['reader_version']=='1.1.6' and data['data_kind']=='synthetic'
    payload=reader_payload(data)
    c,_=client
    response=c.post('/api/product-links/import-batches',json={'analysis_mode':'all','batches':[payload]})
    assert response.status_code==202
    result=c.get('/api/product-links/'+str(response.json()['id'])).json()['result']
    assert result['platform']=='shopee' and len(result['reviews'])==2
    assert [r['source_review_id'] for r in result['reviews']]==['10001','10002']
    assert all(r['created_at'] is None and r['author_id'] is None and r['rating']==5 for r in result['reviews'])
    assert result['purchase_support']['score'] is None
    assert result['purchase_support']['status']=='INSUFFICIENT_EVIDENCE'
    sid=result['provenance']['snapshot_id']
    stored=c.get(f'/api/product-links/snapshots/{sid}').json()['dataset']
    assert stored['data_kind']=='synthetic' and len(stored['reviews'])==2
    assert stored['batch_manifest'][0]['reader_version']=='1.1.6'
    replay=c.post(f'/api/product-links/snapshots/{sid}/analyze')
    again=c.get('/api/product-links/'+str(replay.json()['id'])).json()['result']
    assert again['provenance']['sha256']==result['provenance']['sha256']
    assert [r['source_review_id'] for r in again['reviews']]==['10001','10002']
    assert c.get('/api/product-links').status_code==200
