# learnagement#T-198 · La comparaison des maquettes ne dépend plus d'une année
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: in progress — branch feat/t110-t198-ade-import, since 2026-12-22
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/importers/scripts/matching_26_27/`, `app/importers/src/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21, suite de learnagement#T-62 et learnagement#T-85

Le dossier porte l'année dans son nom et ses scripts se lancent un par un, à la main. En septembre,
quelqu'un le copiera sous un autre nom.

## Pistes, à choisir ou à remplacer

- [ ] Une commande du paquet, l'année en paramètre
- [ ] Ses résultats vont à learnagement#T-141 plutôt que dans des images
- [ ] Garder les noms des étudiants auteurs

## Files

- `app/importers/scripts/matching_26_27/README.md` — source of truth de la méthode
- `app/importers/src/learnagement_scraping/cli.py` — edit

## Done when

La même commande donne les mêmes écarts qu'aujourd'hui pour 26-27, et tourne sur une autre année.
