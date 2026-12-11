# Python Flask

Modèle minimal en Python Flask pour créer un projet web ou une petite API branchée sur
Learnagement.

```bash
uv run python Learnagement.py lab new python/flask mes-absences-flask
uv run python Learnagement.py lab run mes-absences-flask
uv run python Learnagement.py lab check mes-absences-flask
uv run python Learnagement.py lab promote mes-absences-flask
```

- `example/` : application Flask commentée affichant les absences via `X-Project-Token`.
- `template/` : point de départ copié par `lab new`.
- Pour vérifier un contrat OpenAPI côté back : `../../tools/contract_test.sh --url http://127.0.0.1:5000`.
