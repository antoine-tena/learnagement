# learnagement#T-139 · Expliquer une affectation de mobilité
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/api/domains/lnm_mobility_assignment/`, `app/web/scripts/mobility-map/` ; migration à décider ; contrat d'API oui
- **Origin**: idée, 2026-12-21, à partir de `algorithm.py`

L'algorithme décide d'un semestre de vie, et l'étudiant ne voit que le résultat. Un organisme public
doit pouvoir expliquer une décision prise par un calcul.

## Pistes, à choisir ou à remplacer

- [ ] Pour chaque vœu : accepté, plus de place, quota de la filière atteint, spécialité complète
- [ ] Jamais le rang ni la note d'un autre étudiant
- [ ] Garder la raison au moment du calcul, sans la reconstruire après
- [ ] Une page publique qui explique la règle, avec un exemple

## Files

- `app/api/domains/lnm_mobility_assignment/algorithm.py` — edit
- `docs/mobility/technical.md` — edit

## Done when

Chaque vœu refusé du jeu fictif a une raison exacte, vérifiée à la main sur trois cas.
