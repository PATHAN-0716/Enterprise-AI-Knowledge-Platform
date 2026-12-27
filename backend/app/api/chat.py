
import logging
from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.app.services.rag_service import answer_question

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Chat"])


class ChatRequest(BaseModel):
    history: list[Annotated[str, Field(min_length=1, max_length=2000)]] = Field(
        default_factory=list, max_length=8
    )
    previous_question: str = Field(default='', max_length=2000)
    question: str = Field(min_length=1, max_length=2000)


@router.post("/")
def chat(request: ChatRequest):
    try:
        return answer_question(request.question.strip(), request.previous_question, request.history)

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    except Exception as exc:
        logger.error("Chat failed (%s)", type(exc).__name__)
        raise HTTPException(502, "Could not answer the question.") from exc
