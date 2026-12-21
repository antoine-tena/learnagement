# learnagement#T-107 · Les bibliothèques du web sont servies par Learnagement
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: in progress — branch feat/t107-vendored-web-libraries, since 2026-12-21
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/web/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21

Leaflet, Chart.js, DHTMLX Gantt, Flowbite, le calendrier et les polices viennent de six sites
extérieurs, certains en version `latest` ou `edge`. Un changement chez eux casse nos pages sans
commit de notre part, et chaque visite leur donne l'adresse IP de l'utilisateur.

## Pistes, à choisir ou à remplacer

- [ ] Versions figées par pnpm et copiées dans l'image, avec empreinte
- [ ] La licence de DHTMLX Gantt permet-elle notre usage ? Sinon, quel remplaçant ?
- [ ] Les tuiles d'OpenStreetMap : direct, relais, ou fond de carte de l'IGN ?

## Files

- `app/web/views/layouts/` — edit
- `app/web/views/dashboard/mobility/` — edit
- `app/web/views/dashboard/curriculum/module_dependencies/view.php` — edit

## Done when

Le web fonctionne sans accès à Internet, tuiles de carte à part ; aucune adresse de CDN dans
`app/web/`.
