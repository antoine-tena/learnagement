# learnagement#T-86 · L'emploi du temps relu chaque nuit depuis les liens iCal d'ADE
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-10
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `app/importers/`, `deploy/compose/` (tâche planifiée), `deploy/env.*` ; migration non ; contrat d'API non
- **Origin**: réponse de Flavien du 2026-12-09 : il utilise déjà l'export iCal d'ADE, le lien se récupère dans l'interface web ; tout autre accès est illusoire

`ical2json.py fetch <URL>` lit déjà un lien, à la main.

- [ ] La liste des liens par filière dans un fichier hors du dépôt : chaque lien porte un jeton,
      c'est un secret ([SECRETS]), jamais dans un log
- [ ] Une commande qui relit tous les liens et garde un instantané par changement
- [ ] Planifiée la nuit ; un lien mort ou vide alerte (learnagement#T-70) sans effacer les données
      de la veille
- [ ] Une file de tâches n'est pas nécessaire (Flavien : « pas critique » ; learnagement#T-52)
