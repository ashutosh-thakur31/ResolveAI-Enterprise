"""
Ticket category classifier.

Uses TF-IDF features + Logistic Regression, trained in-process on the bundled
`training_data.CATEGORY_EXAMPLES` corpus. The model is trained once (a few
milliseconds — the corpus is tiny) and cached as a module-level singleton so
every request reuses it instead of retraining.

Design notes:
- This is intentionally lightweight (no heavyweight transformer downloads),
  per project requirements, while still being a *real* trained classifier
  rather than keyword if/else rules.
- `retrain_from_tickets()` shows how the same pipeline would be refit on
  real historical ticket data once enough resolved tickets exist in the DB,
  which is how this would evolve in production.
"""
from dataclasses import dataclass
from typing import List, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.ml.training_data import CATEGORY_EXAMPLES


@dataclass
class ClassificationResult:
    category: str
    confidence: float
    top_alternatives: List[Tuple[str, float]]


class TicketClassifier:
    def __init__(self):
        self._pipeline: Pipeline | None = None
        self._classes: List[str] = []
        self._fit()

    def _fit(self, extra_texts: List[str] | None = None, extra_labels: List[str] | None = None):
        texts, labels = [], []
        for category, examples in CATEGORY_EXAMPLES.items():
            texts.extend(examples)
            labels.extend([category] * len(examples))

        if extra_texts and extra_labels:
            texts.extend(extra_texts)
            labels.extend(extra_labels)

        pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, stop_words="english")),
            ("clf", LogisticRegression(max_iter=1000, C=5.0)),
        ])
        pipeline.fit(texts, labels)

        self._pipeline = pipeline
        self._classes = list(pipeline.named_steps["clf"].classes_)

    def predict(self, text: str) -> ClassificationResult:
        if not text or not text.strip():
            return ClassificationResult(category="software", confidence=0.0, top_alternatives=[])

        probs = self._pipeline.predict_proba([text])[0]
        ranked = sorted(zip(self._classes, probs), key=lambda x: x[1], reverse=True)
        best_category, best_prob = ranked[0]

        return ClassificationResult(
            category=best_category,
            confidence=round(float(best_prob), 4),
            top_alternatives=[(c, round(float(p), 4)) for c, p in ranked[1:4]],
        )

    def retrain_from_tickets(self, resolved_tickets: List[Tuple[str, str]]):
        """
        resolved_tickets: list of (description_text, confirmed_category) tuples
        pulled from historical resolved tickets. Called periodically (e.g. by
        an admin action or scheduled job) so the classifier improves as real
        ticket volume accumulates.
        """
        if not resolved_tickets:
            return
        texts = [t[0] for t in resolved_tickets]
        labels = [t[1] for t in resolved_tickets]
        self._fit(extra_texts=texts, extra_labels=labels)


# Module-level singleton — trained once when the process starts.
ticket_classifier = TicketClassifier()
