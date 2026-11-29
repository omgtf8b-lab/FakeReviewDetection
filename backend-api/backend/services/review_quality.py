"""Conservative extraction-quality checks; never a fraud or authenticity verdict."""
import re
from urllib.parse import urlsplit


def label_only_text(value):
    return bool(re.fullmatch(r'[\w\s/–-]{1,40}:',str(value or '').strip(),re.UNICODE))


def tiny_image_url_hint(value):
    try:path=urlsplit(value).path
    except (ValueError,TypeError):return False
    match=re.search(r'[-_](\d{1,3})[-_](\d{1,3})\.(?:png|gif|webp)$',path,re.I)
    return bool(match and 0<int(match[1])<=32 and 0<int(match[2])<=32)
