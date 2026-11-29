"""Resolve internal product identities without relaxing external collector URL rules."""
import re
from urllib.parse import urlsplit
from services.marketplaces import product_identity

INTERNAL_PLATFORM = 'frd_marketplace'


def collection_identity(data):
    if data.get('platform') != INTERNAL_PLATFORM:
        return product_identity(data['url'])
    parsed = urlsplit(data['url'])
    product_id = parsed.path.removeprefix('/')
    if (parsed.scheme != 'frd-marketplace' or parsed.netloc != 'product'
            or parsed.query or parsed.fragment
            or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}', product_id)
            or data.get('source') != 'internal_demo'
            or data.get('data_kind') not in ('synthetic', 'user_supplied_unverified')):
        raise ValueError('Invalid internal collection identity or provenance')
    return {'platform': INTERNAL_PLATFORM, 'product_id': product_id,
            'shop_id': data.get('internal_shop_id')}
