# learnagement#T-166 · Un schéma de la base toujours à jour
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `docs/db/`, `launcher/`, `.github/workflows/ci.yml` ; migration non ; contrat d'API non
- **Origin**: idée, 2026-12-21, à partir de la commande `structuredb`

Plus de cinquante tables, et le premier besoin d'un nouvel arrivant est de les voir. Un dessin fait
à la main serait faux au bout d'une semaine.

## Pistes, à choisir ou à remplacer

- [ ] Un diagramme par domaine, produit après les migrations
- [ ] Chaque table avec une phrase : elle vient des commentaires de la base, à compléter
- [ ] Mermaid s'affiche directement sur GitHub

## Files

- `launcher/db.py` — source of truth de l'extraction
- `docs/db/README.md` — edit

## Done when

Une commande régénère les diagrammes, et la CI signale un schéma changé sans eux.
