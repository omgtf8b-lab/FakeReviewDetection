"""Read a user-supplied Reader export without inventing source identifiers."""
from datetime import datetime
from services.marketplaces import identify_url

FIELDS=('reader_batch_id','reader_record_key','capture_context','id','source_review_id','text','author_id','rating','created_at','images','videos','language')


def reader_payload(data):
    if not isinstance(data,dict) or data.get('collector')!='fake-review-reader-v1':
        raise ValueError('Expected an original Chrome Reader JSON export')
    platform,url=identify_url(data.get('url',''))
    if data.get('platform')!=platform:raise ValueError('Reader platform does not match product URL')
    rows=data.get('reviews')
    if not isinstance(rows,list) or not 1<=len(rows)<=20000:
        raise ValueError('Reader export must contain 1-20000 reviews')
    captured=data.get('captured_at')
    if not isinstance(captured,str):raise ValueError('Reader captured_at is required')
    try:datetime.fromisoformat(captured.replace('Z','+00:00'))
    except ValueError:raise ValueError('Reader captured_at is invalid') from None
    reviews=[]
    for index,row in enumerate(rows):
        if not isinstance(row,dict):raise ValueError(f'Review {index}: expected an object')
        if 'source_review_id' not in row:
            raise ValueError(f'Review {index}: explicit source_review_id or null required; local id is not substituted')
        source=row['source_review_id']
        if source is not None and not isinstance(source,str):
            raise ValueError(f'Review {index}: source_review_id must be a string or null')
        clean={k:row[k] for k in FIELDS if k in row}
        clean['source_review_id']=source if source and source.strip() else None
        reviews.append(clean)
    progress=data.get('collection_progress')
    progress={**progress,'capture_log':data.get('capture_log',[]),'capture_log_omitted':data.get('capture_log_omitted',0)} if isinstance(progress,dict) else None
    return {'data_kind':'synthetic' if data.get('data_kind')=='synthetic' else 'user_supplied_unverified','reader_version':data.get('reader_version'),'reader_progress':progress,'url':url,'reviews':reviews,'input_method':'browser',
            'product_name':data.get('product_name',''),'captured_at':captured}


def metadata_counts(rows):
    return {'reviews':len(rows),'source_ids':sum(r.get('source_review_id') is not None for r in rows),
        'missing_source_ids':sum(r.get('source_review_id') is None for r in rows),
        'author_ids':sum(bool(r.get('author_id')) for r in rows),
        'ratings':sum(r.get('rating') is not None for r in rows),
        'dates':sum(bool(r.get('created_at')) for r in rows)}
