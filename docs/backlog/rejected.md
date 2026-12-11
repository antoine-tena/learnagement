# Rejected

Three kinds, not to be confused.

## Ruled out for good

Final decisions: do not propose them again, even if an audit recommends it.

- **2026-12-09** · Une seule table de personnes : refusé par Flavien (point 15), trois tables pour que les rôles restent séparés ; l'unicité passe par des numéros attribués par l'API (learnagement#T-71, ADR 0003).
- **2026-12-11** · Table mère des comptes et colonne `type` : remplacées par Flavien par des numéros uniques attribués par l'API (`docs/adr/0003-numeros-de-personnes-attribues-par-l-api.md`).
- **2026-12-10** · learnagement#T-74 · Alembic : Flavien garde Flyway et les SQL numérotés (`docs/adr/0001-flyway-pour-le-schema.md`) ; la branche `feat/t74-alembic-migrations` ne se merge pas (learnagement#T-88).
- **2026-12-09** · Les droits vérifiés dans la base : refusé par Flavien (question b), la gestion des droits reste hors de la base, dans l'API.
- **2026-12-09** · Les noms de branches courts de la règle [BRANCHES] chez Flavien : il garde `feature/`, `bugfix/`… (`docs/git.md`), qu'il enseigne en S6 et S7.

## Declined for now

- **2026-12-09** · Fusionner `LNM_universite` et `MOB_partner_university` : Flavien le fera, avec la vision des relations internationales (point 14), sans priorité.

## Dropped

- **2026-12-10** · learnagement#T-80 · PR « un visiteur anonyme casse Dash » sur le `dev` de Flavien : vérifié, il n'a pas ce défaut. Chez lui le jeton est lu dans l'URL, et sans jeton la lecture échoue avant la ligne qui remplace la page ; seul le cookie du fork la rendait atteignable (corrigé, f345616f).
- **2026-11-18** · learnagement#T-33 · Prévenir les contributeurs du refacto du fork : Antoine fait le travail sur le fork et le montre ensuite à Flavien, qui en fait ce qu'il veut ; rien à annoncer avant.
- **2026-11-17** · learnagement#T-26 · Commande du lanceur pour mettre à jour MySQL : la base passe à Postgres (learnagement#T-39).
- **2026-10-30** · Ancien `ToDo/` : numéroter les versions (fait : tags `v0.2.0`, migrations `VX.Y.Z`) ; attendre MySQL au démarrage (fait : `depends_on` `service_healthy`) ; tout déplacer dans un dossier `app/` (remplacé par l'arborescence de learnagement#T-04).
