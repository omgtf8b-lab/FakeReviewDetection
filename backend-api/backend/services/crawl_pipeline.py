"""Public library interface: URL -> local database -> analysis of saved evidence."""
from services.collection_strategy import collect_bounded
from services.marketplaces import identify_url
from services.review_repository import save_collection,load_collection,save_live_collection
from services.link_analysis import analyze


def crawl_to_database(db,user_id,url,limit=1000,mode='auto',collector=None,on_saved=None,before_commit=None):
    """Commit each streamed page; preserve immutable rows and a replayable manifest."""
    from services.review_repository import save_page_manifest
    from services.review_identity import identify_review
    from services.marketplaces import product_identity
    _,url=identify_url(url)
    if not 1<=limit<=20000:raise ValueError('Review limit must be between 1 and 20000')
    if mode not in ('auto','browser','http'):raise ValueError('Unknown collection mode')
    identity=product_identity(url)
    def same_product(candidate):
        observed=product_identity(candidate)
        return observed['platform']==identity['platform'] and (not identity.get('product_id') or observed==identity)
    selected=collector or collect_bounded;references=[];known=set();rows=[];seen_batches=set();last=None
    written=0;new_ids=0;observed=0;duplicates=0
    def checkpoint(batch):
        nonlocal last,written,new_ids,observed,duplicates,identity
        if not same_product(batch['url']):raise ValueError('Stream product mismatch')
        if not identity.get('product_id'):identity=product_identity(batch['url'])
        if not batch.get('reviews'):return
        source=batch.get('source')
        if last and source!=last.get('source'):raise ValueError('Cannot mix collector sources in one stream')
        # A page event key is local protocol provenance, never a source review ID.
        from services.review_repository import digest,encode
        signature=digest(encode(batch))
        if signature in seen_batches:return
        seen_batches.add(signature);delta=[];observed+=len(batch['reviews'])
        for raw in batch['reviews']:
            row=identify_review(raw);key=row['source_review_id']
            if key is not None and key in known:duplicates+=1;continue
            if len(rows)+len(delta)>=limit:break
            if key is not None:known.add(key)
            delta.append(row)
        if not delta:return
        page=save_live_collection(db,user_id,{**batch,'reviews':delta})
        stats=page._live_ingestion;written+=stats['review_rows_written_this_run'];new_ids+=stats['new_source_ids']
        ref={'snapshot_id':page.id,'sha256':page.sha256}
        if ref not in references:references.append(ref)
        rows.extend(delta);last={**batch,'reviews':rows,'collection_phase':'page_checkpoint'}
        snapshot=save_page_manifest(db,user_id,last,list(references))
        if before_commit:before_commit(snapshot)
        db.commit();db.refresh(snapshot)
        if on_saved:on_saved(snapshot)
    # Custom collectors retain their old simple contract unless they explicitly accept on_batch.
    import inspect
    accepts='on_batch' in inspect.signature(selected).parameters
    kwargs={'on_batch':checkpoint} if accepts else {}
    data=selected(url,limit,**kwargs) if mode=='auto' else selected(url,limit,mode=mode,**kwargs)
    if not same_product(data['url']):raise ValueError('Final collection product mismatch')
    if references:
        if not data.get('reviews'):
            data={**last,'collection_phase':'collection_finished','collection_status':'reviews_collected',
                  'collection_warning':data.get('collection_message','Worker dừng sau khi đã lưu một phần dữ liệu.'),
                  'collection_stop_status':data.get('collection_status'),'diagnostics':data.get('diagnostics'),
                  'attempts':data.get('attempts',[])}
        else:
            # Add final rows not emitted in a page event, without losing provenance.
            from collections import Counter
            from services.review_repository import page_evidence_key
            missing=Counter(page_evidence_key([r]) for r in rows if r['source_review_id'] is None);counts=Counter();remainder=[]
            for raw in data['reviews']:
                row=identify_review(raw);key=row['source_review_id']
                if key is not None:
                    if key not in known:remainder.append(row)
                else:
                    fingerprint=page_evidence_key([row]);counts[fingerprint]+=1
                    if counts[fingerprint]>missing[fingerprint]:remainder.append(row)
            if remainder:checkpoint({**data,'reviews':remainder})
        data={**data,'reviews':rows,'collection_phase':'collection_finished'}
        snapshot=save_page_manifest(db,user_id,data,list(references))
        if before_commit:before_commit(snapshot)
        db.commit();db.refresh(snapshot)
        snapshot._live_ingestion={'observed_records':observed,'distinct_source_ids_observed':len(known),
            'new_source_ids':new_ids,'previously_seen_source_ids':max(0,len(known)-new_ids),
            'missing_source_ids':sum(r['source_review_id'] is None for r in rows),'within_run_source_duplicates':duplicates,
            'review_rows_written_this_run':written,'snapshot_reused':getattr(snapshot,'_manifest_reused',False),
            'persisted_page_batches':len(references),'scope':'same_owner_product_current_view; historical pages retained',
            'observed_records_basis':'collector_page_events_after_source_parser_dedup'}
    else:
        snapshot=save_live_collection(db,user_id,data)
        if before_commit:before_commit(snapshot)
        db.commit();db.refresh(snapshot)
    if on_saved:on_saved(snapshot)
    return snapshot


def analyze_from_database(db,snapshot_id,user_id,inspect_images=False,analyzer=None):
    """Re-read and verify persisted records, without collecting a second time."""
    snapshot,data=load_collection(db,snapshot_id,user_id)
    result=(analyzer or analyze)(data,inspect_images)
    result['storage']={'snapshot_id':snapshot.id,'review_table':'collected_reviews_via_page_manifest' if data.get('storage_schema')=='review-page-manifest-v1' else 'collected_reviews' if data.get('storage_schema') else 'collection_snapshots_legacy_json',
        'deduplication':'source_review_id_within_snapshot','persisted_before_analysis':True}
    return snapshot,result
