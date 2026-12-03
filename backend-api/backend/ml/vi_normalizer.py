"""Learned Vietnamese lexical rewrite baseline, independent of spam labels.

Model trained on ViLexNorm (Nguyen et al., EACL 2024), CC BY-NC-SA 4.0.
Unknown words are retained; teencode itself is never a spam signal.
"""
import json
import re
import unicodedata
from pathlib import Path


def tokens(text):
    return re.findall(r'\w+|[^\w\s]', unicodedata.normalize('NFC', str(text)).casefold())


class VietnameseNormalizer:
    def __init__(self, path=None, rules=None):
        self.metadata = {}
        if path is not None:
            data = json.loads(Path(path).read_text(encoding='utf-8'))
            self.metadata = data.get('metadata', {})
            rules = data['rules']
        self.rules = {tuple(rule['source']): tuple(rule['target']) for rule in (rules or [])}
        self.protected_tokens = {'a', 'e', 'm', 't', 's', 'b', 'c', 'ad', 'sp'}
        self.commerce_overrides = {('sp',): ('sản', 'phẩm'), ('shop',): ('shop',)}

    def normalize_tokens(self, text, domain='general'):
        original = tokens(text)
        output = []
        index = 0
        while index < len(original):
            for size in (3, 2, 1):
                key = tuple(original[index:index+size])
                if domain == 'commerce' and key in self.commerce_overrides:
                    output.extend(self.commerce_overrides[key])
                    index += size
                    break
                if len(key) == size and not self.protected_tokens.intersection(key) and key in self.rules:
                    output.extend(self.rules[key])
                    index += size
                    break
            else:
                output.append(original[index])
                index += 1
        return output

    def normalize(self, text, language='vi', domain='general'):
        if language != 'vi':
            return str(text)
        output = ' '.join(self.normalize_tokens(text, domain=domain))
        return re.sub(r'\s+([,.!?;:])', r'\1', output)
