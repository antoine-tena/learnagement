# learnagement#T-81 · Reprendre dev : SQLAlchemy, SQL ANSI, noms et sécurité
- **Type**: task
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-10
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `app/api/`, `database/migrations/`, `launcher/`, `deploy/compose/`, `app/web/`, `app/dashboards/` ; migration oui ; contrat d'API à vérifier
- **Origin**: le fork continue de reprendre le travail du dépôt d'origine (décidé le 2026-12-09) ; `origin/dev` a2a07b23

Source figée : `git log --no-merges 44441b77..a2a07b23` (17 commits le 2026-12-11, dont ceux déjà
venus du fork). La branche SQLAlchemy est entrée dans `dev` : elle est de ce ticket.

- [ ] Les corrections de noms de tables et de clés (`V0.5.0`), avec des numéros libres dans le fork
- [ ] Le SQL ANSI et la couche SQLAlchemy
- [ ] Les corrections de sécurité, les `.env` hors des applications, la commande de sauvegarde,
      les URL d'accès
- [ ] Ses reprises des PR 18 et 20 : comparer, garder la plus sûre
- [ ] Les tests de Dash qu'il ajoute
- [ ] Mêmes règles de report que learnagement#T-64 : le comportement, pas le texte ;
      `Repris de <sha> (Flavien Vernier).` ; un bilan commit par commit

Après les branches de learnagement#T-90. Refaire ce ticket à chaque avance notable de `dev`.

## Tests attendus
| Cas | Attendu |
|---|---|
| Base existante migrée avec les nouveaux noms | aucune ligne perdue |
| Suite de l'API avant et après | mêmes valeurs attendues |
| Routes et champs publiés | inchangés, sauf ceux que `dev` a changés, signalés au README |
