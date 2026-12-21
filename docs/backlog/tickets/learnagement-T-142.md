# learnagement#T-142 · Repérer les conflits d'emploi du temps
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/api/system/check/`, `app/dashboards/pages/checks_administratif/` ; migration non ; contrat d'API oui
- **Origin**: idée, 2026-12-21

Rien ne signale qu'un enseignant a deux séances à la même heure, ni qu'un groupe est attendu à deux
endroits.

## Pistes, à choisir ou à remplacer

- [ ] Un contrôle de plus dans la famille `check`, avec le même affichage
- [ ] La durée d'une séance est-elle connue partout ? `CLASS_session` n'a qu'une date de début
- [ ] Prévenir quand ADE déplace une séance et crée le conflit

## Files

- `app/api/system/check/requests_base.py` — edit
- `app/api/tests/test_check_routes.py` — test

## Done when

Un double cours fictif, pour un enseignant puis pour un groupe, est signalé ; deux séances qui se
suivent ne le sont pas.
