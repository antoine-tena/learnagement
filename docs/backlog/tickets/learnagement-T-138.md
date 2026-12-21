# learnagement#T-138 · Dire clairement à un étudiant qu'il n'a pas de place en mobilité
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: to verify — texte à relire avec les relations internationales (`mobility_map.unassigned_*` dans `app/web/locales/`)
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/web/scripts/mobility-map/`, `app/web/views/dashboard/mobility/map/` ; migration non ; contrat d'API non
- **Origin**: `docs/mobility/roadmap.md`, point 2

Un étudiant sans affectation voit la page de réponse sans bouton ni explication.

## Pistes, à choisir ou à remplacer

- [x] Un message humain : ce qui s'est passé, qui contacter, ce qui reste possible
- [x] Montrer les places encore libres ? Non : le message ne les montre pas, et les quotas de la
      filière sont masqués à cet étudiant
- [ ] Le texte est à relire avec les relations internationales

## Files

- `app/web/scripts/mobility-map/wishes.js` — edit
- `app/web/views/dashboard/mobility/map/view.php` — edit

## Done when

Le compte fictif non affecté voit ce message ; un compte affecté et un compte sans vœu ne le voient
pas.
