# learnagement#T-158 · Des adresses de routes cohérentes, et une version
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/api/`, `app/web/`, `app/dashboards/`, `lab/` ; migration non ; contrat d'API oui
- **Origin**: relecture de `openapi.json`, 2026-12-21

`/enseignant/` et `/enseignants/`, `/module/` et `/modules/`, `/competence_big`, `/m2c3`, `/acp_kpi`
(pour APC) : on devine mal une route. `docs/architecture.md` prévoit `/api/v2/` pour un changement
incompatible, mais il n'y a pas de v1.

## Pistes, à choisir ou à remplacer

- [ ] Décider la règle d'abord, en une page
- [ ] Garder les anciennes adresses un an, avec un avertissement, et compter qui les appelle encore
- [ ] Un étudiant doit pouvoir deviner une route d'après le glossaire

## Files

- `docs/glossary.md` — source of truth des mots
- `app/api/domains/` — edit

## Done when

La règle est écrite, un domaine l'applique, et ses anciennes adresses répondent toujours.
