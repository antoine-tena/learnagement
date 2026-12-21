# learnagement#T-160 · Décider comment on écrit les requêtes de l'API
- **Type**: task
- **Priority**: ⚪ background
- **Status**: blocked — waiting for learnagement#T-39
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `docs/adr/`, `app/api/domains/` ; migration non ; contrat d'API non
- **Origin**: une quinzaine de « ToDo convert parameters to be SQLAlchemy Core compatible »

Les mêmes commentaires attendent « quand SQLAlchemy sera là ». Il y est. Tant que rien n'est décidé,
chaque étudiant copie le style voisin.

## Pistes, à choisir ou à remplacer

- [x] SQL lisible avec paramètres liés, SQLAlchemy Core, ou les deux selon le cas ? Le SQL a une
      valeur pour apprendre. Tranché : SQL et paramètres liés
      ([ADR 0022](../../adr/0022-requetes-en-sql-avec-parametres-lies.md))
- [x] Comparer sur une même route : lisibilité, typage, passage à Postgres
- [x] Une règle courte, puis les commentaires partent : 12 sur 15
- [ ] Les trois derniers, dans des fichiers que learnagement#T-39 modifie en ce moment :
      `lnm_enseignant.py`, `lnm_etudiant/students_list.py`, `maquette_module/overview.py`

## Files

- `app/api/domains/maquette_module/updates.py` — edit, la route d'essai
- `docs/adr/` — edit

## Done when

La décision est écrite avec un exemple, et plus aucun de ces commentaires ne reste.
