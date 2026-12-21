# learnagement#T-170 · Répéter chaque migration avant la production
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `launcher/`, `docs/prod.md`, `.github/workflows/ci.yml` ; migration non ; contrat d'API non
- **Origin**: learnagement#T-71 : trois défauts trouvés seulement en essayant sur une vraie base

Les migrations sont testées sur une base neuve. Les défauts viennent des données déjà là : doublons,
clés étrangères, volumes.

## Pistes, à choisir ou à remplacer

- [ ] En CI : la base de la dernière version livrée, remplie du jeu fictif, puis migrée
- [ ] Chez Flavien : une commande qui restaure la dernière sauvegarde à côté, migre, compare, efface
- [ ] Donner la durée : elle fixe la coupure à annoncer

## Files

- `launcher/backup_restore.py` — source of truth de la restauration
- `launcher/flyway.py` — source of truth des migrations

## Done when

Une migration volontairement cassée sur des données existantes fait échouer la CI, et la répétition
locale laisse la vraie base intacte.
