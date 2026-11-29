"""Synthetic session and DEV-gate contracts, not live capture evidence."""
import importlib.util,json
from pathlib import Path
import pytest
from services.review_media_display import display_review_images
from services.seller_assessment import seller_assessment
from test_product_links import client

def test_media_alias_preserves_raw_and_never_invents_url():
    original='https://down-vn.img.susercontent.com/file/synthetic';thumb=original+'@resize_w72_nl.webp';raw=[thumb,original]
    assert display_review_images(raw,'shopee')==[original] and raw==[thumb,original]
    assert display_review_images([thumb],'shopee')==[thumb]
    assert display_review_images(raw,'lazada')==raw

def test_seller_never_inferred_from_unverified_product_data():
    r=seller_assessment({'seller_score':100,'reviews':[{'rating':5}]*1000})
    assert r['score'] is None and r['status']=='INSUFFICIENT_EVIDENCE' and r['evidence']==[]

def test_session_export_201_uses_existing_contract(client):
    c,_=client
    rows=[{'source_review_id':str(i),'text':f'SYNTHETIC record {i}','rating':5,'reader_batch_id':'synthetic-session','reader_record_key':f'record-{i+1}','capture_context':'view-1' if i<200 else 'view-2'} for i in range(201)]
    body={'url':'https://shopee.vn/product/1/2','reader_version':'1.2.0','data_kind':'synthetic','input_method':'browser','captured_at':'2026-10-30T00:00:00Z','reviews':rows,'reader_progress':{'captures':2,'declared_views':2,'latest_read_method':'visible_dom','view_basis':'source_id_set_change','latest_visible_reviews':1,'latest_new_reviews':1,'latest_duplicate_source_ids':0,'latest_same_view_matches':0,'stored_in_batch':201,'usable_for_rules':201,'rating_records':201,'unsaved_due_to_limit':0,'stop_reason':'waiting_for_user_navigation','capture_log':[]}}
    reply=c.post('/api/product-links/import-batches',json={'batches':[body],'analysis_mode':'all'});assert reply.status_code==202
    result=c.get('/api/product-links/'+str(reply.json()['id'])).json()['result']
    assert len(result['reviews'])==201 and result['purchase_support']['score'] is None
    assert result['rules_version']=='review-signals-v1' and result['analysis_version']=='review-analysis-v1'
    assert result['collection_progress']['last_reader_progress']['stored_in_batch']==201
    sid=result['provenance']['snapshot_id'];again=c.post(f'/api/product-links/snapshots/{sid}/analyze')
    assert c.get('/api/product-links/'+str(again.json()['id'])).json()['result']['provenance']['sha256']==result['provenance']['sha256']

def test_pg_guard_protects_production_and_deferred_staging(tmp_path):
    spec=importlib.util.spec_from_file_location('pg_preflight',Path(__file__).resolve().parents[1]/'scripts/pg_collection_preflight.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    p=tmp_path/'target.json';good={'purpose':'fake-review-dev-only','approved_by_user':True,'host':'127.0.0.1','port':55433,'database':'frd_test_collection','username':'frd_test_collection'}
    p.write_text(json.dumps(good));assert m.approved_target(p)['port']==55433
    for overrides in [{'port':5432},{'port':55432},{'host':'localhost'},{'database':'postgres'},{'username':'postgres'},{'approved_by_user':False}]:
        p.write_text(json.dumps({**good,**overrides}))
        with pytest.raises(ValueError):m.approved_target(p)
