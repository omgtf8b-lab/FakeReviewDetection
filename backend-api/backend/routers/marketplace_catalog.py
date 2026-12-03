import uuid
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict, field_validator
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from auth import bearer_scheme, get_current_user, hash_password
from database import get_db
from extended_models import Profile
import models
import marketplace_models as m
from services.marketplace_catalog import (
    CATEGORIES, ROLE_MAP, own_shop, product_access, require_admin, staff,
    shop_json, product_json, review_json, user_json, review_counts,
)

router = APIRouter(prefix='/api/marketplace', tags=['Marketplace'])


@router.get('/shops/{shop_id}/assessment')
def shop_assessment(shop_id: str, db: Session=Depends(get_db)):
    from services.shop_review_assessment import assess_shop
    return assess_shop(db, shop_id)


@router.get('/reviewer-audit')
def reviewer_audit(mode: Literal['demo', 'live']='demo', q: str=Query('', max_length=150),
                   suspicious_only: bool=False, account_id: str | None=None,
                   page: int=Query(1, ge=1), page_size: int=Query(28, ge=1, le=100),
                   db: Session=Depends(get_db), user=Depends(get_current_user)):
    if user.role not in ('admin', 'engineer', 'seller'):
        raise HTTPException(403, 'Chỉ tài khoản quản trị được tra cứu người đánh giá.')
    if mode == 'demo' and user.role == 'seller':
        raise HTTPException(403, 'Danh sách demo toàn sàn chỉ dành cho quản trị và kiểm duyệt.')
    from services.reviewer_audit import demo_accounts, live_accounts
    rows = demo_accounts(db) if mode == 'demo' else live_accounts(db, user)
    summary = dict(accounts=len(rows), suspicious=sum(row['status'] == 'suspicious' for row in rows),
                   reviews=sum(row['reviews'] for row in rows))
    if account_id is not None:
        rows = [row for row in rows if row['identity_key'] == account_id]
    needle = q.strip().casefold()
    if needle:
        rows = [row for row in rows if needle in row['id'].casefold() or needle in row['username'].casefold()]
    if suspicious_only:
        rows = [row for row in rows if row['status'] == 'suspicious']
    total = len(rows)
    items = []
    for row in rows[(page-1)*page_size:page*page_size]:
        item = dict(row)
        if account_id is None:
            item.pop('evidence', None)
        items.append(item)
    return dict(items=items, total=total, page=page, page_size=page_size, summary=summary,
                mode=mode, scope='own_shops' if user.role == 'seller' else 'marketplace',
                policy='cross_shop_plus_repetition_or_burst_v1')


def optional_user(credentials=Depends(bearer_scheme), db: Session=Depends(get_db)):
    return get_current_user(credentials, db) if credentials else None


def display_name(db, user):
    profile = db.get(Profile, user.id)
    return profile.display_name if profile and profile.display_name else user.email


class ShopInput(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=160)
    category: str
    city: str = Field(default='', max_length=100)
    email: str = Field(default='', max_length=255)
    description: str = Field(default='', max_length=1000)
    ownerId: int = Field(gt=0)
    status: Literal['active', 'inactive'] = 'active'

    @field_validator('category')
    @classmethod
    def category_valid(cls, value):
        if value not in CATEGORIES:
            raise ValueError('Ngành hàng không hợp lệ.')
        return value


class ProductInput(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=255)
    shopId: str
    category: str
    price: float = Field(ge=0, le=1000000000, allow_inf_nan=False)
    stock: int = Field(default=0, ge=0, le=1000000)
    description: str = Field(default='', max_length=1000)
    art: str = Field(default='appliance', max_length=40)
    image: str = Field(default='', max_length=1500)
    status: Literal['active', 'inactive'] = 'active'

    @field_validator('category')
    @classmethod
    def category_valid(cls, value):
        return ShopInput.category_valid(value)

    @field_validator('image')
    @classmethod
    def image_valid(cls, value):
        if value and not value.startswith('https://'):
            raise ValueError('Ảnh cần URL HTTPS.')
        return value


class ReviewInput(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    productId: str
    content: str = Field(min_length=10, max_length=5000)
    rating: int = Field(ge=1, le=5)


class ModerateInput(BaseModel):
    status: Literal['approved', 'rejected', 'pending']


class UserInput(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=150)
    email: str = Field(min_length=3, max_length=255)
    role: Literal['SUPER_ADMIN', 'SHOP_OWNER', 'MODERATOR', 'CUSTOMER']
    status: Literal['active', 'inactive']
    password: str | None = Field(default=None, min_length=8, max_length=128)

    @field_validator('email')
    @classmethod
    def email_valid(cls, value):
        if '@' not in value or '.' not in value.split('@')[-1]:
            raise ValueError('Email không hợp lệ.')
        return value.lower()


def commit(db):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Dữ liệu đang được sử dụng hoặc bị trùng. Hãy tải lại.')


@router.get('/catalog')
def catalog(management: bool=False, db: Session=Depends(get_db), user=Depends(optional_user)):
    shops = db.query(m.MarketShop)
    products = db.query(m.MarketProduct)
    can_manage = management and user and (staff(user) or user.role == 'seller')
    if not can_manage:
        shops = shops.filter(m.MarketShop.status == 'active')
        products = products.join(m.MarketShop).filter(m.MarketProduct.status == 'active', m.MarketShop.status == 'active')
    elif user.role == 'seller':
        shops = shops.filter(m.MarketShop.owner_id == user.id)
        products = products.join(m.MarketShop).filter(m.MarketShop.owner_id == user.id)
    counts = review_counts(db, approved=not can_manage)
    users = []
    if can_manage and user.role == 'admin':
        profiles = {p.user_id: p for p in db.query(Profile).all()}
        users = [user_json(row, profiles.get(row.id)) for row in db.query(models.User).order_by(models.User.id)]
    elif can_manage and user.role == 'seller':
        users = [user_json(user, db.get(Profile, user.id))]
    shop_rows = shops.order_by(m.MarketShop.category, m.MarketShop.id).all()
    product_rows = products.order_by(m.MarketProduct.id).all()
    return {
        'shops': [shop_json(row) for row in shop_rows],
        'products': [product_json(row, counts.get(row.id, 0)) for row in product_rows],
        'users': users, 'reviews': [],
        'reviewTotal': sum(counts.get(row.id, 0) for row in product_rows),
        'pendingTotal': db.query(func.count(m.MarketReview.id)).filter(m.MarketReview.status == 'pending').scalar() if user and staff(user) else 0,
        'mode': 'api', 'actor': user_json(user, db.get(Profile, user.id)) if user else None,
    }


@router.get('/reviews')
def reviews(product_id: str | None=None, status: str | None=None, q: str='',
            source: str | None=None, data_kind: str | None=None,
            page: int=Query(1, ge=1), page_size: int=Query(20, ge=1, le=200),
            management: bool=False, db: Session=Depends(get_db), user=Depends(optional_user)):
    query = db.query(m.MarketReview).join(m.MarketProduct).join(m.MarketShop)
    manager = management and user and (staff(user) or user.role == 'seller')
    if not manager:
        query = query.filter(m.MarketReview.status == 'approved', m.MarketProduct.status == 'active', m.MarketShop.status == 'active')
    elif user.role == 'seller':
        query = query.filter(m.MarketShop.owner_id == user.id)
    if product_id:
        query = query.filter(m.MarketReview.product_id == product_id)
    if status and manager:
        query = query.filter(m.MarketReview.status == status)
    if source:
        query = query.filter(m.MarketReview.source == source)
    if data_kind:
        query = query.filter(m.MarketReview.data_kind == data_kind)
    if q.strip():
        query = query.filter(or_(m.MarketReview.content.ilike('%' + q.strip() + '%'), m.MarketReview.author.ilike('%' + q.strip() + '%')))
    total = query.count()
    rows = query.order_by(m.MarketReview.created_at.desc(), m.MarketReview.id).offset((page - 1) * page_size).limit(page_size).all()
    return {'items': [review_json(row) for row in rows], 'total': total, 'page': page, 'page_size': page_size}


@router.post('/shops', status_code=201)
def add_shop(body: ShopInput, db: Session=Depends(get_db), user=Depends(get_current_user)):
    require_admin(user)
    owner = db.get(models.User, body.ownerId)
    if not owner or not owner.is_active or owner.role not in ('seller', 'admin'):
        raise HTTPException(422, 'Chủ shop phải là tài khoản người bán hoặc quản trị viên đang hoạt động.')
    values = body.model_dump(exclude={'ownerId'})
    row = m.MarketShop(id=str(uuid.uuid4()), owner_id=body.ownerId, **values)
    db.add(row)
    commit(db)
    return shop_json(row)


@router.put('/shops/{shop_id}')
def edit_shop(shop_id: str, body: ShopInput, db: Session=Depends(get_db), user=Depends(get_current_user)):
    row = own_shop(db, shop_id, user)
    if body.ownerId != row.owner_id:
        require_admin(user)
    owner = db.get(models.User, body.ownerId)
    if not owner or not owner.is_active or owner.role not in ('seller', 'admin'):
        raise HTTPException(422, 'Chủ shop không hợp lệ.')
    for key, value in body.model_dump(exclude={'ownerId'}).items():
        setattr(row, key, value)
    row.owner_id = body.ownerId
    commit(db)
    return shop_json(row)


@router.delete('/shops/{shop_id}')
def delete_shop(shop_id: str, db: Session=Depends(get_db), user=Depends(get_current_user)):
    require_admin(user)
    row = own_shop(db, shop_id, user)
    if db.query(m.MarketProduct.id).filter_by(shop_id=shop_id).first():
        raise HTTPException(409, 'Cửa hàng còn sản phẩm. Hãy tạm ẩn để giữ lịch sử.')
    db.delete(row)
    commit(db)
    return {'message': 'Đã xóa cửa hàng.'}


@router.post('/products', status_code=201)
def add_product(body: ProductInput, db: Session=Depends(get_db), user=Depends(get_current_user)):
    own_shop(db, body.shopId, user)
    values = body.model_dump(exclude={'shopId'})
    row = m.MarketProduct(id=str(uuid.uuid4()), shop_id=body.shopId, **values)
    db.add(row)
    commit(db)
    return product_json(row)


@router.put('/products/{product_id}')
def edit_product(product_id: str, body: ProductInput, db: Session=Depends(get_db), user=Depends(get_current_user)):
    row = product_access(db, product_id, user)
    own_shop(db, body.shopId, user)
    for key, value in body.model_dump(exclude={'shopId'}).items():
        setattr(row, key, value)
    row.shop_id = body.shopId
    commit(db)
    return product_json(row)


@router.delete('/products/{product_id}')
def delete_product(product_id: str, db: Session=Depends(get_db), user=Depends(get_current_user)):
    row = product_access(db, product_id, user)
    if db.query(m.MarketReview.id).filter_by(product_id=product_id).first():
        raise HTTPException(409, 'Sản phẩm còn bình luận. Hãy chuyển sang tạm ẩn.')
    db.delete(row)
    commit(db)
    return {'message': 'Đã xóa sản phẩm.'}


@router.post('/reviews', status_code=201)
def add_review(body: ReviewInput, db: Session=Depends(get_db), user=Depends(get_current_user)):
    product = db.get(m.MarketProduct, body.productId)
    shop = db.get(m.MarketShop, product.shop_id) if product else None
    if not product or product.status != 'active' or not shop or shop.status != 'active':
        raise HTTPException(404, 'Sản phẩm không còn hiển thị.')
    row = m.MarketReview(id=str(uuid.uuid4()), product_id=product.id, user_id=user.id,
        author=display_name(db, user), content=body.content, rating=body.rating,
        source='internal_demo', data_kind='user_supplied_unverified', status='pending',
        created_at=datetime.now(timezone.utc))
    db.add(row)
    commit(db)
    return review_json(row)


@router.patch('/reviews/{review_id}')
def moderate(review_id: str, body: ModerateInput, db: Session=Depends(get_db), user=Depends(get_current_user)):
    if not staff(user):
        raise HTTPException(403, 'Chỉ Admin hoặc Moderator được kiểm duyệt.')
    row = db.get(m.MarketReview, review_id)
    if not row:
        raise HTTPException(404, 'Bình luận không tồn tại.')
    row.status = body.status
    commit(db)
    return review_json(row)


@router.put('/reviews/{review_id}')
def edit_review(review_id: str, body: ReviewInput, db: Session=Depends(get_db), user=Depends(get_current_user)):
    row = db.get(m.MarketReview, review_id)
    if not row:
        raise HTTPException(404, 'Bình luận không tồn tại.')
    if row.user_id != user.id and user.role != 'admin':
        raise HTTPException(403, 'Chỉ tác giả hoặc Admin được sửa bình luận.')
    if row.source != 'internal_demo' or row.product_id != body.productId:
        raise HTTPException(422, 'Không được thay nguồn hoặc sản phẩm của bình luận.')
    row.content, row.rating, row.status = body.content, body.rating, 'pending'
    row.data_kind = 'user_supplied_unverified'
    commit(db)
    return review_json(row)


@router.delete('/reviews/{review_id}')
def delete_review(review_id: str, db: Session=Depends(get_db), user=Depends(get_current_user)):
    row = db.get(m.MarketReview, review_id)
    if not row:
        raise HTTPException(404, 'Bình luận không tồn tại.')
    if row.user_id != user.id and user.role != 'admin':
        raise HTTPException(403, 'Chỉ tác giả hoặc Admin được xóa.')
    # Retain the original row and analysis references.
    row.status = 'rejected'
    commit(db)
    return {'message': 'Đã ẩn bình luận.'}


@router.post('/users', status_code=201)
def add_user(body: UserInput, db: Session=Depends(get_db), user=Depends(get_current_user)):
    require_admin(user)
    if not body.password:
        raise HTTPException(422, 'Cần mật khẩu từ 8 ký tự cho tài khoản mới.')
    row = models.User(email=body.email, password_hash=hash_password(body.password),
        role={value: key for key, value in ROLE_MAP.items()}[body.role], is_active=body.status == 'active')
    db.add(row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Email đã được sử dụng.')
    profile = Profile(user_id=row.id, display_name=body.name)
    db.add(profile)
    commit(db)
    return user_json(row, profile)


@router.put('/users/{user_id}')
def edit_user(user_id: int, body: UserInput, db: Session=Depends(get_db), user=Depends(get_current_user)):
    require_admin(user)
    row = db.query(models.User).filter_by(id=user_id).with_for_update().first()
    if not row:
        raise HTTPException(404, 'Tài khoản không tồn tại.')
    if row.id == user.id and (body.role != 'SUPER_ADMIN' or body.status != 'active'):
        raise HTTPException(409, 'Không thể tự hạ quyền hoặc khóa phiên quản trị hiện tại.')
    if db.query(m.MarketShop.id).filter_by(owner_id=row.id).first() and (body.role not in ('SHOP_OWNER', 'SUPER_ADMIN') or body.status != 'active'):
        raise HTTPException(409, 'Hãy chuyển quyền sở hữu shop trước.')
    row.email, row.role, row.is_active = body.email, {value: key for key, value in ROLE_MAP.items()}[body.role], body.status == 'active'
    profile = db.get(Profile, row.id)
    if not profile:
        profile = Profile(user_id=row.id)
        db.add(profile)
    profile.display_name = body.name
    if body.password:
        row.password_hash = hash_password(body.password)
        profile.token_version = (profile.token_version or 0) + 1
    commit(db)
    return user_json(row, profile)


@router.delete('/users/{user_id}')
def deactivate_user(user_id: int, db: Session=Depends(get_db), user=Depends(get_current_user)):
    require_admin(user)
    if user_id == user.id:
        raise HTTPException(409, 'Không thể khóa tài khoản đang dùng.')
    row = db.get(models.User, user_id)
    if not row:
        raise HTTPException(404, 'Tài khoản không tồn tại.')
    if db.query(m.MarketShop.id).filter_by(owner_id=user_id).first():
        raise HTTPException(409, 'Hãy chuyển shop sang tài khoản khác trước.')
    row.is_active = False
    commit(db)
    return {'message': 'Đã khóa tài khoản và giữ lịch sử.'}
