"""Public shop overview from all published products and approved review evidence."""
from collections import defaultdict
from datetime import datetime, timezone
from fastapi import HTTPException
import marketplace_models as m
from services.link_analysis import analyze

WARNING_PERCENT = 20
LOW_RATING_BELOW = 3
MIN_LOW_RATINGS = 5


def assess_shop(db, shop_id):
    shop = db.get(m.MarketShop, shop_id)
    if not shop or shop.status != 'active':
        raise HTTPException(404, 'Không tìm thấy shop đang hoạt động.')
    products = db.query(m.MarketProduct).filter_by(shop_id=shop.id, status='active').order_by(m.MarketProduct.id).all()
    grouped = defaultdict(list)
    if products:
        for row in db.query(m.MarketReview).filter(m.MarketReview.product_id.in_([p.id for p in products]),
                m.MarketReview.source == 'internal_demo', m.MarketReview.status == 'approved'):
            grouped[row.product_id].append(row)
    items = []
    for product in products:
        rows = grouped[product.id]
        data = {'url': 'frd-marketplace://product/' + product.id, 'platform': 'frd_marketplace',
            'source': 'internal_demo', 'data_kind': 'synthetic' if any(r.data_kind == 'synthetic' for r in rows) else 'user_supplied_unverified',
            'product': {'name': product.name}, 'analysis_mode': 'all', 'reported_total': len(rows),
            'reviews': [{'id': r.id, 'source_review_id': r.id, 'text': r.content, 'rating': r.rating,
                'author_id': str(r.user_id) if r.user_id else None, 'language': 'unknown',
                'created_at': r.created_at.isoformat() if r.created_at else None, 'images': [], 'videos': []} for r in rows]}
        # A shop overview does not pretend to have run 25 separate NLP jobs.
        # It uses the same rating/rule criteria over every product's full reviews.
        result = analyze(data, run_nlp=False)
        rating = result['calculation_details']['rating']
        support = result['purchase_support']
        low = rating['count'] >= MIN_LOW_RATINGS and rating['average'] < LOW_RATING_BELOW
        caution = low or support['status'] == 'CAUTION'
        reasons = []
        if low: reasons.append('Sao trung bình dưới 3/5.')
        if support['status'] == 'CAUTION': reasons.append('Đánh giá có nhiều dấu hiệu cần xem kỹ hoặc ít phản hồi tích cực phù hợp.')
        items.append({'id': product.id, 'name': product.name, 'shop_id': shop.id,
            'average_stars': rating['average'], 'rated_reviews': rating['count'], 'reviews': len(rows),
            'flagged_reviews': result['summary']['reviews_with_signals'], 'signal_percentage': result['summary']['signal_percentage'],
            'status': 'LOW_RATED' if low else support['status'], 'needs_review': caution,
            'low_rated': low, 'reasons': reasons})
    total = len(items)
    risky = [item for item in items if item['needs_review']]
    low_rated = [item for item in items if item['low_rated']]
    percent = round(len(risky) * 100 / total, 2) if total else None
    with_reviews = sum(item['reviews'] > 0 for item in items)
    return {'shop': {'id': shop.id, 'name': shop.name}, 'total_products': total,
        'products_with_reviews': with_reviews, 'products_without_reviews': total - with_reviews,
        'risky_products': len(risky), 'risky_percentage': percent,
        'low_rated_products': len(low_rated), 'warning': percent is not None and percent >= WARNING_PERCENT,
        'risky_items': risky, 'low_rated_items': low_rated, 'items': items,
        'basis': 'all_approved_reviews_rules_and_ratings', 'nlp_scope': 'not_run_for_shop_overview',
        'policy': {'warning_at_percent': WARNING_PERCENT, 'low_rating_below': LOW_RATING_BELOW, 'minimum_low_rating_reviews': MIN_LOW_RATINGS},
        'updated_at': datetime.now(timezone.utc).isoformat()}
