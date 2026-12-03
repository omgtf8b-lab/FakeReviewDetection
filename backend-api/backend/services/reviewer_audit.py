"""Read-only review account audit. Synthetic identities never become login accounts."""
import math
import re
import unicodedata
from collections import Counter, defaultdict
from sqlalchemy import func
import marketplace_models as m

SECTORS = ['home', 'fashion', 'beauty', 'cooling']
POOL_SIZE = 28
WARNING_SHOPS = {'home-2', 'fashion-1', 'beauty-3', 'cooling-1', 'home-6'}


def caution_product_count(shop_id):
    if shop_id in WARNING_SHOPS:
        return 7
    sector, number = shop_id.split('-')
    return 1 + (SECTORS.index(sector) + int(number)) % 3


def caution_product(product_id):
    shop_id, number = product_id.rsplit('-p', 1)
    return int(number) > 25 - caution_product_count(shop_id)


def product_slot(product_id):
    match = re.fullmatch(r'(home|fashion|beauty|cooling)-([1-7])-p([1-9]|1\d|2[0-5])', product_id)
    if not match:
        return None
    sector, shop, product = match.groups()
    number = int(shop)
    return (SECTORS.index(sector) * 125 + (number - 1) * 25 if number <= 5
            else 500 + SECTORS.index(sector) * 50 + (number - 6) * 25) + int(product) - 1


def warning_count(product_id, count):
    _, shop, number = product_id.split('-')
    number = int(number[1:])
    percent = 35 + (number + int(shop)) % 6 if caution_product(product_id) else 20 + (number + int(shop)) % 10
    return min(math.floor(count * .4), max(math.ceil(count * .2), math.floor(count * percent / 100 + .5)))


def demo_accounts(db):
    from services.demo_review_fixture import SPAM, fixture
    products = {p.id: p for p in db.query(m.MarketProduct).filter_by(data_kind='synthetic')}
    shops = {s.id: s for s in db.query(m.MarketShop)}
    accounts = {}
    rows = db.query(m.MarketReview).filter(m.MarketReview.data_kind == 'synthetic',
        m.MarketReview.status == 'approved', m.MarketReview.source == 'internal_demo',
        m.MarketReview.user_id.is_(None), m.MarketReview.content.in_(SPAM)).yield_per(2000)
    allocations = Counter()
    for row in rows:
        product = products.get(row.product_id)
        value = fixture(product.id, row.id, row.rating, product.sold * 8 // 10) if product else None
        if not value or value['content'] != row.content or value['scenario'] != 'repeated_advertising':
            continue
        allocations[(product.id, int(value['author_id'].rsplit('-', 1)[1]))] += 1
    for (product_id, number), reviews in allocations.items():
            product = products[product_id]
            item = accounts.setdefault(number, dict(id=f'{number:03}', username=f'user{number:03}',
                identity_key=f'demo-cluster-{number:03}', data_kind='synthetic', status='suspicious',
                reasons=['Nội dung quảng cáo lặp lại ở nhiều sản phẩm trong dữ liệu mẫu'],
                products=[], reviews=0, flagged_reviews=0))
            item['reviews'] += reviews
            item['flagged_reviews'] += reviews
            item['products'].append(dict(id=product_id, name=product.name, shop_id=product.shop_id,
                shop_name=shops[product.shop_id].name, reviews=reviews))
    for item in accounts.values():
        item['shop_count'] = len({p['shop_id'] for p in item['products']})
        item['product_count'] = len(item['products'])
        item['average_stars'] = None
    return sorted(accounts.values(), key=lambda item: item['id'])


def normalized(text):
    return ' '.join(re.findall(r'\w+', unicodedata.normalize('NFKC', text or '').casefold()))


def classify(rows):
    """Cross-shop activity alone is ordinary; combine with repetition or a burst."""
    shops = {row['shop_id'] for row in rows}
    texts = Counter(normalized(row['content']) for row in rows if normalized(row['content']))
    duplicates = {text for text, count in texts.items() if count >= 3}
    by_day = Counter(str(row['date'])[:10] for row in rows if row['date'])
    burst_days = {day for day, count in by_day.items() if count >= 5}
    cross_shop = len(shops) >= 3 and len(rows) >= 5
    reasons = []
    if cross_shop and duplicates:
        reasons.append('Nội dung lặp ít nhất 3 lần và đánh giá tại ít nhất 3 shop')
    if cross_shop and burst_days:
        reasons.append('Ít nhất 5 đánh giá trong một ngày và hoạt động tại ít nhất 3 shop')
    flagged = sum(bool(reasons) and (normalized(row['content']) in duplicates or str(row['date'])[:10] in burst_days) for row in rows)
    return reasons, flagged


def live_accounts(db, user):
    query = db.query(m.MarketReview, m.MarketProduct, m.MarketShop).join(
        m.MarketProduct, m.MarketReview.product_id == m.MarketProduct.id).join(
        m.MarketShop, m.MarketProduct.shop_id == m.MarketShop.id).filter(
        m.MarketReview.user_id.isnot(None), m.MarketReview.data_kind != 'synthetic',
        m.MarketReview.source == 'internal_demo', m.MarketReview.status == 'approved')
    if user.role == 'seller':
        query = query.filter(m.MarketShop.owner_id == user.id)
    grouped = defaultdict(list)
    for review, product, shop in query.order_by(m.MarketReview.created_at.desc(), m.MarketReview.id):
        grouped[review.user_id].append(dict(id=review.id, content=review.content, rating=review.rating,
            date=review.created_at.isoformat() if review.created_at else None,
            product_id=product.id, product_name=product.name, shop_id=shop.id, shop_name=shop.name))
    output = []
    for user_id, rows in grouped.items():
        reasons, flagged = classify(rows)
        products = {}
        for row in rows:
            entry = products.setdefault(row['product_id'], dict(id=row['product_id'], name=row['product_name'],
                shop_id=row['shop_id'], shop_name=row['shop_name'], reviews=0))
            entry['reviews'] += 1
        output.append(dict(id=str(user_id).zfill(3), username=f'user{user_id:03}',
            identity_key=str(user_id), data_kind='user_supplied_unverified',
            status='suspicious' if reasons else 'ordinary', reasons=reasons,
            reviews=len(rows), flagged_reviews=flagged, shop_count=len({r['shop_id'] for r in rows}),
            product_count=len(products), average_stars=round(sum(r['rating'] for r in rows) / len(rows), 2),
            products=list(products.values()), evidence=rows))
    return sorted(output, key=lambda item: (item['status'] != 'suspicious', -item['reviews'], item['id']))
