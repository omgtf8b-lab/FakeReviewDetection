"""Analyze stored Marketplace reviews through the shared snapshot/job pipeline."""
import json
import re
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from auth import get_current_user
from database import get_db
import extended_models as ex
import marketplace_models as m
from routers.product_links import PurchasePolicy, output, run_job, expire_stalled
from services.review_repository import save_collection

router = APIRouter(prefix='/api/marketplace', tags=['Marketplace'])


class InternalAnalysis(BaseModel):
    model_config = ConfigDict(extra='forbid')
    product_id: str = Field(pattern=r'^[A-Za-z0-9_-]{1,100}$')
    analysis_mode: Literal['first_1000', 'all'] = 'all'
    data_kind: Literal['all', 'synthetic', 'user_supplied_unverified'] = 'all'


def review_author(row, original_total=None):
    """Real account FK wins. Generated demo identities never become login accounts."""
    if row.user_id:
        return {'author_id': str(row.user_id), 'author_id_basis': 'marketplace_user_fk'}
    from services.reviewer_audit import product_slot
    match = re.fullmatch(re.escape(row.product_id) + r'-r([1-9]\d*)', row.id)
    if (row.data_kind == 'synthetic' and row.source == 'internal_demo'
            and product_slot(row.product_id) is not None and match):
        if original_total:
            from services.demo_review_fixture import fixture
            value = fixture(row.product_id, row.id, row.rating, original_total)
            if value and value['content'] == row.content:
                return {'author_id': value['author_id'], 'author_id_basis': 'synthetic_scenario',
                        'original_user_id': None, 'fixture_version': value['version']}
        return {'author_id': f'demo-{row.product_id}-user-{int(match[1]):04}',
                'author_id_basis': 'synthetic_scenario', 'original_user_id': None}
    return {'author_id': None, 'author_id_basis': 'not_linked_to_account'}


@router.post('/analyses', status_code=202)
def submit(body: InternalAnalysis, tasks: BackgroundTasks,
           db: Session = Depends(get_db), user=Depends(get_current_user)):
    product = db.get(m.MarketProduct, body.product_id)
    shop = db.get(m.MarketShop, product.shop_id) if product else None
    if not product or not shop:
        raise HTTPException(404, 'Sản phẩm không tồn tại.')
    if (product.status != 'active' or shop.status != 'active') and user.role not in ('admin', 'engineer') and shop.owner_id != user.id:
        raise HTTPException(403, 'Sản phẩm chưa được công bố.')
    expire_stalled(db, user.id)
    pending = db.query(ex.ProductLinkAnalysis).filter(
        ex.ProductLinkAnalysis.user_id == user.id,
        ex.ProductLinkAnalysis.status.in_(['queued', 'running']),
    ).count()
    if pending >= 3:
        raise HTTPException(429, 'Đã có ba tác vụ đang chờ. Hãy chờ kết quả.')
    query = db.query(m.MarketReview).filter_by(
        product_id=product.id, status='approved', source='internal_demo')
    if body.data_kind != 'all':
        query = query.filter(m.MarketReview.data_kind == body.data_kind)
    total = query.count()
    if not total:
        raise HTTPException(422, 'Không có bình luận đã duyệt cho nguồn được chọn.')
    if total > 20000:
        raise HTTPException(422, 'Mỗi lần hỗ trợ tối đa 20.000 bình luận. Cần chia batch để tiếp tục.')
    rows = query.order_by(m.MarketReview.created_at, m.MarketReview.id).all()
    synthetic_count = sum(row.data_kind == 'synthetic' for row in rows)
    url = 'frd-marketplace://product/' + product.id
    collection = {
        'url': url, 'platform': 'frd_marketplace', 'source': 'internal_demo',
        'data_kind': 'synthetic' if synthetic_count else 'user_supplied_unverified',
        'data_composition': {'synthetic': synthetic_count, 'user_supplied_unverified': len(rows)-synthetic_count},
        'internal_shop_id': product.shop_id,
        'product': {'name': product.name}, 'analysis_mode': 'all',
        'internal_review_scope': 'all_approved_at_snapshot' if body.data_kind == 'all' else 'all_approved_in_selected_source',
        'reported_total': len(rows), 'collection_status': 'imported',
        'captured_at': datetime.now(timezone.utc).isoformat(),
        'purchase_policy': PurchasePolicy().model_dump(), 'reference_threshold': 50,
        'reviews': [{
            'id': row.id, 'source_review_id': row.id, 'text': row.content,
            'rating': row.rating, **review_author(row, product.sold * 8 // 10),
            'data_kind': row.data_kind,
            'created_at': row.created_at.isoformat(), 'language': 'unknown', 'images': [], 'videos': [],
        } for row in rows],
    }
    try:
        snapshot = save_collection(db, user.id, collection)
        job = ex.ProductLinkAnalysis(user_id=user.id, url=url, platform='frd_marketplace',
            status='queued', result=json.dumps({
                '_job_checkpoint': True, 'snapshot_id': snapshot.id,
                'stage': 'source_saved', 'stored_review_count': len(rows),
            }))
        db.add(job)
        db.commit()
        db.refresh(job)
    except Exception:
        db.rollback()
        raise
    tasks.add_task(run_job, job.id, None, snapshot_id=snapshot.id)
    return output(job)
