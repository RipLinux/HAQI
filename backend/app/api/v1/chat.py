from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.schemas import ChatRequest
from app.security.anonymous import (
    AnonymousPrincipal,
    get_existing_anonymous_identity,
    issue_anonymous_identity,
    require_same_origin,
)
from app.database import SessionOwnershipError
from app.services.rag_service import RAGOrchestratorService

router = APIRouter()


class FrontendChatRequest(BaseModel):
    question: str = Field(min_length=1)
    session_id: str | None = None
    service_category: str | None = None


@router.post("/chat")
def chat(
    payload: FrontendChatRequest,
    response: Response,
    _: None = Depends(require_same_origin),
    principal: AnonymousPrincipal | None = Depends(get_existing_anonymous_identity),
    db_session: Session = Depends(get_db_session),
) -> dict:
    if principal is None:
        if payload.session_id:
            raise HTTPException(status_code=404, detail="Conversation not found")
        principal = issue_anonymous_identity(response, db_session)

    request = ChatRequest(
        question=payload.question,
        user_id=principal.user_id,
        session_id=payload.session_id,
        service_category=payload.service_category,
    )
    try:
        result = RAGOrchestratorService().process_citizen_query(
            request,
            owner_id=principal.user_id,
            db_session=db_session,
        )
    except SessionOwnershipError as exc:
        raise HTTPException(status_code=404, detail="Conversation not found") from exc
    return result.model_dump()
