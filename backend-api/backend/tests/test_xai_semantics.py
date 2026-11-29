"""XAI semantics regression; lightweight models below are SYNTHETIC test doubles."""
from types import SimpleNamespace
import sys
import pytest
from fastapi import HTTPException
from ml.predictor import ReviewPredictor


def instance(classes=('0','1')):
    value=ReviewPredictor.__new__(ReviewPredictor)
    value.model=SimpleNamespace(classes_=classes,predict_proba=lambda rows:None)
    value.metadata={};value.error=None
    value.predict=lambda content:{'legacy_output':'SYNTHETIC'}
    return value


def test_lime_declares_or_cg_task_and_original_target_class(monkeypatch):
    class Explainer:
        def __init__(self,**kwargs):pass
        def explain_instance(self,*args,**kwargs):
            return SimpleNamespace(score=.9,as_list=lambda **kwargs:[('SYNTHETIC',.2)])
    monkeypatch.setitem(sys.modules,'lime.lime_text',SimpleNamespace(LimeTextExplainer=Explainer))
    result=instance().explain('The product worked for my use and this test is synthetic.',samples=20)
    assert result['task']=='review_OR_CG' and result['target']=='CG'
    assert result['artifact_target_class']=='1'
    assert 'không phải kết luận spam' in result['target_label']
    assert result['samples']==20


def test_vietnamese_does_not_receive_english_lime_explanation():
    with pytest.raises(HTTPException) as error:instance().explain('Sản phẩm đẹp và thoáng khí')
    assert error.value.status_code==422


def test_missing_model_is_unavailable_not_a_fabricated_explanation():
    value=instance();value.model=None
    with pytest.raises(HTTPException) as error:value.explain('The product was useful.')
    assert error.value.status_code==503


def test_unknown_target_label_is_explicitly_rejected():
    with pytest.raises(HTTPException) as error:instance(('alpha','beta')).explain('The product was useful.')
    assert error.value.status_code==409