# learnagement#T-87 · Chez Flavien : absences en erreur et comparaison par responsable figée
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: blocked — waiting for the user's agreement before opening a PR
- **Opened**: 2026-12-10
- **Effort**: S · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: dépôt de Flavien, `origin/dev` : `backend_python/user/LNM_etudiant.py`, `backend_python/system/check.py`, leurs tests ; rien dans le fork ; migration non ; contrat d'API non
- **Origin**: découverts en réparant le fork (learnagement#T-77) ; lus dans `origin/dev` 09c545f6, pas exécutés chez lui

- `GET /etudiants/absences` lit `current_user.mmain_role` : erreur 500 à chaque appel.
- `maquette_vs_sequencage_by_idResp` écrit ses paramètres et sa règle dans le dictionnaire partagé :
  après le premier appel, tous les suivants reçoivent la réponse du premier responsable demandé,
  avec sa règle d'accès, jusqu'au redémarrage.

- [ ] Reproduire d'abord sur `origin/dev`, par les tests du fork portés
      (`app/api/tests/test_students_absences.py`, `test_check_routes.py`)
- [ ] Branche `bugfix/absences-and-sequencing-check` depuis `origin/dev`, mêmes correctifs
- [ ] La PR vers `FlavienVernier/learnagement` `dev` seulement après l'accord de l'utilisateur
