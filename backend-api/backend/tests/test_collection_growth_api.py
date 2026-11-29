from test_product_links import client
from test_collection_growth import reader_batch


def test_reader_cumulative_exports_keep_null_source_ids_metadata_and_replay(client):
    c,_=client
    def body(n,stamp):
        data=reader_batch(n,stamp)
        return {'url':data['url'],'reader_version':'1.1.5','data_kind':'synthetic','input_method':'browser',
            'captured_at':data['client_captured_at'],'reviews':data['reviews'],
            'reader_progress':{'captures':stamp,'declared_views':stamp,'latest_read_method':'visible_dom',
                'latest_visible_reviews':10,'latest_visible_candidates':10,'latest_new_reviews':10,
                'latest_duplicate_source_ids':0,'latest_same_view_matches':0,'stored_in_batch':n,
                'unsaved_due_to_limit':0,'stop_reason':'waiting_for_user_navigation','capture_log':[]}}
    job=c.post('/api/product-links/import-batches',json={'analysis_mode':'all','batches':[body(10,1),body(20,2),body(30,3)]})
    assert job.status_code==202
    result=c.get('/api/product-links/'+str(job.json()['id'])).json()['result']
    assert len(result['reviews'])==30 and result['scope']['missing_source_ids']==30
    assert result['collection_progress']['local_reader_matches_this_request']==30
    assert result['collection_progress']['last_reader_progress']['declared_views']==3
    assert all(r['source_review_id'] is None and r['reader_record_key'] for r in result['reviews'])
    sid=result['provenance']['snapshot_id']
    snapshot=c.get(f'/api/product-links/snapshots/{sid}').json()
    assert len(snapshot['dataset']['reviews'])==30
    assert snapshot['dataset']['batch_manifest'][-1]['reader_version']=='1.1.5'
    replay=c.post(f'/api/product-links/snapshots/{sid}/analyze')
    again=c.get('/api/product-links/'+str(replay.json()['id'])).json()['result']
    assert again['provenance']['sha256']==result['provenance']['sha256']
    assert again['collection_progress']==result['collection_progress']
    assert again['purchase_support']['score'] is None
    base={'analysis_mode':'all','base_snapshot_id':sid,'batches':[body(30,4)]}
    repeated=c.post('/api/product-links/import-batches',json=base)
    repeated=c.get('/api/product-links/'+str(repeated.json()['id'])).json()['result']
    assert len(repeated['reviews'])==30
    assert repeated['collection_progress']['new_records_this_request']==0
    assert repeated['collection_progress']['local_reader_matches_this_request']==30