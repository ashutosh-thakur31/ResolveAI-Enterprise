"""
Core AI ticket-analysis engine.

Combines:
1. TF-IDF + Logistic Regression category classification (app.ml.classifier)
2. A rule-weighted urgency/priority score (category severity + keyword signals + confidence)
3. TF-IDF cosine similarity search against recent tickets, used both to surface
   "similar previous tickets" and to flag likely duplicates.

All of this is genuine, computed AI/NLP logic — no hardcoded ticket-by-ticket
outcomes — while remaining lightweight enough to run on a laptop with no GPU
and no large model downloads.
"""
from dataclasses import dataclass, field
from typing import List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ml.classifier import ticket_classifier
from app.ml.training_data import URGENCY_KEYWORDS
from app.models.enums import TicketCategory, TicketPriority

# Baseline severity weight per category (0-1). Security/server/network issues
# tend to affect more people / be more business-critical than e.g. printers.
CATEGORY_SEVERITY_WEIGHT = {
    "security": 0.95,
    "server": 0.85,
    "network": 0.8,
    "database": 0.8,
    "cloud": 0.65,
    "email": 0.55,
    "software": 0.5,
    "hardware": 0.45,
    "printer": 0.25,
}

# Baseline estimated resolution hours per category (used as a starting point,
# adjusted by priority below).
CATEGORY_BASE_RESOLUTION_HOURS = {
    "security": 3,
    "server": 4,
    "network": 3,
    "database": 5,
    "cloud": 4,
    "email": 2,
    "software": 3,
    "hardware": 4,
    "printer": 1.5,
}

PRIORITY_RESOLUTION_MULTIPLIER = {
    TicketPriority.CRITICAL: 0.4,
    TicketPriority.HIGH: 0.7,
    TicketPriority.MEDIUM: 1.0,
    TicketPriority.LOW: 1.5,
}

DUPLICATE_SIMILARITY_THRESHOLD = 0.72
SIMILAR_TICKET_THRESHOLD = 0.35


@dataclass
class SimilarTicket:
    ticket_id: int
    similarity: float


@dataclass
class AnalysisResult:
    category: TicketCategory
    priority: TicketPriority
    confidence_score: float
    urgency_score: float
    estimated_resolution_hours: float
    similar_tickets: List[SimilarTicket] = field(default_factory=list)
    is_possible_duplicate: bool = False
    duplicate_ticket_id: Optional[int] = None


def _urgency_keyword_score(text: str) -> float:
    text_lower = text.lower()
    score = 0.0
    for kw in URGENCY_KEYWORDS["high"]:
        if kw in text_lower:
            score += 0.15
    for kw in URGENCY_KEYWORDS["medium"]:
        if kw in text_lower:
            score += 0.05
    return min(score, 1.0)


def _priority_from_scores(severity_weight: float, keyword_score: float, confidence: float) -> TicketPriority:
    # Weighted composite urgency score (0-1)
    composite = (severity_weight * 0.45) + (keyword_score * 0.4) + (confidence * 0.15)

    if composite >= 0.75:
        return TicketPriority.CRITICAL
    if composite >= 0.55:
        return TicketPriority.HIGH
    if composite >= 0.3:
        return TicketPriority.MEDIUM
    return TicketPriority.LOW


def find_similar_tickets(
    text: str,
    corpus: List[tuple],  # list of (ticket_id, description_text)
    top_k: int = 5,
) -> List[SimilarTicket]:
    """
    corpus should be recent/relevant tickets (e.g. same category, last N months)
    pulled by the caller from the DB — kept DB-agnostic here for testability.
    """
    if not corpus:
        return []

    ids = [c[0] for c in corpus]
    texts = [c[1] for c in corpus] + [text]

    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    try:
        matrix = vectorizer.fit_transform(texts)
    except ValueError:
        # empty vocabulary (e.g. all-stopword input) — nothing meaningful to compare
        return []

    query_vec = matrix[-1]
    corpus_vecs = matrix[:-1]
    sims = cosine_similarity(query_vec, corpus_vecs)[0]

    ranked = sorted(zip(ids, sims), key=lambda x: x[1], reverse=True)
    results = [
        SimilarTicket(ticket_id=tid, similarity=round(float(sim), 4))
        for tid, sim in ranked
        if sim >= SIMILAR_TICKET_THRESHOLD
    ][:top_k]
    return results


def analyze_ticket(
    issue_title: str,
    description: str,
    recent_tickets_corpus: Optional[List[tuple]] = None,
) -> AnalysisResult:
    """
    Full AI pipeline run when a ticket is created:
      1. classify category
      2. score urgency from keywords
      3. derive priority
      4. estimate resolution time
      5. find similar tickets / possible duplicate
    """
    full_text = f"{issue_title}. {description}"

    classification = ticket_classifier.predict(full_text)
    category = TicketCategory(classification.category)

    severity_weight = CATEGORY_SEVERITY_WEIGHT.get(category.value, 0.5)
    keyword_score = _urgency_keyword_score(full_text)
    priority = _priority_from_scores(severity_weight, keyword_score, classification.confidence)

    urgency_score = round((severity_weight * 0.5) + (keyword_score * 0.5), 4)

    base_hours = CATEGORY_BASE_RESOLUTION_HOURS.get(category.value, 4)
    estimated_hours = round(base_hours * PRIORITY_RESOLUTION_MULTIPLIER[priority], 2)

    similar = find_similar_tickets(full_text, recent_tickets_corpus or [])
    is_duplicate = bool(similar) and similar[0].similarity >= DUPLICATE_SIMILARITY_THRESHOLD

    return AnalysisResult(
        category=category,
        priority=priority,
        confidence_score=classification.confidence,
        urgency_score=urgency_score,
        estimated_resolution_hours=estimated_hours,
        similar_tickets=similar,
        is_possible_duplicate=is_duplicate,
        duplicate_ticket_id=similar[0].ticket_id if is_duplicate else None,
    )
