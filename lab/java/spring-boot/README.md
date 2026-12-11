# Java · Spring Boot

Modèle back typé en Java 21 / Spring Boot pour créer un service branché sur Learnagement ou
réimplémenter une partie de l'API dans le cadre du contrat OpenAPI.

```bash
uv run python Learnagement.py lab new java/spring-boot mon-service-java
uv run python Learnagement.py lab run mon-service-java
uv run python Learnagement.py lab check mon-service-java
uv run python Learnagement.py lab promote mon-service-java
```

- `example/` : contrôleur REST commenté décodant `X-Project-Token`.
- `template/` : projet Maven / Spring Boot copié par `lab new`.
- **Client OpenAPI** : `../../tools/generate_client.sh java`
- **Tests de contrat Schemathesis** : `../../tools/contract_test.sh --url http://127.0.0.1:8080`
