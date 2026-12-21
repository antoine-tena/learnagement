# learnagement#T-206 · Le quota de mobilité ne révèle plus la filière d'un autre
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: in progress — branch fix/mobility-quota-grades-rank, since 2026-12-22
- **Opened**: 2026-12-21
- **Effort**: XS · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/api/access_control/`, `app/api/domains/lnm_mobility_assignment/` ; migration non ; contrat d'API oui (403)
- **Origin**: vu en faisant learnagement#T-200

`GET /university/etudiant/{id_etudiant}/quota` est ouverte à tout compte connecté : avec le numéro
d'un autre étudiant, elle donne sa filière.

- [ ] Reproduire, puis réserver la route à l'étudiant lui-même et aux rôles qui gèrent la mobilité
- [ ] Tests attendus : soi-même 200, un autre étudiant 403, relations internationales 200
- [ ] Le signaler dans « Changements d'interface » du README

## Files
- `app/api/access_control/route_rules_domains.py` : edit

## Done when
Un étudiant reçoit 403 pour le numéro d'un autre ; la carte de mobilité marche toujours.
