# learnagement#T-152 · Une application utilisable par tous
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/web/`, `app/dashboards/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21 : presque aucun attribut `aria`, aucune déclaration d'accessibilité

Un service en ligne d'une université doit être accessible et publier une déclaration (référentiel
RGAA). Ici, plusieurs pages ne se parcourent sans doute pas au clavier, et le texte de 10 à 12
pixels est partout.

## Pistes, à choisir ou à remplacer

- [ ] Commencer par essayer : clavier seul, puis lecteur d'écran, sur les dix pages les plus
      utilisées
- [ ] Un contrôle automatique dans le parcours de bout en bout (axe) ; il ne voit qu'une partie des
      défauts
- [ ] Les graphiques : un tableau équivalent à côté
- [ ] La mission handicap de l'université peut-elle faire tester par des personnes concernées ?

## Files

- `app/web/components/` — edit, corriger une fois pour toutes les pages
- `tests/e2e/walkthrough.py` — edit

## Done when

Les dix pages passent le contrôle automatique et se parcourent au clavier ; la déclaration est
publiée, honnête sur ce qui reste.
