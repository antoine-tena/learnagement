# learnagement#T-108 · Tailwind est compilé, plus calculé dans le navigateur
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/web/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21

Les pages chargent `@tailwindcss/browser@4`, prévu pour essayer : le navigateur recalcule les styles
à chaque page, avec un éclair sans style.

## Pistes, à choisir ou à remplacer

- [ ] Compiler dans la construction de l'image, et à la volée en dev
- [ ] Mesurer avant et après sur un téléphone moyen
- [ ] Aller avec learnagement#T-107, ou juste avant

## Files

- `app/web/views/layouts/global.php` — edit
- `app/web/Containerfile` — edit
- `app/web/theme/theme/` — source of truth des couleurs

## Done when

Un seul fichier CSS servi, l'apparence inchangée sur les captures, le script du navigateur retiré.
