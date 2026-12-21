# learnagement#T-153 · Les pages des étudiants tiennent sur un téléphone
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/web/views/`, `app/dashboards/` ; migration non ; contrat d'API non
- **Origin**: idée, 2026-12-21

Les étudiants ont leur téléphone en main, et rien ne dit que les pages y sont lisibles : aucun test
ne les ouvre en petit écran.

## Pistes, à choisir ou à remplacer

- [ ] Une capture de chaque page à 390 pixels de large, et la liste de ce qui casse
- [ ] Les tableaux larges et le diagramme de Gantt demandent une autre présentation, pas un
      rétrécissement
- [ ] Installer l'application sur l'écran d'accueil : utile, ou gadget ?

## Files

- `tests/e2e/walkthrough.py` — edit, un second format d'écran
- `app/web/components/sidebar.php` — edit

## Done when

Aucun défilement horizontal sur les pages des étudiants à 390 pixels.
