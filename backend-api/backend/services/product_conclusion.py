"""Explain an existing purchase-support decision without claiming product quality."""
from collections import Counter
from math import isfinite
from services.purchase_support import sentiment


TITLES = {
    'CONSIDER': 'Đáng mua theo tiêu chí đánh giá',
    'REVIEW_MORE': 'Cần xem thêm trước khi mua',
    'CAUTION': 'Nên thận trọng khi mua',
    'INSUFFICIENT_EVIDENCE': 'Chưa đủ căn cứ khuyến nghị mua',
}


def product_conclusion(support, rows):
    status = support['status']
    n = support['denominator_joint_eligible']
    p = support['numerator_positive_low_signal']
    score = support['score']
    ratings = [row['rating'] for row in rows if type(row.get('rating')) in (int, float)
               and isfinite(row['rating']) and 1 <= row['rating'] <= 5]
    signals = Counter(code for row in rows for code in {signal['code'] for signal in row.get('signals', [])})
    messages = {signal['code']: signal['message'] for row in rows for signal in row.get('signals', [])}
    favorable, critical = [], []
    seen = set()
    for row in rows:
        text = str(row.get('text') or '').strip()
        key = ' '.join(text.casefold().split())
        if not text or key in seen:
            continue
        seen.add(key)
        attitude = row.get('sentiment_assessment') or sentiment(row)
        evidence = {'review_id': row.get('source_review_id') or row.get('id'),
                    'quote': text[:240], 'rating': row.get('rating'),
                    'has_signals': bool(row.get('signals'))}
        if attitude['label'] == 'positive' and row.get('assessment_group') == 'low_signals' and len(favorable) < 3:
            favorable.append(evidence)
        elif attitude['label'] == 'negative' and len(critical) < 3:
            critical.append(evidence)
    basis = [f'Đã chọn {support["selected_reviews"]} bình luận; {n} bình luận đủ thông tin cho phép tính hỗ trợ mua.']
    if score is not None:
        basis.append(f'{p}/{n} bình luận đủ thông tin vừa tích cực vừa ít dấu hiệu bất thường: {score}/100 điểm hỗ trợ mua.')
        policy = support['policy']
        basis.append(f'Ngưỡng tham khảo: cân nhắc từ {policy["consider_score"]}/100; thận trọng dưới {policy["caution_below"]}/100.')
    basis.extend(reason['message'] for reason in support.get('warning_reasons', []))
    if score is None:
        basis.extend(reason['message'] for reason in support['reasons'])
    if ratings:
        basis.append(f'Điểm sao trung bình của {len(ratings)} bình luận có sao trong mẫu: {sum(ratings)/len(ratings):.2f}/5. Sao cao riêng lẻ chưa đủ để khuyến nghị mua.')
    summaries = {
        'CONSIDER': 'Mẫu đánh giá đáp ứng điều kiện tham khảo và có đủ phản hồi tích cực ít dấu hiệu bất thường. Có thể đưa sản phẩm vào danh sách cân nhắc, sau khi đối chiếu giá và nhu cầu.',
        'REVIEW_MORE': 'Mức ủng hộ trong mẫu nằm giữa hai ngưỡng tham khảo. Nên xem kỹ phản hồi thấp sao và so sánh sản phẩm cùng phân khúc trước khi quyết định.',
        'CAUTION': 'Mẫu đánh giá có ít phản hồi vừa tích cực vừa ít dấu hiệu bất thường. Chưa nên quyết định mua chỉ từ số sao hoặc lượt bán; điều này chưa chứng minh sản phẩm kém chất lượng.',
        'INSUFFICIENT_EVIDENCE': 'Mẫu hiện tại chưa đáp ứng điều kiện đưa ra khuyến nghị. Cần bổ sung dữ liệu trước khi đánh giá sản phẩm có đáng cân nhắc mua hay không.',
    }
    if status == 'CAUTION' and support.get('warning_reasons'):
        summaries[status] = 'Tỷ lệ bình luận có dấu hiệu đạt ngưỡng cảnh báo. Cần xem kỹ các phản hồi và bằng chứng trước khi mua, kể cả khi điểm sao hoặc điểm hỗ trợ cao.'
    return {
        'version': 'product-conclusion-v1', 'status': status, 'title': TITLES[status],
        'summary': summaries[status], 'data_kind': support['data_kind'],
        'basis': basis, 'average_rating': round(sum(ratings)/len(ratings), 2) if ratings else None,
        'favorable_evidence': favorable, 'critical_evidence': critical,
        'risk_factors': [{'code': code, 'count': count, 'message': messages[code]}
                         for code, count in signals.most_common(4)],
        'next_steps': ['Đọc phản hồi 1–2 sao và xem ảnh sử dụng thực tế.',
                       'So sánh giá, thông số, bảo hành và chính sách đổi trả trước khi mua.'],
        'scope_note': 'Kết luận hỗ trợ mua dựa trên mẫu bình luận; chưa kiểm chứng chất lượng, giá trị so với giá bán hoặc độ phù hợp cá nhân.',
    }
