"""Source identifiers and local evidence keys have separate meanings."""
import hashlib
import json
import re
from datetime import datetime, timezone


def identify_review(row):
    value = dict(row)
    # Explicit null means the source did not expose an identifier.
    legacy_generated=isinstance(value.get('id'),str) and re.fullmatch(r'(?:page-[0-9a-f]{24}|visible-[0-9a-f]{64}(?:-\d+)?|entry-\d+)',value['id'])
    source = value.get('source_review_id', None if legacy_generated else value.get('id'))
    source = str(source) if source is not None and not isinstance(source,bool) and str(source).strip() else None
    if source is not None and (source.strip().upper() in {'DA_AN','[DA_AN]','REDACTED','[REDACTED]','NULL','NONE','N/A','UNKNOWN','HIDDEN','UNDEFINED'} or re.fullmatch(r'0+',source.strip())):
        source=None

    if source is not None and len(source) > 5000:
        raise ValueError('Source review ID exceeds supported length')
    evidence = {k: value.get(k) for k in ('text', 'author_id', 'created_at', 'rating', 'images', 'videos')}
    fingerprint = hashlib.sha256(json.dumps(evidence, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    local = value.get('id') if value.get('identity_method') == 'content_fingerprint' else None
    source_key=source if source is None or len(source)<=150 else 'source-'+hashlib.sha256(source.encode()).hexdigest()
    value.update(source_review_id=source, id=source_key or local or 'local-' + fingerprint[:40],
                 identity_method=('source' if source_key==source else 'source_hash') if source else 'content_fingerprint')
    return value


def prepare_collection(data):
    """Normalize only new evidence; historical snapshots are never rewritten."""
    from services.collection_identity import collection_identity
    result = dict(data)
    captured = result.get('captured_at') or datetime.now(timezone.utc).isoformat()
    identity = collection_identity(result)
    rows = {}; occurrences = {}
    for raw in result.get('reviews', []):
        row = identify_review(raw)
        if row['source_review_id'] is None:
            # Equal text is evidence of repetition, not proof of the same review.
            base=identify_review({**row,'id':None,'identity_method':None})['id']
            occurrences[base]=occurrences.get(base,0)+1
            row['id']=base+'-'+str(occurrences[base])
        row.update(platform=identity['platform'], product_id=identity['product_id'],
                   source_url=result['url'], captured_at=captured,
                   collection_method=(row.get('collection_method') if result.get('source')=='user_supplied_batch_import' and row.get('collection_method') else result.get('source','unknown')))
        rows.setdefault(row['id'], row)
    result.update(reviews=list(rows.values()), captured_at=captured,
                  review_identity_schema='source-and-local-v1',
                  duplicate_records_removed=len(data.get('reviews', [])) - len(rows),
                  missing_source_ids=sum(r['source_review_id'] is None for r in rows.values()))
    sources={'internal_demo':'internal_marketplace','browser_page_import':'chrome_reader','user_supplied_review_import':'imported_json',
             'user_supplied_csv_import':'imported_csv','user_supplied_batch_import':'imported_batches','user_written_review':'user_written','authorized_api':'authorized_api'}
    result['source_category']=sources.get(result.get('source'),'direct_collection' if result.get('source') in {
        'lazada_public_reviews_endpoint','shopee_public_reviews_endpoint','public_page_structured_data','selenium_rendered_page'} else 'other')
    return result


def historical_source_id(collection,row):
    """Read old public-HTTP payload IDs without confusing DB/local/user-written keys.

    These two legacy adapters populated id from cmtid/reviewRateId. Explicit null
    remains authoritative. No stored payload is rewritten by this compatibility read.
    """
    if 'source_review_id' in row:
        return identify_review(row)['source_review_id']
    if collection.get('source') not in ('lazada_public_reviews_endpoint','shopee_public_reviews_endpoint'):
        return None
    value=row.get('id')
    return str(value) if not isinstance(value,bool) and 0<len(str(value or ''))<=150 and str(value).isascii() and str(value).isdigit() and int(str(value))>0 else None
