# learnagement#T-80 · Un visiteur anonyme casse Dash, sur le dev de Flavien
- **Type**: bug
- **Priority**: 🔴 critical
- **Status**: blocked — waiting for the user's agreement before opening a PR
- **Opened**: 2026-12-10
- **Effort**: XS · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet low
- **Touches**: dépôt de Flavien, `origin/dev` : `front_DashPlotly/main.py` et son test ; rien dans le fork ; migration non ; contrat d'API non
- **Origin**: essai du 2026-12-10, reproduit sur le fork ; même code sur `origin/dev` (09c545f6, `check_auth_token`)

Sans jeton, `check_auth_token` remplace `app.layout`, la page commune à tous les utilisateurs du
processus : après une seule visite anonyme, des utilisateurs connectés reçoivent « No Token »,
jusqu'au redémarrage. `origin/main` n'a pas ce code. Corrigé sur le fork (f345616f).

- [ ] Branche `bugfix/dash-shared-layout` depuis `origin/dev` ; porter le correctif et
      `app/dashboards/tests/test_shared_layout.py`
- [ ] Pousser sur le fork ; la PR vers `FlavienVernier/learnagement` `dev` seulement après
      l'accord de l'utilisateur
