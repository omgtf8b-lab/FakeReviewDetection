import os
from pathlib import Path
import pytest
from ml.vi_tokenizer import SentencePieceReviewTokenizer


def test_checkpoint_sentencepiece_ids_match_original_xlmr_alignment():
    folder=Path(os.environ.get('VI_SPAM_MODEL_PATH',Path(__file__).resolve().parents[1]/'ml/models/vi_spam'))
    if not (folder/'sentencepiece.bpe.model').is_file():pytest.skip('Pinned tokenizer artifact is required')
    tokenizer=SentencePieceReviewTokenizer(folder/'sentencepiece.bpe.model')
    assert tokenizer.encode('sản phẩm rất tốt') == [0,389,315,180,279,2]
    batch=tokenizer(['sản phẩm rất tốt','tốt'])
    assert batch['input_ids'][1].tolist() == [0,279,2,1,1,1]
    assert batch['attention_mask'][1].tolist() == [1,1,1,0,0,0]
    ids=tokenizer.encode('sản phẩm '*500)
    assert len(ids)==256 and ids[0]==0 and ids[-1]==2
