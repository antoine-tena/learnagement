# learnagement#T-178 · Savoir combien d'utilisateurs la production supporte
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `launcher/perf.py`, `tests/`, `docs/prod.md` ; migration non ; contrat d'API non
- **Origin**: branche `feature/orchestration` (test de charge de mariem) ; Flavien, 2026-11-17 : serveur déjà surchargé

Le jour de l'ouverture des vœux, toute une promo se connecte à la même heure. Personne ne sait si le
serveur tient.

## Pistes, à choisir ou à remplacer

- [ ] Reprendre `load-test.py` de mariem, qui simule déjà des sessions connectées
- [ ] Trois scénarios : rentrée, ouverture des vœux, consultation des notes
- [ ] Jamais contre la vraie production

## Files

- `launcher/perf.py` — edit
- `docs/prod.md` — edit

## Done when

Un chiffre écrit et daté : tant d'utilisateurs en même temps, avant telle limite, sur telle machine.
