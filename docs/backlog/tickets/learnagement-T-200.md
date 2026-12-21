# learnagement#T-200 · L'affectation de mobilité prend les quotas de la bonne année
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: in progress — branch feat/t109-t200-grades-quotas, since 2026-12-21
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/web/scripts/mobility-admin/`, `app/api/domains/lnm_mobility_assignment/` ; migration non ; contrat d'API oui (année obligatoire)
- **Origin**: vu en faisant learnagement#T-102

Le lancement de l'affectation n'envoie pas `annee_scolaire` : l'API prend `2025-2026`, sa valeur par
défaut, même si les quotas saisis à l'écran sont ceux d'une autre année.

- [ ] Reproduire : des quotas différents sur deux années, puis un lancement
- [ ] Une seule source pour l'année scolaire courante, calculée en heure de Paris
- [ ] La page l'envoie ; l'API la refuse absente ou mal formée au lieu d'en supposer une

## Files
- `app/api/domains/lnm_mobility_assignment/schemas.py` : edit, la valeur par défaut
- `app/web/scripts/mobility-admin/assignment.js` : edit, le lancement
- `app/web/scripts/mobility-admin/quotas.js` : source of truth de l'année affichée

## Done when
Avec 1 place en 2025-2026 et 3 en 2026-2027, une affectation lancée pour 2026-2027 en utilise 3 ;
sans année, l'API répond 422.
