# learnagement#T-147 · Savoir qui a changé quoi
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `database/migrations/`, `app/api/db/`, `app/api/domains/` ; migration oui ; contrat d'API oui (lecture)
- **Origin**: relecture du code, 2026-12-21 : aucune trace des modifications

Un stage supprimé, une heure de module changée, une affectation modifiée : rien ne dit par qui ni
quand. En cas d'erreur ou de contestation, il ne reste que les sauvegardes.

## Pistes, à choisir ou à remplacer

- [ ] Au même endroit que l'écriture, dans la même transaction : un déclencheur ne connaît pas
      l'utilisateur
- [ ] Noter l'identifiant, l'action, l'objet, avant et après ; pour une donnée personnelle, le nom
      du champ sans sa valeur
- [ ] Combien de temps le garder (learnagement#T-73) ?
- [ ] Un onglet « historique » sur la fiche concernée, avant un grand journal

## Files

- `app/api/db/connection.py` — source of truth des transactions
- `docs/legal/conservation.md` — edit

## Done when

Modifier un stage fictif laisse une ligne exacte ; une écriture annulée n'en laisse aucune ; une
nouvelle route d'écriture sans trace fait échouer un test.
