# learnagement#T-71 · Un numéro de personne unique sur les trois tables, attribué par l'API
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: in-progress
- **Opened**: 2026-12-10
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high, feat/t71-person-id-from-api
- **Touches**: `database/migrations/`, `app/api/domains/` (création des étudiants, enseignants, administratifs), `app/api/auth/`, `app/dashboards/pages/checks_administratif/`, `launcher/fake_data/`, `docs/glossary.md` ; migration oui ; contrat d'API non
- **Origin**: décision de Flavien du 2026-12-11 (`docs/adr/0003-numeros-de-personnes-attribues-par-l-api.md`), qui remplace la table mère du 2026-12-10 ; learnagement#T-25

Les trois tables de personnes restent ; le numéro d'une personne devient unique sur les trois,
attribué par l'API. Pas de table mère ni de colonne `type` : les branches
`feat/t71-unique-account-table` (2026-12-10) et toute forme `account` ne se mergent pas.
Faisable sur MySQL comme sur PostgreSQL : ne dépend pas de learnagement#T-39.

- [x] Reproduire d'abord : un test qui crée une personne dans deux tables avec le même numéro,
      et un qui montre le recouvrement actuel des numéros sur le jeu fictif
- [x] Migration de données, seule et d'abord : renuméroter pour que les numéros ne se recouvrent
      plus, toutes les références suivies ; elle s'arrête et liste ce qu'elle ne sait pas suivre
- [x] Migration de schéma, à part : `AUTO_INCREMENT` retiré des trois tables ; vue `account_id`
      (numéro, table d'origine) sur les trois
- [x] API : une fonction unique attribue le numéro (maximum de `account_id` + 1) dans une
      transaction verrouillée ; toutes les créations de personnes passent par elle
- [x] Lanceur et données fictives : numéros déjà disjoints
- [x] Contrôle du tableau de bord administrateur (`checks_administratif`) : avertissement très
      visible si un numéro est dans deux tables
- [x] Mot ajouté à `docs/glossary.md` ; PR proposée à Flavien par learnagement#T-89
- [x] Essai sur une base jetable avec le jeu fictif ; jamais sur la base de prod (validé sur MySQL 8.4 jetable Podman `t71_check_mysql` + Flyway 11)

## Tests attendus
| Cas | Attendu |
|---|---|
| Création d'un étudiant puis d'un enseignant par l'API | deux numéros différents, le second = plus grand de `account_id` + 1 |
| Deux créations simultanées (deux connexions) | deux numéros différents |
| Ligne insérée à la main avec un numéro déjà pris dans une autre table | le contrôle administrateur l'affiche en avertissement |
| Base fictive renumérotée | absences, stages, rôles, responsabilités pointent sur la même personne qu'avant |
| Connexion d'un enseignant après migration | même rôle et mêmes responsabilités |
| Vue `account_id` | autant de lignes que de personnes dans les trois tables |
