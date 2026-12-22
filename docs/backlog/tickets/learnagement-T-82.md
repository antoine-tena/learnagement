# learnagement#T-82 · Chez Flavien : une PR qui ne fait que déplacer les fichiers

- **Type**: task
- **Priority**: 🟠 important
- **Status**: review — PR 1 ouverte le 2026-12-21 (https://github.com/FlavienVernier/learnagement/pull/23), PR 2 et 3 prêtes, chacune à ouvrir après la fusion de la précédente ; PR web, Dash et lanceur prêtes, à ouvrir après la 3
- **Opened**: 2026-12-10
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude opus low, refactor/move-structure-pr, refactor/split-api-pr puis refactor/split-api-auth-pr
- **Touches**: dépôt de Flavien, `dev` (tous les chemins) ; migration non ; contrat d'API non
- **Origin**: mail à Flavien du 2026-12-11, validé par lui le même jour (« j'aime bien l'approche […] je valide ») ; remplace « tout en une fois » (2026-12-09)

Première étape pour que la structure du fork remplace celle de `dev`, validée par Flavien le
2026-12-11 : déplacer, sans rien changer au comportement. Le moment est le sien : il prépare deux
pré-productions de recette avant les vacances. Sans cela, ses fichiers et les nôtres
divergent : un essai de fusion du 2026-12-10 donnait 135 conflits.

Une suite de PR simples, une par sujet, chacune sur la précédente. Une PR s'ouvre quand la
précédente est fusionnée (sinon son diff affiche aussi l'autre), et après lecture du texte par
l'utilisateur. Deux PR ouvertes au plus chez lui (`docs/pull-request-flavien.md`) : au 2026-12-21,
la 23 et la 24, donc aucune autre avant la fusion de l'une d'elles.

Les textes de toutes ces PR sont dans l'arbre principal, `.claude/sessions/pr-texts/<branche>/`
(ignoré par git). Les branches `*-pr` restent en local et sur `origin`, sans worktree : pour en
reprendre une, `git worktree add .claude/worktrees/<nom> <branche>`.

- [x] PR 1, déplacer : `refactor/move-structure-pr` (`3772f9bf`), PR 23 chez Flavien
- [x] PR 2, découper `LNM_university`, `MAQUETTE_module`, `LNM_mobility_assignment` et
      `LNM_etudiant` : `refactor/split-api-pr` (`f499ea04`), poussée sur `origin`, pas ouverte
- [ ] Ouvrir la PR 2 une fois la PR 23 fusionnée
- [x] PR 3, découper `dependencies`, `access_auth` et `authenticate_cas` :
      `refactor/split-api-auth-pr` (`b90674d5`), poussée sur `origin`, pas ouverte ; texte à relire
      dans `.claude/sessions/pr-texts/refactor/split-api-auth-pr/split-api-auth.md`
- [ ] Ouvrir la PR 3 une fois la PR 2 fusionnée
- [x] Découper le web (`refactor/split-web-pr`, `cc1dc0fa`), Dash (`refactor/split-dashboards-pr`,
      `5d9dfd44`) et le lanceur (`refactor/split-launcher-pr`, `ee1d6582`) : poussées sur `origin`,
      pas ouvertes ; indépendantes entre elles, chacune part de la PR 3
- [ ] Ouvrir ces trois PR une fois la PR 3 fusionnée, deux à la fois au plus ; textes dans
      `.claude/sessions/pr-texts/refactor/split-*-pr/`
- [ ] Découper les importeurs (`ical2json.py`, `scrape_maquette.py`)
- [x] PR 24 ouverte le 2026-12-21 (https://github.com/FlavienVernier/learnagement/pull/24,
      `bugfix/token-mobility-admin-pr`) : jeton écrit dans le HTML de `mobility-admin.php` et
      `dependance_module.php`
- [ ] Une fois la PR 24 fusionnée, retirer aussi la ligne `USER_TOKEN` dans `refactor/split-web-pr` (conflit)
- [ ] Renommer (`user/` en `domains/`, mots de `docs/glossary.md`)
- [ ] Ouvrir `bugfix/start-keeps-running-instance-pr` (part de `upstream/dev`) quand une place se
      libère : `start` sur une instance déjà lancée l'arrête ; défaut absent du fork. Une fois
      fusionnée, la reporter dans `refactor/split-launcher-pr` (conflit)
- [ ] Corriger le reste, un sujet par PR

Un découpage recopie chaque fonction au caractère près, sous les noms de modules du fork.

## Tests attendus
| Cas | Attendu |
|---|---|
| Suite de tests avant et après | mêmes tests, mêmes résultats |
| `git diff -M` de la branche | des renommages et des lignes de chemins, rien d'autre |
| Instance lancée depuis la branche, base existante | toutes les applications répondent, données intactes |
| Commandes du lanceur et variables d'environnement | mêmes noms |
