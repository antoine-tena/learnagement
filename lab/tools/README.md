# Outils du lab

- `generate_client.sh` : génère un client typé à partir de `app/api/openapi.json` via OpenAPI
  Generator dans `lab/generated/<langage>/` (ignoré par git, jamais commité).
- `contract_test.sh` : exécute Schemathesis contre un service back du lab pour prouver qu'il
  respecte le contrat OpenAPI de Learnagement.
