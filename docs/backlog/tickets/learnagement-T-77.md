# learnagement#T-77 · Les routes de l'API en erreur 500 sur une vraie base
- **Type**: bug
- **Priority**: 🔴 critical
- **Status**: todo
- **Opened**: 2026-12-10
- **Effort**: S · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `app/api/system/check/`, `app/api/system/access_auth/`, `app/api/system/tools.py`, `app/api/domains/lnm_etudiant/students_list.py`, leurs tests ; migration non ; contrat d'API non
- **Origin**: parcours des pages dans un navigateur, instance jetable, jeu fictif, 2026-12-10

Les tests de l'API passent sans base : ces routes répondent 500 dès qu'on les appelle pour de vrai.

Cassées par le fork (elles marchent sur `origin/dev`) :

- [ ] `GET /enseignant_sans_cours`, `GET /module_sans_unite_d_enseignement` et
      `maquette_vs_sequencage_by_id_resp` : la requête est cherchée sous le nom de la fonction
      (`inspect.currentframe()`), renommée lors de la découpe (e9e912e6), pas la clé. Nommer la
      requête explicitement, sans passer par le nom de la fonction
- [ ] `GET /access_auth` et `/access_auth_tree_sqlglot` : `get_all_requests(package_name="user")`,
      paquet devenu `domains/`. Vérifier aussi qu'elles retrouvent bien **toutes** les requêtes
      (les variables ont pu changer de nom) : c'est l'extraction des droits que Flavien veut pour
      son lignage de données (learnagement#T-84)

Partagée avec `origin/dev` :

- [ ] `GET /etudiants/absences` : `current_user.mmain_role` au lieu de `main_role`. La corriger
      ouvre deux filtres jamais exécutés : tester que chacun ne rend que le périmètre permis

## Tests attendus
| Cas | Attendu |
|---|---|
| Chaque route qui tire une requête d'un dictionnaire | la clé existe (test qui parcourt toutes les routes) |
| `GET /access_auth`, administratif | 200, des requêtes de chaque domaine |
| Enseignant, `GET /etudiants/absences?id_enseignant=<lui>` | 200, ses seuls modules |
| Enseignant, `id_enseignant=<un autre>` | aucune absence d'un module qui n'est pas le sien, ou 403 |
| Étudiant, `GET /etudiants/absences` | comme aujourd'hui côté droits, jamais 500 |
