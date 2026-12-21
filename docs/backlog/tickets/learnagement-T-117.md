# learnagement#T-117 · Un environnement de recette
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `launcher/config.py`, `deploy/env.*`, `docs/prod.md` ; migration non ; contrat d'API non
- **Origin**: mail de Flavien du 2026-12-11 (« 2 pré-prod de test recette à lancer »), croisé avec `docs/architecture.md`

Flavien monte ses pré-productions à la main, et l'architecture promet d'afficher les projets du lab
« sur l'instance de recette ». Le lanceur ne connaît que `dev`, `monitoring`, `ia` et `prod`.

## Pistes, à choisir ou à remplacer

- [ ] La configuration de production, avec le jeu fictif et un bandeau « recette » visible
- [ ] Aucun mail vers de vraies personnes, aucune donnée réelle
- [ ] Le parcours de toutes les pages (learnagement#T-79) lancé dessus après chaque déploiement
- [ ] Demander à Flavien ce qu'il vérifie à la main aujourd'hui : c'est le cahier de recette

## Files

- `launcher/config.py` — edit
- `deploy/env.prod` — source of truth des réglages de production
- `tests/e2e/` — source of truth du parcours

## Done when

`start --env recette` donne une instance semblable à la production, remplie de données fictives, et
une commande dit si la recette passe.
