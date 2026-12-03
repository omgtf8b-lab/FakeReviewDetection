"""Auditable counts for product decisions; account IDs never imply real people."""
from collections import Counter
from math import isfinite


def metrics(collected, rows, purchase):
    total = len(rows)
    ratings = [row['rating'] for row in rows if type(row.get('rating')) in (int, float)
               and isfinite(row['rating']) and 1 <= row['rating'] <= 5]
    signal_counts = Counter(code for row in rows for code in {item['code'] for item in row.get('signals', [])})
    flagged = sum(bool(row.get('signals')) for row in rows)
    # Old snapshots used seed-{review_id}; these are not account identifiers.
    def account(row):
        value = row.get('author_id')
        if value is None or str(value).startswith('seed-'):
            return None
        return str(value)
    accounts = Counter(account(row) for row in rows if account(row) is not None)
    flagged_accounts = Counter(account(row) for row in rows if row.get('signals') and account(row) is not None)
    linked = sum(accounts.values())
    percent = round(100 * flagged / total, 2) if total else None
    status_counts = Counter(row.get('model_analysis', {}).get('status', 'not_run') for row in rows)
    return {
        'version': 'review-metrics-v1', 'total_reviews': total,
        'scope': collected.get('internal_review_scope', 'selected_source_records'),
        'rating': {'sum': sum(ratings), 'count': len(ratings),
                   'average': round(sum(ratings)/len(ratings), 2) if ratings else None,
                   'distribution': {str(i): sum(value == i for value in ratings) for i in range(1, 6)},
                   'formula': 'Tổng số sao hợp lệ / số bình luận có sao hợp lệ (1–5).'},
        'abnormal': {'flagged_reviews': flagged, 'total_reviews': total,
                     'percent': percent, 'signal_hits': sum(signal_counts.values()),
                     'by_type': [{'code': code, 'reviews': count, 'percent': round(100*count/total, 2)}
                                 for code, count in signal_counts.most_common()],
                     'formula': 'Số bình luận có ít nhất một dấu hiệu / tổng bình luận được xét × 100.',
                     'warning_at_percent': purchase['policy']['max_suspicious_percent']},
        'accounts': {'unique_ids': len(accounts), 'reviews_with_id': linked, 'missing_id_reviews': total-linked,
                     'repeated_ids': sum(count >= 3 for count in accounts.values()),
                     'basis': ('includes_synthetic_scenario_ids' if any(row.get('author_id_basis') == 'synthetic_scenario' for row in rows)
                               else 'marketplace_user_fk' if collected.get('platform') == 'frd_marketplace' else 'source_author_id_unverified'),
                     'top_repeated': [{'user_id': uid, 'reviews': count, 'flagged_reviews': flagged_accounts[uid]}
                                      for uid, count in accounts.most_common(20) if count >= 3],
                     'note': 'ID nhận diện tài khoản, không xác minh một người độc lập. Thiếu ID không tự coi là bất thường.'},
        'model': {'analyzed_reviews': status_counts['analyzed'], 'statuses': dict(status_counts),
                  'tasks': dict(Counter(row.get('model_analysis', {}).get('task', 'unknown') for row in rows)),
                  'note': 'Chỉ bản ghi có trạng thái analyzed mới được tính là đã chạy AI.'},
        'support': {'positive_low_signal': purchase['numerator_positive_low_signal'],
                    'eligible': purchase['denominator_joint_eligible'], 'score': purchase['score'],
                    'excluded': purchase['excluded_records'], 'formula': 'P / N × 100'},
    }
