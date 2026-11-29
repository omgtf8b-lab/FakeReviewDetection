"""Persist collection evidence before analysis. No network or model side effects."""
import hashlib
import json
from sqlalchemy.orm import Session
from extended_models import CollectionSnapshot,CollectedReview
from services.browser_diagnostics import public_collection


def encode(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def collection_evidence_key(data):
    """Ignore observation timestamps only; changed content/metadata remains new evidence."""
    value={k:v for k,v in data.items() if k not in ('captured_at','storage_schema','ingestion')}
    value['reviews']=[{k:v for k,v in r.items() if k!='captured_at'} for r in data.get('reviews',[])]
    return digest(encode(value))


def save_live_collection(db,user_id,data):
    """Reuse an identical owned snapshot only when all source identities are present.

    Historical snapshots are immutable. New/content-changed evidence gets a new
    snapshot; this is NOT a cross-snapshot SQL uniqueness constraint or migration.
    """
    from services.review_identity import prepare_collection,historical_source_id
    from services.marketplaces import product_identity
    prepared=prepare_collection(public_collection(data));identity=product_identity(prepared['url'])
    current_ids={r['source_review_id'] for r in prepared['reviews'] if r['source_review_id'] is not None}
    previous_ids=set();same=None;key=collection_evidence_key(prepared)
    candidates=db.query(CollectionSnapshot).filter(CollectionSnapshot.user_id==user_id,
        CollectionSnapshot.platform==prepared['platform']).yield_per(50)
    for candidate in candidates:
        try:
            if digest(candidate.payload)!=candidate.sha256:continue
            previous=json.loads(candidate.payload)
            if previous.get('data_kind')=='synthetic' and prepared.get('data_kind')!='synthetic':continue
            if previous.get('data_kind')!='synthetic' and prepared.get('data_kind')=='synthetic':continue
            if product_identity(previous['url'])!=identity:continue
            previous_ids.update(value for r in previous.get('reviews',[]) if (value:=historical_source_id(previous,r)) is not None)
            if prepared['reviews'] and not prepared['missing_source_ids'] and collection_evidence_key(previous)==key:
                # Verify row indexes/checksums too before reusing an old snapshot.
                load_collection(db,candidate.id,user_id);same=candidate
        except (KeyError,ValueError,TypeError,LookupError):continue
    ingestion={'observed_records':len(data.get('reviews',[])),
        'distinct_source_ids_observed':len(current_ids),'previously_seen_source_ids':len(current_ids&previous_ids),
        'new_source_ids':len(current_ids-previous_ids),'missing_source_ids':prepared['missing_source_ids'],
        'snapshot_reused':same is not None,'review_rows_written_this_run':0 if same is not None else len(prepared['reviews']),
        'scope':'same_owner_and_product; historical snapshots retain their own rows',
        'limitation':'Cross-process concurrent duplicates require an approved DB uniqueness design; missing IDs are not globally deduplicated.'}
    snapshot=same if same is not None else save_collection(db,user_id,prepared)
    snapshot._live_ingestion=ingestion
    return snapshot


def page_evidence_key(rows):
    fields=('source_review_id','text','author_id','created_at','rating','images','videos','language')
    return digest(encode([{k:r.get(k) for k in fields} for r in rows]))


def materialize_pages(db,user_id,url,references,source=None,data_kind=None):
    """Verify owned immutable page snapshots and combine their current product view."""
    from services.marketplaces import product_identity
    identity=product_identity(url);rows=[];seen=set();used=set()
    if not isinstance(references,list) or not 1<=len(references)<=2000:raise ValueError('Invalid page manifest')
    for ref in references:
        if not isinstance(ref,dict):raise ValueError('Invalid page reference')
        if type(ref.get('snapshot_id')) is not int or ref['snapshot_id'] in used:raise ValueError('Invalid repeated page reference')
        used.add(ref['snapshot_id'])
        page=db.query(CollectionSnapshot).filter_by(id=ref['snapshot_id'],user_id=user_id).first()
        if page is None or page.sha256!=ref.get('sha256') or digest(page.payload)!=page.sha256:raise ValueError('Page reference integrity mismatch')
        raw=json.loads(page.payload)
        # No recursive manifest graph; page references must be leaf evidence.
        if raw.get('storage_schema')!='review-rows-v1' or product_identity(raw['url'])!=identity:raise ValueError('Wrong product or nested manifest')
        mixed_sources={'browser_page_import','lazada_public_reviews_endpoint','shopee_public_reviews_endpoint',
                       'public_page_structured_data','selenium_rendered_page','user_supplied_review_import',
                       'user_supplied_csv_import','user_supplied_batch_import'}
        if source is not None and raw.get('source')!=source:
            if source!='user_supplied_batch_import' or raw.get('source') not in mixed_sources:
                raise ValueError('Page source mismatch')
        if (raw.get('data_kind')=='synthetic')!=(data_kind=='synthetic'):raise ValueError('Cannot mix real and synthetic pages')
        _,data=load_collection(db,page.id,user_id)
        for row in data['reviews']:
            row_source_id=row.get('source_review_id')
            if row_source_id is not None:
                if row_source_id in seen:continue
                seen.add(row_source_id);rows.append(row)
            else:
                # Internal view key only, never a fabricated source ID.
                rows.append({**row,'id':'manifest-'+digest(encode([page.id,row['id']]))[:48],'source_review_id':None})
            if len(rows)>20000:raise ValueError('Materialized view exceeds supported limit')
    return rows


def save_page_manifest(db,user_id,data,references):
    """Persist references only: no duplicate CollectedReview rows for the combined view."""
    from services.review_identity import prepare_collection
    prepared=prepare_collection(public_collection(data))
    # Build expected evidence from verified DB pages, not an unverified caller row list.
    rows=materialize_pages(db,user_id,prepared['url'],references,prepared.get('source'),prepared.get('data_kind'))
    prepared.update(reviews=[],storage_schema='review-page-manifest-v1',page_snapshots=references,
                    materialized_review_count=len(rows),page_evidence_sha256=page_evidence_key(rows))
    raw=encode(prepared);key=collection_evidence_key(prepared)
    for old in db.query(CollectionSnapshot).filter(CollectionSnapshot.user_id==user_id,
            CollectionSnapshot.canonical_url==prepared['url']).yield_per(50):
        if digest(old.payload)!=old.sha256:continue
        previous=json.loads(old.payload)
        if previous.get('storage_schema')=='review-page-manifest-v1' and collection_evidence_key(previous)==key:
            load_collection(db,old.id,user_id);old._manifest_reused=True;return old
    snapshot=CollectionSnapshot(user_id=user_id,canonical_url=prepared['url'],platform=prepared['platform'],
            source=prepared['source'],payload=raw,sha256=digest(raw))
    db.add(snapshot);db.flush();snapshot._manifest_reused=False;return snapshot


def save_collection(db:Session,user_id:int,data:dict):
    """Flush an immutable dataset plus queryable review rows; caller commits."""
    from services.review_identity import prepare_collection
    data=prepare_collection(public_collection(data))
    raw=encode({**data,'storage_schema':'review-rows-v1'})
    snapshot=CollectionSnapshot(user_id=user_id,canonical_url=data['url'],platform=data['platform'],
        source=data['source'],payload=raw,sha256=digest(raw))
    db.add(snapshot);db.flush()
    seen=set()
    for review in data['reviews']:
        key=str(review['id'])
        if key in seen:continue
        if not key or len(key)>150:raise ValueError('Invalid source review ID')
        seen.add(key);payload=encode({**review,'id':key})
        db.add(CollectedReview(snapshot_id=snapshot.id,source_review_id=key,content=review.get('text') or '',
            rating=review.get('rating'),author_id=review.get('author_id'),payload=payload,sha256=digest(payload)))
    db.flush()
    return snapshot


def load_collection(db:Session,snapshot_id:int,user_id:int):
    """Only load the owner's data, verifying evidence and normalized records."""
    snapshot=db.query(CollectionSnapshot).filter_by(id=snapshot_id,user_id=user_id).first()
    if snapshot is None:raise LookupError('Collection not found')
    if digest(snapshot.payload)!=snapshot.sha256:raise ValueError('Collection checksum mismatch')
    data=json.loads(snapshot.payload)
    if data.get('storage_schema')=='review-page-manifest-v1':
        rows=materialize_pages(db,user_id,data['url'],data.get('page_snapshots'),data.get('source'),data.get('data_kind'))
        if len(rows)!=data.get('materialized_review_count') or page_evidence_key(rows)!=data.get('page_evidence_sha256'):
            raise ValueError('Materialized page evidence checksum mismatch')
        data={**data,'reviews':rows}
        return snapshot,data
    rows=db.query(CollectedReview).filter_by(snapshot_id=snapshot.id).order_by(CollectedReview.id).all()
    # Old snapshots remain usable without a destructive database migration.
    if rows or data.get('storage_schema')=='review-rows-v1':
        expected={}
        for r in data['reviews']:expected.setdefault(str(r['id']),{**r,'id':str(r['id'])})
        normalized=[]
        for row in rows:
            if digest(row.payload)!=row.sha256:raise ValueError('Review checksum mismatch')
            value=json.loads(row.payload)
            if value!=expected.pop(row.source_review_id,None):raise ValueError('Review does not match evidence')
            if row.content!=(value.get('text') or '') or row.rating!=value.get('rating') or row.author_id!=value.get('author_id'):
                raise ValueError('Review index does not match evidence')
            normalized.append(value)
        if expected:raise ValueError('Missing collected review')
        data['reviews']=normalized
    return snapshot,data
