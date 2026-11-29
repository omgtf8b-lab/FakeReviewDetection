"""Transparent sample support P/N; never a probability of product authenticity or quality."""
from collections import Counter
from math import ceil, isfinite
from services.review_quality import label_only_text,tiny_image_url_hint

DEFAULT_POLICY={'min_reviews':30,'min_joint_ratio':.5,'min_coverage':.5,'max_missing_id_ratio':.2,'require_source_ids':False,
    'consider_score':60.,'caution_below':40.,'require_reported_total':True,'max_suspicious_percent':40.}


def usable(row):
    return bool(str(row.get('text') or '').strip() and not label_only_text(row.get('text'))) or any(not tiny_image_url_hint(x) for x in row.get('images',[])) or bool(row.get('videos'))


def sentiment(row):
    approved=row.get('sentiment_analysis')
    if isinstance(approved,dict) and approved.get('task')=='review_sentiment' and approved.get('status')=='analyzed' and approved.get('validation_status')=='approved' and approved.get('model_version') and approved.get('label') in ('positive','neutral','negative'):
        return {'label':approved['label'],'method':'validated_sentiment_model','model_version':approved['model_version']}
    rating=row.get('rating')
    if isinstance(rating,(int,float)) and not isinstance(rating,bool) and isfinite(rating) and 1<=rating<=5:
        return {'label':'positive' if rating>=4 else 'negative' if rating<=2 else 'neutral','method':'source_rating_not_NLP'}
    return {'label':'unassessed','method':'unavailable'}


def annotate(row):
    return {**row,'assessment_group':'uncertain' if not usable(row) else 'suspected_spam' if row.get('signals') else 'low_signals',
        'sentiment_assessment':sentiment(row)}


def purchase_summary(collected,all_rows,analyzed):
    policy={**DEFAULT_POLICY,**collected.get('purchase_policy',{})}
    rows=[annotate(r) for r in analyzed]
    groups=Counter(r['assessment_group'] for r in rows)
    attitudes=Counter(r['sentiment_assessment']['label'] for r in rows)
    joint=[r for r in rows if r['assessment_group']!='uncertain' and r['sentiment_assessment']['label']!='unassessed']
    positives=[r for r in joint if r['assessment_group']=='low_signals' and r['sentiment_assessment']['label']=='positive']
    low_joint=[r for r in joint if r['assessment_group']=='low_signals']
    n=len(joint);p=len(positives);selected=len(rows);collected_count=len(all_rows)
    total=collected.get('reported_total');total=total if type(total) is int and total>0 else None
    approximate=min(1,collected_count/total) if total else None
    coverage_target=ceil(total*policy['min_coverage']) if total is not None else None
    sample_target=max(policy['min_reviews'],coverage_target) if coverage_target is not None else None
    missing=sum(r.get('source_review_id') is None for r in all_rows)
    missing_ratio=missing/collected_count if collected_count else 1
    joint_ratio=n/selected if selected else 0
    reasons=[]
    if n<policy['min_reviews']:reasons.append({'code':'small_joint_sample','message':f'Chỉ có {n} review đủ hai loại thông tin; mức tham khảo tối thiểu là {policy["min_reviews"]}.'})
    if joint_ratio<policy['min_joint_ratio']:reasons.append({'code':'insufficient_joint_information','message':'Nhiều review thiếu nội dung kiểm tra hoặc thiếu sao/sentiment hợp lệ.'})
    if total is None and policy['require_reported_total']:reasons.append({'code':'unknown_source_total','message':'Chưa biết tổng đánh giá nguồn để đối chiếu độ phủ.'})
    if total is not None and collected_count>total:reasons.append({'code':'inconsistent_source_total','message':'Số bản đã thu lớn hơn tổng khai báo; cần đối chiếu lại mẫu số trước khi nhận định.'})
    if approximate is not None and approximate<policy['min_coverage']:reasons.append({'code':'low_coverage','message':'Độ phủ tham khảo còn thấp so với tổng nguồn công bố.'})
    if policy.get('require_source_ids',False) and missing_ratio>policy['max_missing_id_ratio']:reasons.append({'code':'uncertain_source_identity','message':'Thiếu nhiều ID nguồn nên chưa xác minh chồng lặp hoặc số người độc lập.'})
    score=round(100*p/n,2) if n and not reasons else None
    status='INSUFFICIENT_EVIDENCE' if score is None else 'CONSIDER' if score>=policy['consider_score'] else 'CAUTION' if score<policy['caution_below'] else 'REVIEW_MORE'
    warning_reasons=[]
    flagged=sum(bool(row.get('signals')) for row in rows)
    abnormal_percent=round(100*flagged/selected,2) if selected else None
    if collected.get('platform')=='frd_marketplace' and abnormal_percent is not None and abnormal_percent>=policy['max_suspicious_percent']:
        warning_reasons.append({'code':'high_abnormal_ratio','message':f'{flagged}/{selected} bình luận có dấu hiệu ({abnormal_percent}%), đạt ngưỡng cảnh báo {policy["max_suspicious_percent"]}%.'})
        if score is not None:status='CAUTION'
    conclusions={'INSUFFICIENT_EVIDENCE':'Chưa đủ dữ liệu để đưa ra khuyến nghị mua hàng đáng tin cậy.',
        'CONSIDER':'Có thể cân nhắc mua, nhưng nên xem thêm các phản hồi tiêu cực.',
        'REVIEW_MORE':'Cần xem xét thêm các phản hồi và đối chiếu nhu cầu trước khi mua.',
        'CAUTION':'Nên thận trọng; mẫu hiện có ít tín hiệu ủng hộ mua theo công thức tham khảo.'}
    sample_observation=(f'Trong {selected} review được chọn, có {attitudes["positive"]} phản hồi tích cực, '
        f'{attitudes["neutral"]} trung lập, {attitudes["negative"]} tiêu cực và '
        f'{attitudes["unassessed"]} chưa xác định thái độ theo sao nguồn hoặc model sentiment hợp lệ. '
        f'{groups["suspected_spam"]} review có dấu hiệu cần kiểm tra; đây chưa phải review giả đã xác minh.') if selected else 'Chưa nhận được review để mô tả trải nghiệm sản phẩm.'
    next_step=('Chưa nên quyết định mua chỉ từ mẫu này. Xem thêm đánh giá thấp sao, ảnh sử dụng thực tế và chính sách đổi trả.'
        if reasons else conclusions[status])
    return {'data_kind':collected.get('data_kind','source_unverified'),'version':'purchase-support-v1','status':status,'conclusion':conclusions[status],'score':score,
        'sample_target':{'minimum_eligible':policy['min_reviews'],'minimum_collected':sample_target,
            'additional_eligible':max(0,policy['min_reviews']-n),
            'additional_collected':max(0,sample_target-collected_count) if sample_target is not None else None,
            'flagged_usable':groups['suspected_spam'],'usable_in_sample':selected-groups['uncertain']},
        'sample_observation':sample_observation,'next_step':next_step,'support_percent':score,'numerator_positive_low_signal':p,'denominator_joint_eligible':n,
        'excluded_records':selected-n,'exclusions':{'insufficient_content':groups['uncertain'],
            'missing_sentiment_among_usable':sum(r['assessment_group']!='uncertain' and r['sentiment_assessment']['label']=='unassessed' for r in rows)},
        'low_signal_percent':round(100*groups['low_signals']/selected,2) if selected else None,
        'suspicious_percent':round(100*groups['suspected_spam']/selected,2) if selected else None,
        'uncertain_percent':round(100*groups['uncertain']/selected,2) if selected else None,
        'positive_within_low_signal_joint_percent':round(100*p/len(low_joint),2) if low_joint else None,
        'sentiment_available_percent':round(100*(selected-attitudes['unassessed'])/selected,2) if selected else None,
        'sentiment':{'method':'source_rating_or_validated_model','learned_model_reviews':sum(r['sentiment_assessment']['method']=='validated_sentiment_model' for r in rows),'source_rating_reviews':sum(r['sentiment_assessment']['method']=='source_rating_not_NLP' for r in rows),'counts':{k:attitudes[k] for k in ('positive','neutral','negative','unassessed')}},
        'collected_reviews':collected_count,'usable_reviews':sum(usable(r) for r in all_rows),'analyzed_reviews':sum(usable(r) for r in rows),'selected_reviews':selected,
        'total_reported_reviews':total,'reported_total_basis':'collector_observed_source_total' if collected.get('source') in ('lazada_public_reviews_endpoint','shopee_public_reviews_endpoint','public_page_structured_data','selenium_rendered_page') else 'user_declared_total_not_independently_verified','reference_coverage_ratio':approximate,'missing_source_ids':missing,
        'identity_warning':'Thiếu ID nguồn; chưa xác minh được số review/người độc lập, có thể còn chồng lặp giữa các trang.' if missing else None,
        'sampling_method':'first_observed_order_not_random' if collected.get('analysis_mode','first_1000')!='all' else 'all_collected_not_all_source_reviews',
        'confidence':'insufficient' if reasons else 'limited_descriptive_sample',
        'policy':policy,'reasons':reasons,'warning_reasons':warning_reasons,'formula':'P/N × 100; P = ít dấu hiệu và tích cực, N = đủ thông tin cả hai khía cạnh',
        'limitations':['Phân nhóm theo sao không phải phân tích NLP nội dung.',
            'Tổng nguồn có thể gồm lượt chấm sao không có nội dung; độ phủ theo số bản ghi chỉ là tham khảo.',
            'Mẫu thuận tiện có thể thiên lệch; đủ số lượng không bảo đảm đại diện.',
            'Ngưỡng tham khảo chưa được hiệu chuẩn khoa học. Điểm không phải xác suất sản phẩm tốt, hàng thật hoặc chắc chắn hài lòng.']}
