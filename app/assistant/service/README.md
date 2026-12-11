# Phase 0 – ai_service + LLM local : intégration dans Learnagement

## Contenu
| Fichier | Va dans le dépôt à |
|---|---|
| `ai_service/` | `learnagement/ai_service/` |
| `docker/ai_service/` (Dockerfile, entrypoint.sh) | `learnagement/docker/ai_service/` |
| `docker/docker-compose.ai.snippet.yml` | à coller dans `docker/docker-compose.yml.skeleton` |
| `env_ai.snippet.env` | à ajouter dans `__env_skeleton.env` et ton `.env` |
| `Learnagement.py.patch.md` | 2 petites modifs dans `Learnagement.py` |

## Étapes
1. Créer une branche : `git checkout dev && git pull && git checkout -b feature/ai-service`
2. Copier `ai_service/` et `docker/ai_service/` dans le dépôt.
3. Coller le snippet compose dans `docker/docker-compose.yml.skeleton` (+ le volume en bas).
4. Ajouter les variables IA dans `__env_skeleton.env` et dans `.env` (remplacer INSTANCE_NAME, ex. `ollama_omar`).
5. Appliquer `Learnagement.py.patch.md`, puis supprimer `docker/docker-compose.yml` pour le régénérer.
6. Démarrer : `python Learnagement.py start`
   (`COMPOSE_PROFILES=local-llm` dans le .env active le conteneur Ollama)
7. Télécharger un modèle (une seule fois, il reste dans le volume) :
   `docker exec -it learnagement_ollama_omar ollama pull qwen2.5:3b`
8. Tester :
   - Swagger : http://localhost:45000/docs
   - Récupérer un JWT : `POST http://localhost:44000/token` (username=AMELIE.CODRON@truc.com, password=toto)
   - Dans Swagger ai_service, bouton Authorize, coller le jeton, puis `GET /llm/health` et `POST /chat`.
9. Tests unitaires (sans LLM) : `cd ai_service && pytest`
10. Commit + push de la branche, PR vers `dev`.

## Scénario B (serveur de l'école)
Dans `.env`, vider `COMPOSE_PROFILES` (Ollama ne démarre pas) et mettre :
`LLM_URL=https://<serveur-ecole>/v1`, `LLM_API_KEY=<clé>`, `LLM_MODEL=<modèle installé là-bas>`.
Aucune ligne de code ne change.

## Choix du modèle
- Sans GPU : petit modèle (~3B, ex. `qwen2.5:3b`) pour développer.
- Avec GPU 8 Go ou serveur école : 7-8B (familles Qwen, Llama, Mistral).
  Vérifier les modèles disponibles au moment du choix sur ollama.com/library.

## Règles respectées
- ai_service ne se connecte jamais à MySQL (réseau back seulement pour Ollama et l'API).
- Authentification = le JWT Learnagement existant (même INSTANCE_SECRET).
- Ollama n'a aucun port publié.
