# learnagement#T-201 · La fiche d'une séance n'interprète plus le texte de l'agenda
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/web/scripts/home/` ; migration non ; contrat d'API non
- **Origin**: vu en faisant learnagement#T-107

TOAST UI Calendar 2.1.3, sans nouvelle version depuis 2022, embarque DOMPurify 2.3.8, qui a des
failles connues (CVE-2024-48910). La fiche ouverte au clic y fait passer le texte venu de l'agenda,
donc de l'extérieur.

- [ ] Test : une séance dont le titre, le lieu et la description contiennent `<b>test</b>` affiche
      ces caractères tels quels, dans la grille et dans la fiche
- [ ] Échapper ces trois champs dans les modèles de la fiche, comme `eventTemplate` le fait déjà
- [ ] Comparer un remplaçant maintenu et écrire la recommandation ici, sans remplacer

## Files
- `app/web/scripts/home/calendar.js` : edit

## Done when
Aucun texte de l'agenda n'arrive non échappé à la bibliothèque, un test le garde.
