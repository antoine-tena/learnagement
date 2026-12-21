# learnagement#T-99 · L'agenda personnel ne passe plus par corsproxy.io
- **Type**: bug
- **Priority**: 🔴 critical
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/web/views/dashboard/home/`, `app/api/domains/lnm_calendar.py`, `app/web/container/` ; migration non ; contrat d'API oui (route ajoutée)
- **Origin**: relecture du code, 2026-12-21

L'accueil lit l'agenda de chacun par `fetch("https://corsproxy.io/?<url>")`. Le lien iCal d'ADE, qui
vaut un mot de passe, et l'emploi du temps partent donc chez un tiers à chaque ouverture de la page.
L'adresse est aussi écrite sans échappement dans le JavaScript (`"<?= $agenda['url'] ?>"`), et les
événements sont affichés avec `console.log`.

## Pistes, à choisir ou à remplacer

- [ ] L'API lit le lien elle-même et rend des événements déjà analysés (l'analyse iCal existe dans
      `app/importers/`)
- [ ] N'accepter que les hôtes attendus (ADE, université) : sans cela, l'API irait chercher
      n'importe quelle adresse interne
- [ ] Garder une copie courte, pour ne pas interroger ADE à chaque page
- [ ] Faut-il demander aux utilisateurs de régénérer leur lien ADE, déjà passé par ce tiers ? À
      poser à Flavien

## Files

- `app/web/views/dashboard/home/view.php` — edit, l'appel et l'affichage
- `app/api/domains/lnm_calendar.py` — edit, les liens enregistrés
- `app/importers/src/learnagement_scraping/ical_parser.py` — source of truth de l'analyse iCal

## Done when

Plus aucune requête vers `corsproxy.io`, l'hôte est retiré des deux en-têtes CSP ; un lien vers
`http://127.0.0.1` ou un hôte inconnu est refusé par un test ; le lien n'apparaît dans aucun
journal.
