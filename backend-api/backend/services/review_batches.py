"""Merge immutable imported batches; missing identities remain explicitly uncertain."""
import hashlib
import json
from services.marketplaces import product_identity
from services.review_identity import identify_review


def product_key(data):
    i=product_identity(data['url'])
    return (i['platform'],i.get('shop_id'),i.get('product_id')) if i.get('product_id') else data['url']


def batch_fingerprint(data):
    fields=('text','author_id','rating','created_at','images','videos','language')
    defaults={'text':'','images':[],'videos':[],'language':'unknown'}
    rows=[]
    for raw in data['reviews']:
        row={k:raw.get(k,defaults.get(k)) for k in fields}
        if any(raw.get(k) for k in ('reader_batch_id','reader_record_key','capture_context')):
            row.update({k:raw.get(k) for k in ('reader_batch_id','reader_record_key','capture_context')})
        row['source_review_id']=identify_review(raw)['source_review_id']
        rows.append(row)
    value={'product':product_key(data),'client_captured_at':data.get('client_captured_at'),
        'reviews':rows,'source':data['source']}
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def merge_batches(batches,base=None,analysis_mode='first_1000',reference_threshold=50):
    first=base or batches[0]
    key=product_key(first)
    manifest=list(first.get('batch_manifest',[])) if base else []
    if base and not manifest:
        manifest=[{'sha256':batch_fingerprint(base),'records':len(base['reviews']),'source':base['source'],'snapshot_id':None}]
    seen_batches={x['sha256'] for x in manifest}
    rows=[{**r,'collection_method':r.get('collection_method') or base['source']} for r in base.get('reviews',[])] if base else []
    seen_ids={identify_review(r)['source_review_id'] for r in rows if identify_review(r)['source_review_id'] is not None}
    local_key=lambda r:(r.get('reader_batch_id'),r.get('reader_record_key')) if r.get('reader_batch_id') and r.get('reader_record_key') else None
    evidence=lambda r:json.dumps({k:r.get(k) for k in ('text','author_id','rating','created_at','images','videos','capture_context')},sort_keys=True,ensure_ascii=False)
    seen_local={local_key(r):evidence(r) for r in rows if local_key(r)}
    removed=0;local_removed=0;skipped=0
    for data in batches:
        if product_key(data)!=key:raise ValueError('Cannot combine reviews from different products')
        sha=batch_fingerprint(data)
        if sha in seen_batches:skipped+=1;continue
        seen_batches.add(sha)
        manifest.append({'sha256':sha,'records':len(data['reviews']),'source':data['source'],
            'snapshot_id':data.get('batch_snapshot_id'),'reader_version':data.get('reader_version'),'reader_progress':data.get('reader_progress')})
        for raw in data['reviews']:
            row=identify_review(raw);source=row['source_review_id']
            if source is not None and source in seen_ids:removed+=1;continue
            if source is None and local_key(raw):
                if local_key(raw) in seen_local:
                    if seen_local[local_key(raw)]!=evidence(raw):raise ValueError('Reader local key has conflicting evidence; preserve original data and inspect export')
                    local_removed+=1;continue
                seen_local[local_key(raw)]=evidence(raw)
            if source is not None:seen_ids.add(source)
            rows.append({**row,'collection_method':data['source'],'input_batch_sha256':sha})
    browser=first.get('source')=='browser_page_import' and all(x.get('source')=='browser_page_import' for x in manifest)
    return {**first,'reviews':rows,'source':'browser_page_import' if browser else 'user_supplied_batch_import',
        'data_kind':'synthetic' if any(x.get('data_kind')=='synthetic' for x in ([base] if base else [])+batches) else first.get('data_kind','user_supplied_unverified'),
        'collection_status':'imported','collection_message':'Dữ liệu nhập theo nhiều batch; chưa xác minh độc lập nguồn.',
        'analysis_mode':analysis_mode,'reference_threshold':reference_threshold,'batch_manifest':manifest,
        'batch_source_duplicates_removed':(base or {}).get('batch_source_duplicates_removed',0)+removed,'batch_count':len(manifest),
        'collection_progress':{'input_records_this_request':sum(len(x['reviews']) for x in batches),
            'new_records_this_request':len(rows)-len((base or {}).get('reviews',[])),
            'source_duplicates_this_request':removed,'local_reader_matches_this_request':local_removed,
            'identical_batches_skipped':skipped,'cumulative_records':len(rows),'imported_batches':len(manifest),
            'reader_batches':len({r.get('reader_batch_id') for r in rows if r.get('reader_batch_id')}),
            'reader_declared_views':len({(r.get('reader_batch_id'),r.get('capture_context')) for r in rows if r.get('reader_batch_id') and r.get('capture_context') and r.get('capture_context')!='view-0'}),
            'last_reader_progress':batches[-1].get('reader_progress') if batches else None,'stop_reason':'import_completed'},
        'batch_identity_policy':'source_ids_unique; identical_batches_idempotent; reader_local_keys_only_within_declared_reader_batch; otherwise_missing_ids_preserved',
        'batch_warning':'Thiếu ID: các batch khác nhau có thể chứa review chồng lặp; giữ bản ghi để tránh mất dữ liệu, không gọi đó là người độc lập.'}
