# learnagement#T-103 · L'environnement `ia` lance aussi Flyway
- **Type**: bug
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: XS · **Owner**: — · **Due**: —
- **Session**: claude sonnet low
- **Touches**: `launcher/config.py`, `launcher/tests/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21

`CONTAINERS["ia"]` ne contient pas `flyway`, alors que l'API attend sa réussite (`depends_on`).
L'environnement ne devrait donc pas démarrer ; vu dans le code, jamais lancé. Le test de Flyway ne
couvre que `dev` et `prod`.

## Pistes, à choisir ou à remplacer

- [ ] Reproduire d'abord : assembler le compose de `ia`
- [ ] Construire `monitoring` et `ia` à partir de `dev`, pour que l'oubli ne se reproduise pas ?

## Files

- `launcher/config.py` — edit
- `launcher/tests/test_flyway.py` — test, à étendre à tous les environnements

## Done when

Le test passe sur chaque environnement de `CONTAINERS`, et `start --env ia` démarre l'API.
