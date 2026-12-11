"""Configuration du service IA, lue dans le .env (propagé par Learnagement.py)."""

import os

import dotenv

dotenv.load_dotenv(".env")


class Settings:
    # LLM : n'importe quel serveur compatible OpenAI (Ollama, vLLM...)
    # Scénario A (PC)     : http://ollama_<instance>:11434/v1
    # Scénario B (école)  : https://llm.ecole.fr/v1
    LLM_URL: str = os.getenv("LLM_URL", "http://localhost:11434/v1").rstrip("/")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "qwen2.5:3b")
    LLM_EMBED_MODEL: str = os.getenv("LLM_EMBED_MODEL", "nomic-embed-text")
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_TIMEOUT: float = float(os.getenv("LLM_TIMEOUT", "120"))
    LLM_MAX_RETRIES: int = int(os.getenv("LLM_MAX_RETRIES", "2"))
    # Mode "thinking" (qwen3.x...) : très lent sur CPU, désactivé par défaut
    LLM_THINK: bool = os.getenv("LLM_THINK", "false").strip().lower() in ("1", "true", "yes")

    # RAG : base vectorielle Qdrant
    QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333").rstrip("/")
    QDRANT_API_KEY: str = os.getenv("QDRANT_API_KEY", "")
    RAG_COLLECTION: str = os.getenv("RAG_COLLECTION", "learnagement_docs")
    RAG_TOP_K: int = int(os.getenv("RAG_TOP_K", "5"))

    # Même secret et même algo que backend_python : un JWT Learnagement est valide ici
    INSTANCE_SECRET: str = os.getenv("INSTANCE_SECRET", "")
    JWT_ALGORITHM: str = "HS256"

    ENV: str = os.getenv("ENV", "dev")


settings = Settings()
