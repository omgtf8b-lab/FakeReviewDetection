"""Owned Reader batches -> immutable existing repository; caller owns transaction."""
from services.review_repository import load_collection,save_live_collection,save_page_manifest
from services.review_batches import merge_batches

def persist_reader_batch(db,user_id,data,base_snapshot_id=None):
    base=None;refs=[]
    if base_snapshot_id is not None:
        root,base=load_collection(db,base_snapshot_id,user_id)
        # Validate product identity before writing any evidence.
        merged=merge_batches([data],base,data.get('analysis_mode','first_1000'),data.get('reference_threshold',50))
        if base.get('storage_schema')=='review-page-manifest-v1':refs=list(base['page_snapshots'])
        elif base.get('storage_schema')=='review-rows-v1':refs=[{'snapshot_id':root.id,'sha256':root.sha256}]
        else:
            normalized=save_live_collection(db,user_id,base)
            refs=[{'snapshot_id':normalized.id,'sha256':normalized.sha256}]
    else:merged=merge_batches([data],None,data.get('analysis_mode','first_1000'),data.get('reference_threshold',50))
    start=len(base['reviews']) if base else 0
    delta=merged['reviews'][start:]
    written=0
    if delta:
        page=save_live_collection(db,user_id,{**data,'reviews':delta})
        written=page._live_ingestion['review_rows_written_this_run']
        ref={'snapshot_id':page.id,'sha256':page.sha256}
        if ref not in refs:refs.append(ref)
    if not refs:raise ValueError('No Reader evidence')
    source='user_supplied_batch_import' if base and base.get('source')!='browser_page_import' else 'browser_page_import'
    snapshot=save_page_manifest(db,user_id,{**merged,'source':source,'purchase_policy':data.get('purchase_policy',{})},refs)
    stats={**merged['collection_progress'],'review_rows_written':written,'source_duplicates':merged['collection_progress']['source_duplicates_this_request'],
           'stored_reviews':len(merged['reviews']),'new_reviews':len(delta),'snapshot_id':snapshot.id}
    return snapshot,stats
