"""SentencePiece token IDs compatible with XLM-RoBERTa 4.x checkpoints.

Avoid automatic slow-to-native conversion changing segmentation in newer
Transformers releases. Fairseq special IDs and +1 SentencePiece offset follow
the original XLMRobertaTokenizer, not a newly trained vocabulary.
"""
class SentencePieceReviewTokenizer:
    def __init__(self, path):
        import sentencepiece
        self.sp = sentencepiece.SentencePieceProcessor(model_file=str(path))
        self.special = {'<s>': 0, '<pad>': 1, '</s>': 2, '<unk>': 3, '<mask>': len(self.sp) + 1}

    def encode(self, text, max_length=256):
        import re
        values = []
        for part in re.split(r'(<s>|</s>|<pad>|<unk>|<mask>)', text):
            if part in self.special:
                values.append(self.special[part])
            elif part:
                values.extend(3 if token == 0 else token + 1 for token in self.sp.encode(part, out_type=int))
        return [0] + values[:max_length - 2] + [2]

    def __call__(self, texts, padding=True, truncation=True, max_length=256, return_tensors='pt'):
        import torch
        rows = [self.encode(text, max_length) for text in texts]
        size = max(map(len, rows), default=0)
        return {'input_ids': torch.tensor([row + [1] * (size - len(row)) for row in rows], dtype=torch.long),
                'attention_mask': torch.tensor([[1] * len(row) + [0] * (size - len(row)) for row in rows], dtype=torch.long)}
