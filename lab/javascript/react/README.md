# JavaScript · React

Modèle React + Vite en TypeScript pour créer un front branché sur l'API Learnagement.

```bash
uv run python Learnagement.py lab new javascript/react mes-absences-react
uv run python Learnagement.py lab run mes-absences-react
uv run python Learnagement.py lab check mes-absences-react
uv run python Learnagement.py lab promote mes-absences-react
```

- `example/` : composant React commenté lisant les absences depuis l'API Learnagement.
- `template/` : point de départ Vite/React copié par `lab new`.
- Pour générer un client TypeScript typé : `../../tools/generate_client.sh typescript`.
