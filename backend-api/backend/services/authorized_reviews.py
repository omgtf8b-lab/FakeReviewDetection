"""Fail-closed extension point. No official API call is made without an approved grant/provider."""
from dataclasses import dataclass
from datetime import datetime,timezone
from typing import Protocol
from services.marketplaces import identify_url,product_identity,CollectionError


@dataclass(frozen=True)
class ReviewGrant:
    owner_user_id:int
    platform:str
    allowed_product_ids:frozenset[str]
    expires_at:datetime
    reviews_read:bool # Internal approval flag; not a claim about any platform scope name.
    shop_id:str|None=None


class AuthorizedProvider(Protocol):
    def fetch_reviews(self,product_id:str,limit:int)->dict: ...


def collect_authorized(url,limit,user_id,grant=None,provider=None):
    platform,canonical=identify_url(url);identity=product_identity(canonical)
    if grant is None or provider is None:
        raise CollectionError('authorization_required','Chưa có kết nối API được cấp quyền; dùng nguồn công khai hoặc Chrome Reader/CSV/JSON.')
    if not 1<=limit<=200:raise ValueError('Review limit must be between 1 and 200')
    if (grant.owner_user_id!=user_id or grant.platform!=platform or not grant.reviews_read or
        grant.expires_at.tzinfo is None or grant.expires_at<=datetime.now(timezone.utc) or
        not identity['product_id'] or identity['product_id'] not in grant.allowed_product_ids or
        (platform=='shopee' and grant.shop_id!=identity['shop_id'])):
        raise CollectionError('authorization_out_of_scope','Quyền hiện tại không cho phép đọc review của sản phẩm này.')
    value=provider.fetch_reviews(identity['product_id'],limit)
    if not isinstance(value,dict) or not isinstance(value.get('reviews'),list) or len(value['reviews'])>limit:
        raise CollectionError('unsupported_response','Provider API trả dữ liệu không đúng hợp đồng.')
    return {'platform':platform,'url':canonical,'source':'authorized_api','reviews':value['reviews'],
        'product':value.get('product',{}),'reported_total':value.get('reported_total'),
        'provider_metadata':value.get('provider_metadata'),
        'collection_status':'reviews_collected' if value['reviews'] else 'no_accessible_reviews',
        'collection_message':'Dữ liệu từ provider API trong phạm vi đã cấp quyền.','limit':limit}


def capabilities():
    return {'authorized_api_status':'not_configured','arbitrary_product_access':False,
        'supported_input_sources':['direct_collection','authorized_api_when_approved','chrome_reader','json','csv'],
        'official_api_references':{
            'shopee':'https://open.shopee.com/documents?module=89&type=1&id=562&version=2',
            'lazada':'https://open.lazada.com/apps/doc/api?path=/review/seller/list',
            'tiktok_shop':'https://partner.tiktokshop.com/docv2/'},
        'note':'Chưa có grant/provider hoạt động. API shop không phải nguồn công khai cho mọi link sản phẩm.'}
