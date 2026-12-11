"""Contrats du chat : requête et réponse de /chat, plan de routage.

Ce fichier est la référence partagée de l'équipe (Dash, orchestrateur, simulations).
L'identité de l'utilisateur ne figure jamais ici : elle vient uniquement du jeton vérifié.
"""

from typing import Literal, Self
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

MAX_HISTORY = 10  # messages réellement envoyés au LLM
MAX_TOOLS_PER_QUESTION = 3


# ---------- Requête envoyée par le serveur Dash ----------
class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class ChatRequest(BaseModel):
    # Aucun champ inconnu : ni id, ni rôles, ni jeton dans le corps de la requête
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=2000)
    conversation_id: UUID | None = None
    history: list[Message] = Field(default_factory=list, max_length=2 * MAX_HISTORY)


# ---------- Réponse d'ai_service ----------
ChatStatus = Literal[
    "ok", "partial", "not_found", "clarification", "refused", "out_of_scope", "blocked"
]


class Source(BaseModel):
    n: int = Field(ge=1)
    source: str
    section: str | None = None
    page: int | None = None


class ChatResponse(BaseModel):
    conversation_id: UUID
    message_id: UUID = Field(default_factory=uuid4)
    status: ChatStatus
    answer: str
    sources: list[Source] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)


# ---------- Plan de routage (approche C : actions indépendantes) ----------
class RoutePlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=2000)  # reformulée, autonome
    action: Literal["answer", "direct", "clarify", "refuse", "out_of_scope"]
    needs_rag: bool
    tools: list[str] = Field(default_factory=list, max_length=MAX_TOOLS_PER_QUESTION)

    @model_validator(mode="after")
    def _coherent(self) -> Self:
        if len(set(self.tools)) != len(self.tools):
            raise ValueError("outil en double")
        if self.action != "answer" and (self.needs_rag or self.tools):
            raise ValueError(f"l'action '{self.action}' n'utilise ni RAG ni outil")
        if self.action == "answer" and not (self.needs_rag or self.tools):
            raise ValueError("l'action 'answer' demande le RAG ou au moins un outil")
        return self


def route_schema_for(allowed_tools: list[str]) -> dict:
    """Schéma JSON envoyé au LLM : 'tools' limité aux seuls outils du rôle (enum)."""
    schema = RoutePlan.model_json_schema()
    tools = schema["properties"]["tools"]
    if allowed_tools:
        tools["items"] = {"type": "string", "enum": list(allowed_tools)}
    else:
        tools["items"] = {"type": "string"}
        tools["maxItems"] = 0
    return schema


def check_plan_tools(plan: RoutePlan, allowed_tools: list[str]) -> None:
    """Deuxième barrière, côté code : un outil hors du rôle est refusé même si le LLM l'a écrit."""
    forbidden = set(plan.tools) - set(allowed_tools)
    if forbidden:
        raise ValueError(f"outils non autorisés : {sorted(forbidden)}")
