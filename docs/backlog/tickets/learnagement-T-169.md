# learnagement#T-169 · Plus d'espaces dans les noms de colonnes
- **Type**: improvement
- **Priority**: ⚪ background
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `database/migrations/`, `database/migrations-postgres/`, `app/api/domains/` ; migration oui ; contrat d'API à vérifier
- **Origin**: relecture du schéma, 2026-12-21, suite de `V0.5.0`

`LNM_enseignant` a des colonnes comme « service statutaire », avec une espace. Il faut les entourer
dans chaque requête, et elles gênent le typage et Postgres.

## Pistes, à choisir ou à remplacer

- [ ] Lister tous les noms avec espace, accent ou majuscule mêlée
- [ ] Faire avec Flavien, qui a commencé par `intitulé`, et avant learnagement#T-91
- [x] MRDBF lit-il ces noms (learnagement#T-118) ? Non, sauf une colonne d'un index `SECONDARY`
      (`docs/mrdbf.md`)

## Files

- `app/api/domains/import_scraping.py` — edit
- `launcher/tests/test_migrations.py` — test, y ajouter les anciens noms

## Done when

Aucune colonne ne contient d'espace ni d'accent, et les réponses de l'API ne changent pas sans une
ligne au README.
