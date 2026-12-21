# learnagement#T-113 · La documentation dit vrai, et la CI le vérifie
- **Type**: bug
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet low
- **Touches**: `README.md`, `CONTRIBUTING.md`, `docs/`, `.github/workflows/ci.yml` ; migration non ; contrat d'API non
- **Origin**: relecture de la doc, 2026-12-21

Le README demande Python 3.12 alors que tous les projets exigent 3.14, et donne la commande `-stop`.
README, CONTRIBUTING et `architecture.md` renvoient à `backlog/backlog.md`, qui n'existe plus. Trois
décisions portent le numéro 0001 dans `docs/adr/`.

## Pistes, à choisir ou à remplacer

- [ ] Un vérificateur de liens dans la CI
- [ ] Tester les commandes du README, au moins `--help` de chacune
- [ ] Renuméroter les ADR, ou les nommer par date ? Attention aux renvois depuis les tickets

## Files

- `README.md` — edit
- `CONTRIBUTING.md` — edit
- `docs/adr/README.md` — edit

## Done when

Aucun lien interne cassé, aucun numéro d'ADR en double, et la CI échoue si cela revient.
