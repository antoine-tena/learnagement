# learnagement#T-180 · La production tire des images déjà construites
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `.github/workflows/`, `launcher/`, `deploy/`, `docs/prod.md` ; migration non ; contrat d'API non
- **Origin**: README (« chaque démarrage reconstruit les images »)

Le serveur de production, déjà chargé, reconstruit tout à chaque démarrage. C'est lent, cela demande
Internet, et l'image lancée n'est pas celle qui a été testée.

## Pistes, à choisir ou à remplacer

- [ ] Construire une fois en CI, publier, puis le serveur tire une version précise
- [ ] Où publier : le registre de GitHub, ou la forge de l'université ?
- [ ] Garder la construction sur place comme secours
- [ ] C'est ce qui rend learnagement#T-181 possible

## Files

- `launcher/compose.py` — edit
- `.github/workflows/ci.yml` — edit

## Done when

Une version démarre sur une machine sans outil de construction, et l'empreinte de l'image est celle
de la CI.
