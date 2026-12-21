# learnagement#T-177 · Des données fictives pleines de cas difficiles
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `launcher/fake_data/` ; migration non ; contrat d'API non
- **Origin**: idée, 2026-12-21, suite de learnagement#T-51

Le jeu fictif est trop sage. Les pages cassent sur le redoublant, l'étudiant sans promo, le nom avec
apostrophe, le module sans responsable.

## Pistes, à choisir ou à remplacer

- [ ] Une liste de « personnages », chacun nommé d'après son cas, retrouvables dans les tests
- [ ] Remplir ce qui manque : rendus, polypoints, compétences évaluées, entreprises
- [ ] Toujours identique pour une même graine

## Files

- `launcher/fake_data/people.py` — edit
- `launcher/fake_data/activities.py` — edit
- `launcher/tests/test_fake_data.py` — test

## Done when

Douze cas difficiles existent, le parcours de toutes les pages les visite, et chaque page cassée
trouvée a son ticket.
