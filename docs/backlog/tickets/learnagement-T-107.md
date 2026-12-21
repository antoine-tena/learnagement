# learnagement#T-107 · Les bibliothèques du web sont servies par Learnagement
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: blocked — waiting for la décision sur Google Maps (voir « Reste »)
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/web/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21

Leaflet, Chart.js, DHTMLX Gantt, Flowbite, le calendrier et les polices viennent de six sites
extérieurs, certains en version `latest` ou `edge`. Un changement chez eux casse nos pages sans
commit de notre part, et chaque visite leur donne l'adresse IP de l'utilisateur.

## Pistes, à choisir ou à remplacer

- [x] Versions figées par pnpm et copiées dans l'image, avec empreinte : `app/web/package.json`,
      `container/web-libraries.json`, servies sous `/lib/` avec un cache d'un an
- [x] La licence de DHTMLX Gantt permet-elle notre usage ? Oui : l'édition servie (10.1.2) est la
      MIT, compatible avec la GPL du dépôt
- [x] Les tuiles d'OpenStreetMap : en direct, avec leur attribution

## Reste

- [ ] Google Maps (photos et Street View des deux cartes de mobilité) reste chargé depuis Google
      quand `GOOGLE_MAPS_API_KEY` est renseignée : il ne peut pas être copié. Le garder comme
      seconde adresse extérieure permise, ou le retirer ?

## Files

- `app/web/views/layouts/` — edit
- `app/web/views/dashboard/mobility/` — edit
- `app/web/views/dashboard/curriculum/module_dependencies/view.php` — edit

## Done when

Le web fonctionne sans accès à Internet, tuiles de carte à part ; aucune adresse de CDN dans
`app/web/`.
