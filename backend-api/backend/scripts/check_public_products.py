"""Explicit public HTTP trial. Never authenticates, retries CAPTCHA, or accesses a database."""
import json
from datetime import datetime, timezone
from pathlib import Path
import argparse
from services.marketplace_adapters import collect_public
from services.review_identity import prepare_collection

URLS = [
    'https://shopee.vn/product/1556630007/51200696506',
    'https://shop.tiktok.com/vn/pdp/ao-so-mi-o-dai-tay-form-rong-vai-lua-han-chong-nhan-unisex/1730096415976294875',
    'https://www.lazada.vn/products/pdp-i13326005147-s116386241186.html',
]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args=parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report=[]
    for index,url in enumerate(URLS):
        data=prepare_collection(collect_public(url, 10))
        # Evidence may contain public pseudonymous author IDs; keep local, never commit.
        (args.output/f'source-{index}.json').write_text(json.dumps(data, ensure_ascii=False, indent=2),encoding='utf-8')
        report.append({'platform':data['platform'],'url':url,'status':data['collection_status'],
                       'actual_reviews':len(data['reviews']),
                       'source_ids':sum(bool(r['source_review_id']) for r in data['reviews']),
                       'author_ids':sum(bool(r.get('author_id')) for r in data['reviews']),
                       'ratings':sum(r.get('rating') is not None for r in data['reviews']),
                       'dates':sum(bool(r.get('created_at')) for r in data['reviews']),
                       'pages_checked':data.get('pages_checked'),
                       'method':data['source'],'captured_at':data['captured_at']})
    summary={'at':datetime.now(timezone.utc).isoformat(),'real_public_trial':True,
             'authentication_used':False,'production_accessed':False,'results':report}
    (args.output/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=True,indent=2))


if __name__=='__main__':main()
