"""Local inference with pinned, reviewed weights; never execute remote model code."""
import logging
import os
import re
import threading
from collections import OrderedDict
from pathlib import Path

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
REVISION = 'fe092af8120ce1070a4730cd05a1e4f4f3f5af75'
SOURCE = 'https://huggingface.co/visolex/visobert-spam-binary'


class MultilingualReviewModel:
    def __init__(self):
        self.lock = threading.RLock()
        self.cache = OrderedDict()
        self.model = self.tokenizer = self.normalizer = None

    def _load_vi(self):
        if self.model is not None:
            return
        import torch
        from torch import nn
        from transformers import XLMRobertaConfig, XLMRobertaModel
        from ml.vi_tokenizer import SentencePieceReviewTokenizer
        from safetensors.torch import load_file
        folder = Path(os.environ.get('VI_SPAM_MODEL_PATH', ROOT / 'ml/models/vi_spam'))
        config = XLMRobertaConfig.from_pretrained(str(folder), local_files_only=True)
        if config.id2label != {0: 'Non-spam', 1: 'Spam'}:
            raise ValueError('Unexpected Vietnamese model labels')

        class SpamClassifier(nn.Module):
            def __init__(self):
                super().__init__()
                self.encoder = XLMRobertaModel(config)
                self.classifier = nn.Linear(config.hidden_size, 2)
                self.dropout = nn.Dropout(0.1)

            def forward(self, **inputs):
                return self.classifier(self.dropout(self.encoder(**inputs).last_hidden_state[:, 0]))

        # The published checkpoint uses encoder.* + a linear classifier, NOT the
        # standard HF sequence-classification head. Strict loading prevents a
        # silently randomized head, despite the generic example on its model card.
        candidate = SpamClassifier()
        candidate.load_state_dict(load_file(str(folder / 'model.safetensors')), strict=True)
        candidate.eval()
        tokenizer = SentencePieceReviewTokenizer(folder / 'sentencepiece.bpe.model')
        torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))
        self.model, self.tokenizer = candidate, tokenizer

    @staticmethod
    def language(review):
        if review.language in ('vi', 'en'):
            return review.language
        if re.search(r'[à-ỹđ]', review.text.lower()):
            return 'vi'
        words = set(re.findall(r'\w+', review.text.casefold()))
        if len(words & {'sp', 'ko', 'khong', 'hang', 'giao', 'tot', 'minh', 'dc', 'duoc', 'nay'}) >= 2:
            return 'vi'
        return 'unknown'

    def _normalization(self, text):
        path = Path(os.environ.get('VI_NORMALIZER_PATH', ROOT / 'ml/models/vi_normalizer.json'))
        if not path.is_file():
            return None
        if self.normalizer is None:
            from ml.vi_normalizer import VietnameseNormalizer
            self.normalizer = VietnameseNormalizer(path=path)
        normalized = self.normalizer.normalize(text, language='vi', domain='commerce')
        return {'text': normalized, 'changed': normalized != text,
                'method': 'ViLexNorm-learned-rewrites-commerce-overrides',
                'used_for_classification': False,
                'note': 'Giữ nguyên văn bản gốc khi chấm spam theo model công bố; bản chuẩn hóa chỉ hỗ trợ đọc teencode.'}

    def infer(self, review):
        return self.infer_batch([review])[0]

    def infer_batch(self, reviews):
        from services.review_model import EnglishLegacyModel
        output = [None] * len(reviews)
        groups = {}
        with self.lock:
            for index, review in enumerate(reviews):
                language = self.language(review)
                if language == 'en':
                    try:
                        output[index] = EnglishLegacyModel().infer(review)
                    except Exception:
                        log.exception('English NLP inference failed')
                        output[index] = self._unavailable(review, language)
                elif language == 'vi':
                    groups.setdefault(review.text, []).append(index)
                else:
                    output[index] = {**self._unavailable(review, language), 'status': 'unsupported_language'}
            pending = [text for text in groups if text not in self.cache]
            if pending:
                try:
                    self._load_vi()
                    import torch
                    for start in range(0, len(pending), 16):
                        texts = pending[start:start + 16]
                        inputs = self.tokenizer(texts, padding=True, truncation=True, max_length=256, return_tensors='pt')
                        with torch.inference_mode():
                            probs = torch.softmax(self.model(**inputs), dim=-1)[:, 1].tolist()
                        for text, score in zip(texts, probs):
                            self.cache[text] = {'status': 'analyzed', 'task': 'review_spam', 'language': 'vi',
                                'label': 'spam' if score >= .5 else 'non_spam', 'score': round(score, 6),
                                'score_semantics': 'vietnamese_model_spam_probability_not_verified_fraud',
                                'model_name': 'visolex/visobert-spam-binary', 'model_version': REVISION,
                                'source': SOURCE, 'input_variant': 'original_text', 'max_tokens': 256,
                                'tokenizer_version': 'xlmr-sentencepiece-legacy-v1',
                                'normalization': self._normalization(text), 'evidence': [], 'legacy_prediction': None}
                except Exception:
                    log.exception('Vietnamese NLP inference failed; returning no score')
            for text, indices in groups.items():
                for index in indices:
                    review = reviews[index]
                    value = self.cache.get(text)
                    output[index] = {**value, 'review_id': review.review_id} if value else self._unavailable(review, 'vi')
            # Bound memory after assembling all results, including repeated texts.
            while len(self.cache) > 8192:
                self.cache.popitem(last=False)
        return output

    @staticmethod
    def _unavailable(review, language):
        return {'status': 'model_unavailable', 'task': 'review_spam' if language == 'vi' else 'review_OR_CG',
                'language': language, 'review_id': review.review_id, 'score': None, 'label': None,
                'score_semantics': None, 'model_version': None, 'evidence': [], 'legacy_prediction': None}
