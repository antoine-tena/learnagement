# learnagement#T-181 · Revenir à la version d'avant en une commande
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `launcher/`, `docs/prod.md` ; migration non ; contrat d'API non
- **Origin**: idée, 2026-12-21

Si une mise à jour casse la production, le retour en arrière est à inventer sous pression.

## Pistes, à choisir ou à remplacer

- [ ] Le code revient facilement ; la base, non : que faire quand une migration est déjà passée ?
- [ ] La règle à tenir : une migration laisse toujours tourner la version précédente
- [ ] Une sauvegarde automatique juste avant chaque mise à jour
- [ ] Dépend de learnagement#T-180

## Files

- `launcher/cli_extra.py` — edit
- `docs/prod.md` — edit

## Done when

Sur une instance jetable, une version volontairement cassée est annulée en moins de cinq minutes,
sans perte de données.
