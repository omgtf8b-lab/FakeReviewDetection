"""Display-only media identity from observed Shopee resize aliases; never generate fetch URLs."""
import re
from urllib.parse import urlsplit


def display_review_images(urls,platform):
    selected={}
    for value in urls:
        key=value
        if platform=='shopee':
            parsed=urlsplit(value)
            if parsed.hostname and (parsed.hostname=='susercontent.com' or parsed.hostname.endswith('.susercontent.com')):
                key=(parsed.scheme,parsed.netloc,re.sub(r'@resize_w\d+_nl\.webp$','',parsed.path),parsed.query,parsed.fragment)
        prior=selected.get(key)
        if prior is None or '@resize_' in prior and '@resize_' not in value:selected[key]=value
    return list(selected.values())
