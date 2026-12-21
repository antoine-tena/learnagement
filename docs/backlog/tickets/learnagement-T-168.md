# learnagement#T-168 · La base refuse les valeurs impossibles
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `database/migrations/`, `database/migrations-postgres/` ; migration oui ; contrat d'API non
- **Origin**: relecture du schéma, 2026-12-21 : aucune contrainte `CHECK`

Rien n'empêche un stage qui finit avant de commencer, une note de 45 ou des heures négatives. Une
faute de l'API ou une saisie directe entre sans bruit.

## Pistes, à choisir ou à remplacer

- [ ] Lister d'abord ce que la vraie base contient de faux : une contrainte posée dessus ferait
      échouer la migration
- [ ] Dates dans l'ordre, notes de 0 à 20, heures et ECTS positifs, année plausible
- [ ] L'API vérifie avant, pour un message clair ; la base reste le dernier rempart

## Files

- `database/migrations/` — edit
- `app/api/system/check/` — edit, la liste des lignes fautives

## Done when

Cinq valeurs impossibles sont refusées sur MySQL et sur Postgres ; une base existante avec une
valeur fausse reçoit la liste au lieu d'une panne.
