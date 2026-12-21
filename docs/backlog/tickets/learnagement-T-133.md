# learnagement#T-133 · Voir venir les semaines trop chargées
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/api/domains/`, `app/dashboards/pages/teaching_load/` ; migration non ; contrat d'API oui
- **Origin**: idée, 2026-12-21, à partir de `GET /etudiants/{id}/load`

Chaque enseignant fixe ses dates sans voir celles des autres. Learnagement a les séances, les rendus
et les heures de travail personnel prévues : il peut montrer la semaine où tout tombe.

## Pistes, à choisir ou à remplacer

- [ ] Une bande par semaine et par promo, du clair au foncé
- [ ] Compter les heures de séance, les rendus, les examens et le travail personnel : avec quels
      poids ?
- [ ] Un avertissement au moment de choisir la date, pas un interdit

## Files

- `app/dashboards/pages/teaching_load/student.py` — edit
- `launcher/fake_data/activities.py` — edit, une semaine surchargée

## Done when

La semaine surchargée du jeu fictif ressort au premier coup d'œil, et l'enseignant la voit avant de
valider une date.
