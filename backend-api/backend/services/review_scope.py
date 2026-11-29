"""Explicit sample boundaries; descriptive rule groups are not AI authenticity labels."""
from collections import Counter
from services.purchase_support import sentiment
from services.review_quality import label_only_text,tiny_image_url_hint

DEFAULT_SAMPLE=1000
MAX_COLLECTION_RUN=20000


def usable(row):
    return bool(str(row.get('text') or '').strip() and not label_only_text(row.get('text'))) or any(
        not tiny_image_url_hint(u) for u in row.get('images',[])) or bool(row.get('videos'))


def scope_summary(collected,all_rows,analyzed):
    total=collected.get('reported_total')
    total=total if type(total) is int and total>0 else None
    missing=sum(r.get('source_review_id') is None for r in all_rows)
    unique=len({r['source_review_id'] for r in all_rows if r.get('source_review_id') is not None})
    groups=Counter('uncertain' if not usable(r) else 'suspected_spam' if r.get('signals') else 'low_signals' for r in analyzed)
    attitudes=Counter(sentiment(r)['label'] for r in analyzed)
    eligible=[r for r in analyzed if usable(r)]
    model_ready=len(eligible)>=30 and all(r.get('model_analysis',{}).get('task')=='review_spam' and
        r.get('model_analysis',{}).get('status')=='analyzed' for r in eligible)
    comparable=total is not None and not missing and unique<=total
    return {'analysis_mode':collected.get('analysis_mode','first_1000'),
        'sampling_method':'all_approved_at_snapshot' if collected.get('internal_review_scope')=='all_approved_at_snapshot' else 'first_observed_order_not_random' if collected.get('analysis_mode','first_1000')!='all' else 'all_collected_records_not_all_marketplace_reviews',
        'source_reported_total':total,'raw_batch_records':sum(x.get('records',0) for x in collected.get('batch_manifest',[])) or len(all_rows),
        'batch_count':collected.get('batch_count',1),'collection_run_record_budget':collected.get('limit'),'collected_records':len(all_rows),'valid_records':sum(usable(r) for r in all_rows),
        'selected_records':len(analyzed),'analyzed_records':len(eligible),'unique_source_ids':unique,'missing_source_ids':missing,
        'coverage_ratio':unique/total if comparable else None,
        'analysis_coverage_ratio':len(eligible)/total if comparable else None,
        'coverage_basis':'unique_source_ids_vs_reported_total' if comparable else 'unverified_comparison',
        'coverage_warning':'Số nguồn công bố có thể khác số review có nội dung. Thiếu ID thì chưa xác minh bao phủ hoặc số người độc lập.',
        'groups':{k:groups[k] for k in ('low_signals','suspected_spam','uncertain')},
        'sentiment':{'method':'source_rating_or_validated_model','counts':{**{k:attitudes[k] for k in ('positive','neutral','negative','unassessed')},'neutral_or_unknown':attitudes['neutral']+attitudes['unassessed'],'mixed':0}},
        'reference_threshold_percent':collected.get('reference_threshold',50),
        'trend_status':'model_and_sample_available_pending_validation' if model_ready else 'insufficient_model_or_sample_evidence',
        'purchase_recommendation':None,'identity_warning':'Ít dấu hiệu không chứng minh người thật, hàng thật hoặc bảo đảm đáng mua.'}
