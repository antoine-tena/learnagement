# learnagement#T-197 · Montrer d'où vient chaque chiffre
- **Type**: idea
- **Priority**: ⚪ background
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/api/system/access_auth/`, `app/dashboards/` ; migration non ; contrat d'API non
- **Origin**: mail de Flavien du 2026-12-09, réponse b) : « data linéage prédictif »

L'API sait déjà extraire les tables et colonnes de ses requêtes (`sqlglot_lineage.py`), et rend un
arbre que personne ne regarde. C'est le début de ce que Flavien veut.

## Pistes, à choisir ou à remplacer

- [ ] Deux questions à rendre visibles : « qui peut voir cette colonne ? » et « que casse-t-on en la
      changeant ? »
- [ ] Demander à Flavien ce que « prédictif » veut dire pour lui, avec le format attendu
      (learnagement#T-84)

## Files

- `app/api/system/access_auth/sqlglot_lineage.py` — source of truth

## Done when

Choisir `LNM_etudiant.mail` montre les routes qui le lisent et les profils qui y ont accès, vérifié
à la main.
