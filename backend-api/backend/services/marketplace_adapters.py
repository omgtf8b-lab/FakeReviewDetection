"""Adapter registry shared by collection strategies; adapters never bypass access controls."""
from dataclasses import dataclass
from typing import Callable
from services.marketplaces import collect, identify_url


@dataclass(frozen=True)
class MarketplaceAdapter:
    platform: str
    collect_public: Callable


ADAPTERS = {platform: MarketplaceAdapter(platform, collect)
            for platform in ('shopee', 'lazada', 'tiktok_shop')}


def collect_public(url, limit=1000,on_batch=None):
    platform, canonical = identify_url(url)
    if not 1 <= limit <= 20000:
        raise ValueError('Review limit must be between 1 and 20000')
    return ADAPTERS[platform].collect_public(canonical,limit,on_batch=on_batch) if on_batch else ADAPTERS[platform].collect_public(canonical,limit)
