# learnagement#T-188 · Les photos du trombinoscope demandent l'accord
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/web/views/dashboard/people/directory/`, `docs/legal/annuaire.md` ; migration à décider ; contrat d'API à décider
- **Origin**: relecture du code, 2026-12-21

L'annuaire devine l'adresse de la photo à partir du nom et du prénom. Deux homonymes ont la même
photo, et qui connaît un nom peut essayer l'adresse sans passer par Learnagement.

## Pistes, à choisir ou à remplacer

- [ ] D'où viennent ces photos en production, et sous quel accord ?
- [ ] Une photo déposée par la personne, retirable à tout moment, sinon ses initiales
- [ ] Le texte lu à la place de l'image est aujourd'hui un nom de fichier

## Files

- `app/web/views/dashboard/people/directory/view.php` — edit
- `docs/legal/annuaire.md` — edit

## Done when

Sans accord, aucune photo ; l'adresse d'une photo ne se devine pas depuis un nom.
