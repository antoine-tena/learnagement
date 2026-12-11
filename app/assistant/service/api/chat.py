"""Endpoint /chat : premier point d'entrée IA (phase 0, sans RAG)."""

from typing import Annotated, Literal

from core.config import settings
from core.security import CurrentUser, get_current_user
from fastapi import APIRouter, Depends, HTTPException, status
from llm.client import LLMClient, LLMError, get_llm
from pydantic import BaseModel, Field

router = APIRouter(tags=["chat"])

SYSTEM_PROMPT = (
    "Tu es l'assistant de la plateforme Learnagement (Polytech / USMB). "
    "Réponds en français, de façon claire et courte. "
    "Si tu ne connais pas la réponse, dis-le : n'invente jamais de données."
)

MAX_HISTORY = 10


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[Message] = []


class ChatResponse(BaseModel):
    answer: str
    model: str


@router.post("/chat", response_model=ChatResponse, summary="Poser une question au LLM")
async def chat(
    req: ChatRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    llm: Annotated[LLMClient, Depends(get_llm)],
) -> ChatResponse:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += [m.model_dump() for m in req.history[-MAX_HISTORY:]]
    messages.append({"role": "user", "content": req.message})
    try:
        answer = await llm.chat(messages)
    except LLMError as err:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Le modèle de langage est momentanément indisponible.",
        ) from err
    return ChatResponse(answer=answer, model=settings.LLM_MODEL)


@router.get("/llm/health", summary="État du serveur LLM")
async def llm_health(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    llm: Annotated[LLMClient, Depends(get_llm)],
) -> dict:
    return await llm.health()
