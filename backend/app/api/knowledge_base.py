"""
AI chatbot + knowledge base search.

The chatbot searches the `knowledge_base` table (populated automatically
whenever a ticket is marked RESOLVED — see tickets.update_status) using the
same TF-IDF cosine-similarity engine used for ticket duplicate detection.
If a confident match is found, its solution is suggested directly to the
employee. If no confident match exists, the employee is told to raise a
ticket, which the frontend can do immediately via
`POST /api/tickets` — or via `/api/chatbot/create-ticket` in this router,
which reuses the exact same AI-analysis + assignment pipeline.
"""
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import KnowledgeBase, User
from app.schemas.schemas import ChatbotQueryRequest, ChatbotQueryResponse, KnowledgeBaseOut
from app.api.deps import get_current_user
from app.services.ai_engine import find_similar_tickets, SIMILAR_TICKET_THRESHOLD

router = APIRouter(prefix="/api", tags=["Chatbot & Knowledge Base"])

CHATBOT_CONFIDENCE_THRESHOLD = 0.4


@router.post("/chatbot/query", response_model=ChatbotQueryResponse)
def chatbot_query(payload: ChatbotQueryRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    kb_rows = db.query(KnowledgeBase.id, KnowledgeBase.problem).all()
    corpus = [(r[0], r[1]) for r in kb_rows]

    matches = find_similar_tickets(payload.message, corpus, top_k=3)

    if matches and matches[0].similarity >= CHATBOT_CONFIDENCE_THRESHOLD:
        matched_articles = db.query(KnowledgeBase).filter(KnowledgeBase.id.in_([m.ticket_id for m in matches])).all()
        solutions = [a.solution for a in matched_articles]
        return ChatbotQueryResponse(
            suggested_solutions=solutions,
            matched_kb_ids=[a.id for a in matched_articles],
            should_create_ticket=False,
            confidence=matches[0].similarity,
        )

    return ChatbotQueryResponse(
        suggested_solutions=[
            "I couldn't find a confident match in our knowledge base for this issue. "
            "I'd recommend raising a ticket so an engineer can take a look."
        ],
        matched_kb_ids=[],
        should_create_ticket=True,
        confidence=matches[0].similarity if matches else 0.0,
    )


@router.get("/knowledge-base", response_model=List[KnowledgeBaseOut])
def search_knowledge_base(q: str = "", db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(KnowledgeBase)
    if q:
        like = f"%{q}%"
        query = query.filter(KnowledgeBase.problem.ilike(like) | KnowledgeBase.title.ilike(like))
    return query.order_by(KnowledgeBase.created_at.desc()).limit(50).all()
