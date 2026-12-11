"""ai_service : couche IA de Learnagement (API RAG, chatbot, agent doc).

Phase 0 : /health, /chat, /llm/health, /rag/health.
Règle d'architecture : ce service ne se connecte jamais à MySQL. Pour lire des
données, il appelle backend_python avec le JWT de l'utilisateur.
"""

import logging
import os

import uvicorn
from api import chat, rag
from fastapi import FastAPI

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)

app = FastAPI(title="Learnagement ai_service", version="0.1.0")
app.include_router(chat.router)
app.include_router(rag.router)


@app.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    return {"status": "ok"}


if __name__ == "__main__":
    kwargs = {"host": "0.0.0.0", "port": 8000}
    if os.getenv("ENV", "dev") == "prod":
        ssl_dir = os.getenv("DOCKER_SSL_INTERNAL_DIR", "/etc/ssl/learnagement-internal/")
        kwargs |= {
            "ssl_certfile": os.path.join(ssl_dir, "cert.pem"),
            "ssl_keyfile": os.path.join(ssl_dir, "key.pem"),
        }
    uvicorn.run(app, **kwargs)
