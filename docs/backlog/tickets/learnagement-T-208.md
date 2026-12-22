# learnagement#T-208 · L'emploi du temps d'ADE s'importe seul chaque nuit
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-22
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/importers/`, `app/api/auth/`, `app/api/domains/import_ade/`, `deploy/` ; migration à décider ; contrat d'API oui
- **Origin**: vu en faisant learnagement#T-110

`ade-import` se lance à la main : le jeton d'un administratif expire après quinze minutes.

- [ ] Un jeton de service qui n'ouvre que `POST /import/ade/sessions`, sur le modèle de
      `docs/adr/0001-acces-externe-jeton-service.md` ; refusé partout ailleurs, révocable
- [ ] L'import suit `ical-sync` dans la même tâche de nuit ; un échec prévient par le suivi
- [ ] Les agendas nomment les groupes `IDU-4-A1`, la base `IDU4_TD1` : une table de correspondance
      remplie par une personne, jamais devinée
- [ ] `ical-sync` écrit sans doute un instantané chaque nuit à cause de la ligne « Exporté le » :
      reproduire, puis l'ignorer dans la comparaison

## Files
- `app/importers/src/learnagement_scraping/ade_cli.py` : edit
- `app/importers/src/learnagement_scraping/ical_sync.py` : edit

## Done when
Sur le jeu fictif, la tâche importe sans personne, le jeton reçoit 403 sur toute autre route, et deux
nuits sans changement ne donnent qu'un instantané.
