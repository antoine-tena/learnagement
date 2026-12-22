# learnagement#T-78 · Les pages de Dash en erreur sur le jeu fictif
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: to verify — contrôle final par le parcours de learnagement#T-79 ; noms de rôles de la base de production à confirmer par Flavien
- **Opened**: 2026-12-10
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet medium
- **Touches**: `app/dashboards/pages/`, `app/dashboards/apc_dash/`, leurs tests ; migration non ; contrat d'API non
- **Origin**: parcours des pages dans un navigateur, instance jetable, jeu fictif `small`, 2026-12-10

Les pages s'ouvrent, mais des callbacks répondent 500. Vu avec les comptes de démonstration :

- étudiant (environnement `dev` seulement) : `app2`, `app4_etudiant` ;
- enseignant : `apc20_hub`, `app11`, `app11_new`, `app4_enseignant`, `app5_enseignant_view` ;
- administratif (`etudes.demo`) : `apc20_hub`, `app10_administratif`, `app3_administratif`.

Dans les journaux : `KeyError: 'promo'`, `KeyError: 'success'` (`/acp_kpi`),
`KeyError: "None of ['id_module', 'code_module'] are in the [columns]"`, et des refus de l'API
(403) que la page ne gère pas. Probable : une réponse vide ou refusée lue comme un tableau plein.
À vérifier page par page.

Une cause trouvée : l'API exige le rôle `responsable_etudes` (comme
`database/open-data/small_set/`), le jeu public de Polytech donne « Responsable études » à
`etudes.demo`. Aucun compte fictif n'a donc les droits du responsable des études (403 sur
`GET /etudiants/absences`).

- [ ] Les comptes fictifs ont les noms de rôles que l'API vérifie (`launcher/fake_data/`) ;
      demander quels noms porte la base de production avant de toucher à l'API

- [x] Une page à la fois : reproduire par un test avec une réponse vide, puis avec un refus
- [x] Une réponse vide affiche « Aucune donnée », un refus le dit : jamais une page muette
- [x] Ce qui vient du jeu fictif trop pauvre (pas de notes ?) se règle dans `launcher/fake_data/`
- [ ] Contrôle final : le parcours de learnagement#T-79 sans aucune réponse 500

## Vérification locale (2026-12-11)
- `app/dashboards/tests/` : 128 passed (dont `test_pages.py` et `test_pages_empty_and_403.py`)
- `launcher/tests/` : 192 passed (dont `test_fake_data*.py`)
- Reste à vérifier : noms de rôles sur la base de production, puis contrôle final par le parcours E2E de learnagement#T-79.

## Vérification locale (2026-12-21)
- `launcher/fake_data/` déjà aligné : `etudes.demo` porte `responsable_etudes`, `entreprises.demo` `responsable_stages`, `international.demo` `relations_internationales`, `scolarite.demo` `Responsable de la scolarité` (`launcher/tests/ -k fake_data` : 19 passed). Confirmation des noms de rôles en base de production toujours requise avant de toucher à l'API.
- Durcissement des cas réponse vide / colonnes manquantes / `None` et refus 403 sur `app11`, `app11_new`, `app5_enseignant_view`, `app10_administratif`, `apc20_competence_ac`, `apc20_poids_modules` (403 non intercepté), `apc20_ens_data_loader` et ses 4 sous-pages APC.
- Tests ciblés Dash (`test_pages_empty_and_403.py`, `test_apc_empty_and_403.py`, `test_stages_administratif.py`, `test_apc_hub_preview.py`, `test_pages.py`) : 61 passed.
- Suite complète `app/dashboards/tests/` : 153 passed, 5 échecs préexistants d'isolation d'import (`test_dash_session_logout.py`, `test_token_cookie.py`, `test_pages.py::test_own_pages_render[etudiant]`, qui passent tous isolément : 9, 7 et 43 passed).
- Reste à faire : confirmer les noms de rôles en base de production et exécuter le contrôle final E2E de learnagement#T-79.
