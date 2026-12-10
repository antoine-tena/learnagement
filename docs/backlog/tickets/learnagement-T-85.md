# learnagement#T-85 · La comparaison maquette / emploi du temps et les imports en Rust
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-10
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `app/importers/` (module Rust, `scripts/matching_26_27/`, `scripts/ical2json_lib/`), son `Containerfile`, CI ; migration non ; contrat d'API non
- **Origin**: réponse de Flavien du 2026-12-09 : « Je valide » à la question f) ; décidé le 2026-12-09 : on le fait sans mesurer d'abord

Un module Rust appelé depuis Python (PyO3, construit par `maturin`), pour les parties de calcul :
lecture des `.ics` et rapprochement avec la maquette et les heures saisies.

- [ ] Des tests de référence en Python sur des fichiers d'exemple (sorties figées) **avant** de
      réécrire : le module Rust doit rendre exactement les mêmes
- [ ] Le module dans `app/importers/`, la même interface Python, les mêmes commandes
- [ ] Construit dans l'image et en CI ; un poste d'étudiant sans Rust installe une roue construite
- [ ] La règle des accès à la base ne change pas : les imports écrivent comme aujourd'hui
