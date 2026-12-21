# learnagement#T-146 · Exporter n'importe quel tableau
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/dashboards/`, `app/web/components/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21 : seules deux pages de Dash téléchargent un fichier

Les administratifs travaillent dans un tableur. Presque toutes les pages les obligent à recopier.

## Pistes, à choisir ou à remplacer

- [ ] Un seul composant de tableau : tri, filtre, export, le même partout
- [ ] Un CSV qu'Excel en français ouvre sans abîmer les accents
- [ ] Neutraliser les cellules qui commencent par `=` : un nom ne doit pas devenir une formule
- [ ] Un export de données personnelles laisse-t-il une trace (learnagement#T-147) ?

## Files

- `app/dashboards/pages/curriculum/staff/rendering.py` — source of truth de l'export existant

## Done when

Cinq tableaux choisis s'exportent, accents et dates corrects dans Excel et LibreOffice.
