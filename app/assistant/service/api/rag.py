"""Endpoints RAG (phase 0 : état de la base vectorielle)."""

from typing import Annotated

from core.security import CurrentUser, get_current_user
from fastapi import APIRouter, Depends
from rag.store import VectorStore, get_store

router = APIRouter(tags=["rag"])


@router.get("/rag/health", summary="État de la base vectorielle (Qdrant)")
async def rag_health(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    store: Annotated[VectorStore, Depends(get_store)],
) -> dict:
    return await store.health()
