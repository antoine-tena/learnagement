# learnagement#T-48 · Phase C : découper et bien nommer, domaine par domaine

> ⚠ **Pas sûr qu'il faille le faire.** Reprise d'une session en pause (`2a8355cb-cc16-4ed0-9ccd-f0d6c3eb36fd`),
> retirée le 2026-12-13 ; à confirmer avec l'utilisateur avant de commencer.
>
> Étape tableaux de bord portée sur `refactor/t48-dashboards-domains-rebased` (2026-12-21) : les 21
> commits de `refactor/t48-dashboards-domains` ont été reportés sur `develop` en conservant tous
> les correctifs récents (`b76a3454` déconnexion Dash, `e2a1e936` isolation des tests, `T-71`
> doublons de numéro de personne, `T-78` vides/403 sur pages Dash & APC, `T-83` auth/logout OIDC),
> plus la mise à jour de `test_apc_empty_and_403.py`, `tests/integration/test_http_contract_sources.py`
> et des documentations (`CLAUDE.md`, README, contrats).

- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: in-progress — dashboards domaines portés sur `refactor/t48-dashboards-domains-rebased` (`learnagement#T-47` clos le 2026-11-18)
- **Opened**: 2026-11-17
- **Effort**: L · **Owner**: — · **Due**: —
- **Origin**: architecture cible (`docs/architecture.md`)

Chaque application prend le même rythme : `core/`, puis un dossier par domaine du glossaire
(`docs/glossary.md`). Un domaine par série de commits : on découpe et on renomme sans changer le
comportement, les tests passent avant et après. Regroupe learnagement#T-11, learnagement#T-29, learnagement#T-31, learnagement#T-27 et learnagement#T-21.

- [ ] API : un paquet par domaine (`api.py`, `services.py`, `schemas.py`, `queries.py`,
  `tests/`) ; `core/` pour la configuration, la base, l'authentification et les droits
- [x] Web : une page par dossier (`view.php`, `actions.php`, `js/`, `style.css`), rangée par domaine
- [~] Tableaux de bord : un dossier par domaine, un fichier par rôle, sans préfixe `appNN_`/`apc20_`.
  Fait sur `refactor/t48-dashboards-domains-rebased` (clés d'URL `app10_administratif`, `apc20_hub`…
  inchangées) : `pages/attendance/`, `competencies/`, `curriculum/`, `deliverables/`, `grades/`,
  `internships/`, `people/`, `teaching_load/`, et `apc_dash/` sans préfixes `apc20_`/`app_`
  (`metier_erreur_layout`, alias `reseaupolytech_tools`, commentaire `kpi`).
  Reste : `pages/checks_administratif/` (`app14_administratif`, `checks_tools.py` — domaine absent
  du glossaire, non déplacé pour ne pas casser `T-71`) et `pages/dependances_new.py` (`app11_new`,
  en attente de suppression dans `learnagement#T-49`, avec réexports temporaires dans
  `pages/__init__.py`).
- [ ] Les noms du glossaire appliqués au code, sans toucher aux tables ni aux routes publiées
- [ ] La fabrique de routes déclare un schéma de réponse par requête
