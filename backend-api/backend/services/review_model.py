"""Replaceable model boundary. Collection and persistence do not load models."""
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class ReviewInput:
    review_id: str
    text: str
    language: str
    metadata: dict = field(default_factory=dict)


class ReviewModel(Protocol):
    def infer(self, review: ReviewInput) -> dict: ...


class EnglishLegacyModel:
    def infer(self, review):
        from ml.predictor import predictor
        context = {"task": "review_OR_CG", "language": review.language, "score_semantics": None}
        if review.language != 'en' or not predictor.ready:
            return {**context, 'status': 'unsupported_language' if review.language != 'en' else 'model_unavailable',
                    'review_id': review.review_id, 'label': None, 'score': None,
                    'model_version': None, 'evidence': [], 'legacy_prediction': None}
        prediction = predictor.predict(review.text)
        return {**context, 'status': 'analyzed', 'review_id': review.review_id,
                'label': prediction['predicted_label'], 'score': prediction['fake_probability'],
                'score_semantics': 'english_OR_CG_probability_not_fraud',
                'model_version': prediction['model_version'], 'evidence': [],
                'legacy_prediction': prediction}


from services.multilingual_nlp import MultilingualReviewModel

review_model: ReviewModel = MultilingualReviewModel()
