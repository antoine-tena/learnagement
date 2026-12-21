# learnagement#T-174 · L'API est essayée avec des entrées inattendues
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/api/tests/`, `.github/workflows/ci.yml` ; migration non ; contrat d'API non
- **Origin**: `docs/architecture.md`, « Le contrat de l'API » : Schemathesis annoncé, absent de la CI de l'API

Le lab teste ses projets avec Schemathesis, mais pas l'API elle-même. Plusieurs routes reçoivent un
dictionnaire libre : une clé manquante y donne une erreur 500.

## Pistes, à choisir ou à remplacer

- [ ] Sur une instance jetable avec le jeu fictif, un profil à la fois
- [ ] D'abord chercher les 500, ensuite vérifier les schémas (learnagement#T-157)
- [ ] Trop long pour chaque PR ? Alors la nuit, ou à la release

## Files

- `lab/tools/contract_test.sh` — source of truth de la commande

## Done when

Aucune route ne répond 500 à une entrée générée, ou chaque cas restant a son ticket.
