# learnagement#T-115 · La carte des stages
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: in progress — branch feat/t111-t115-internships-map, since 2026-12-22
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/api/domains/lnm_etudiant/`, `app/dashboards/pages/internships/`, `database/migrations/` ; migration oui ; contrat d'API oui (routes ajoutées)
- **Origin**: branche `feature/visu_stage` (roa250, 2026-12-13), jamais lancée par son auteur

Une première version existe : coordonnées sur le stage, deux routes, une carte dans Dash. Elle
contient une faute (`PreventUpdatez`) et sa migration `V0.5.0` porte un numéro déjà pris.

## Pistes, à choisir ou à remplacer

- [ ] Reprendre la branche avec son auteur, dans la structure actuelle
- [ ] Reprendre aussi son correctif : un stage avec tuteur passe aujourd'hui pour « sans tuteur »
      dès qu'une autre colonne est vide (`dropna` dans `data.py`)
- [ ] Trouver les coordonnées depuis la ville : l'API Adresse de l'État couvre la France, et
      ailleurs ?
- [ ] Ouvrir la carte aux étudiants en recherche ? Alors masquer les villes qui n'ont qu'un ou deux
      stages, qui désignent quelqu'un
- [ ] Un seul composant de carte avec la mobilité ?

## Files

- `app/dashboards/pages/internships/staff/` — edit
- `app/api/domains/lnm_etudiant/student_internships.py` — edit
- `launcher/fake_data/activities.py` — edit, des villes localisées

## Done when

Sur le jeu fictif, la carte montre les stages groupés par ville et compte ceux sans coordonnées ;
les droits par filière sont testés.
