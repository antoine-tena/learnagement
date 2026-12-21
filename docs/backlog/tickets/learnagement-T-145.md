# learnagement#T-145 · Le passage à l'année suivante
- **Type**: idea
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `launcher/` ou `app/api/`, `database/migrations/` ; migration à décider ; contrat d'API à décider
- **Origin**: idée, 2026-12-21, à partir de l'issue 15 et de learnagement#T-73

En septembre, toute la population change de niveau. Aucune commande ne le fait, alors que
l'effacement des anciens dépend de leur date de sortie.

## Pistes, à choisir ou à remplacer

- [ ] Demander à Flavien comment il fait aujourd'hui
- [ ] Passages, redoublements, départs, retours de mobilité, arrivées
- [ ] Un aperçu complet, une validation, puis tout ou rien
- [ ] Remplir la date de fin de scolarité, dont dépend l'anonymisation

## Files

- `launcher/personal_data.py` — source of truth de la date de sortie
- `app/api/domains/student_import/` — source of truth de l'arrivée des étudiants

## Done when

Sur une copie du jeu fictif, le passage de 2026 à 2027 donne les effectifs calculés à la main, et
rejouer la commande ne change rien.
