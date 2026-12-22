# learnagement#T-103 · L'environnement `ia` lance aussi Flyway
- **Type**: bug
- **Priority**: 🟡 normal
- **Status**: to verify — `start --env ia` à lancer sur une machine qui a la place (images et modèles d'Ollama)
- **Opened**: 2026-12-21
- **Effort**: XS · **Owner**: — · **Due**: —
- **Session**: claude sonnet low
- **Touches**: `launcher/config.py`, `launcher/tests/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21

`CONTAINERS["ia"]` ne contient pas `flyway`, alors que l'API attend sa réussite (`depends_on`).
L'environnement ne devrait donc pas démarrer ; vu dans le code, jamais lancé. Le test de Flyway ne
couvre que `dev` et `prod`.

## Pistes, à choisir ou à remplacer

- [x] Reproduire d'abord : assembler le compose de `ia`
- [x] Construire `monitoring` et `ia` à partir de `dev`, pour que l'oubli ne se reproduise pas
- [ ] Démarrer réellement `ia` et voir l'API répondre

## Files

- `launcher/config.py` — edit
- `launcher/tests/test_flyway.py` — test, à étendre à tous les environnements

## Done when

Le test passe sur chaque environnement de `CONTAINERS`, et `start --env ia` démarre l'API.

## Fait

Reproduit par l'assemblage (pas de `flyway_…` dans le compose de `ia`), corrigé dans
`launcher/config.py`. Deux tests couvrent chaque environnement de `CONTAINERS`. Aucun démarrage réel
de `ia` : trop lourd pour la machine partagée au moment du correctif.
