# learnagement#T-49 · Phase D : réécrire le code qui doit l'être

> ⚠ **Pas sûr qu'il faille le faire.** Reprise d'une session en pause (`2a8355cb-cc16-4ed0-9ccd-f0d6c3eb36fd`),
> retirée le 2026-12-13 ; à confirmer avec l'utilisateur avant de commencer.
>
> Étape suivante notée alors (« T-49c ») : sur `refactor/t49-sql-dead-code`, créer le worktree, fusionner
> `develop`, résoudre les conflits de la V0.5.0 (learnagement#T-93), lancer les tests, fusionner. Ensuite
> seulement, la suite de learnagement#T-48.
>
> Constaté le 2026-12-13 : la branche a 4 commits absents de `develop`, et 138 de retard.

- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-11-17
- **Effort**: L · **Owner**: — · **Due**: —
- **Origin**: architecture cible (`docs/architecture.md`), lecture du code, 2026-11-17

Seulement ce que le découpage ne suffit pas à rendre lisible : des tests qui figent le comportement
actuel d'abord, puis la réécriture. Le plus simple après learnagement#T-48 ; le SQL et le code mort peuvent
partir avant.

- [x] `mobility-admin.php` (2 953 lignes) : le JS en modules (indicateurs, tableau, filtres, exports)
- [x] `mobility-map.php` et `mobility-map_open.php` (31 lignes de différence) : une seule page
- [x] Les routes de plus de 100 lignes de la mobilité et des maquettes : route, service, requêtes
- [x] Le SQL assemblé à la main (9 endroits, dont `lnm_university.py`, `lnm_calendar.py`,
  `init.py`) : des paramètres liés ([ORM])
- [x] Le vieux code commenté (`api/dependencies.py`, `auth/authenticate_cas.py`…),
  `views/dashboard/test.php` et `app11_dag_dependance_new.py` : supprimés
- [x] Le scraping n'écrit plus en base : il passe par des routes d'import de l'API
