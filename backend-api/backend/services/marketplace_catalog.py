"""Authorization and public representations shared by Marketplace routes."""
from fastapi import HTTPException
from sqlalchemy import func
import marketplace_models as m
import models
from extended_models import Profile

ROLE_MAP = {'admin': 'SUPER_ADMIN', 'seller': 'SHOP_OWNER', 'engineer': 'MODERATOR', 'buyer': 'CUSTOMER'}
CATEGORIES = {'Gia dụng', 'Thời trang', 'Làm đẹp', 'Điện lạnh'}


def staff(user):
    return user.role in ('admin', 'engineer')


def require_admin(user):
    if user.role != 'admin':
        raise HTTPException(403, 'Chỉ quản trị viên được thực hiện thao tác này.')


def own_shop(db, shop_id, user):
    shop = db.get(m.MarketShop, shop_id)
    if not shop:
        raise HTTPException(404, 'Không tìm thấy cửa hàng.')
    if user.role != 'admin' and shop.owner_id != user.id:
        raise HTTPException(403, 'Cửa hàng chưa cấp quyền quản lý cho tài khoản này.')
    return shop


def product_access(db, product_id, user):
    product = db.get(m.MarketProduct, product_id)
    if not product:
        raise HTTPException(404, 'Không tìm thấy sản phẩm.')
    own_shop(db, product.shop_id, user)
    return product


def shop_json(row):
    return dict(id=row.id, name=row.name, category=row.category, city=row.city, email=row.email,
                description=row.description, ownerId=str(row.owner_id), status=row.status, data_kind=row.data_kind)


def product_json(row, count=0):
    return dict(id=row.id, shopId=row.shop_id, name=row.name, category=row.category, price=row.price,
                stock=row.stock, sold=row.sold, bestseller=row.bestseller, description=row.description,
                art=row.art, image=row.image, status=row.status, data_kind=row.data_kind, reviewCount=count)


def review_json(row):
    return dict(id=row.id, productId=row.product_id, userId=str(row.user_id) if row.user_id else None,
                author=row.author, content=row.content, rating=row.rating, source=row.source,
                data_kind=row.data_kind, status=row.status, date=row.created_at.date().isoformat())


def user_json(row, profile=None):
    return dict(id=str(row.id), name=profile.display_name if profile and profile.display_name else row.email,
                email=row.email, role=ROLE_MAP.get(row.role, row.role),
                status='active' if row.is_active else 'inactive')


def review_counts(db, approved=False):
    query = db.query(m.MarketReview.product_id, func.count(m.MarketReview.id))
    if approved:
        query = query.filter(m.MarketReview.status == 'approved')
    return dict(query.group_by(m.MarketReview.product_id).all())
