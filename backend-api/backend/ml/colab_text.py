"""Deterministic cleaning for the new local English run; no invented teencode map."""
import re
import unicodedata


def clean_text(text):
    if not isinstance(text, str):
        return ''
    text = unicodedata.normalize('NFC', text).lower()
    text = re.sub(r'[^a-zA-Zàáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệđìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ0-9\s]', ' ', text)
    return re.sub(r'\s+', ' ', text).strip()


def clean_batch(texts):
    return [clean_text(text) for text in texts]
