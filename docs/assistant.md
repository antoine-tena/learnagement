# Service IA — LLM local + base RAG (mise en route pour l'équipe)

`app/assistant/service/` est l'API IA de Learnagement (FastAPI). Elle appelle un LLM servi par
Ollama et une base vectorielle Qdrant (RAG), dans Docker/Podman. Le code ne change pas entre
environnements : seul le `.env` change.

Ces conteneurs ne sont lancés que dans l'environnement dédié `ia` (`dev` et `prod` ne les
démarrent pas).

## Installation (environnement `ia`)

```bash
python Learnagement.py stop
python Learnagement.py start --env ia --from_scratch --rebuild
```

Répondre `YES` deux fois. Cela régénère le `.env` complet (LLM + RAG, clé Qdrant comprise)
et **remet à zéro la base MySQL locale** : notez avant vos ports ou mots de passe modifiés.
Le premier lancement est long (modèle IA ~3 Go + dépendances), les suivants sont rapides.

## Ce qui démarre avec l'environnement `ia`

| Conteneur | Rôle |
| --- | --- |
| `learnagement_ollama_<instance>` | Serveur LLM (réseau back, aucun port publié) |
| `learnagement_ollama_init_<instance>` | Télécharge `LLM_MODEL` et `LLM_EMBED_MODEL` s'ils manquent, puis s'arrête (Exited 0 = normal) |
| `learnagement_qdrant_<instance>` | Base vectorielle du RAG (réseau back, aucun port publié, protégée par `QDRANT_API_KEY`) |
| `learnagement_ai_service_<instance>` | API IA (publiée sur `127.0.0.1:${AI_SERVICE_PORT}` uniquement), attend Qdrant et les modèles |

Les modèles sont gardés dans le volume `learnagement_ollama_models_<instance>` (téléchargés une
seule fois), l'index RAG dans `learnagement_qdrant_data_<instance>` (conservé entre les redémarrages).

## GPU NVIDIA (optionnel, seulement sur votre machine)

Passer `OLLAMA_GPU=true` dans votre `.env` puis relancer `python Learnagement.py start`.
Sans cette option, Ollama tourne sur le processeur (plus lent, mais fonctionne partout).
Si le moteur de conteneurs refuse de démarrer à cause du GPU, repasser `OLLAMA_GPU=false`.

## Vérifier

```bash
docker logs -f learnagement_ollama_init_<instance>     # attendre « LLM prêt. »
docker exec -it learnagement_ollama_<instance> ollama ps
```

API : `http://127.0.0.1:45000/docs`. Obtenir un jeton sur `http://127.0.0.1:44000/docs` (`POST /token`),
cliquer **Authorize** (coller le jeton), puis `GET /llm/health`, `GET /rag/health` et `POST /chat`.
`/rag/health` doit répondre `"reachable": true` (`collection_exists` reste `false` tant que rien n'est indexé).

Tests unitaires (sans LLM ni Qdrant) :

```bash
cd app/assistant/service && uv run pytest
```

## Serveur de l'école (LLM distant)

Dans le `.env` : `LLM_URL=https://<serveur>/v1`, `LLM_API_KEY=<clé>`, `LLM_MODEL=qwen3.5:9b`.
Garder le même `LLM_EMBED_MODEL` qu'en dev (sinon l'index Qdrant est incompatible).
Les images Qdrant (`v1.20.0`) sont figées : les monter de version volontairement.
