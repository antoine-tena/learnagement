# learnagement#T-194 · Savoir ce que font les branches des étudiants
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: in progress — branch feat/t194-student-branches, since 2026-12-21
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `launcher/` ou `.github/scripts/` ; migration non ; contrat d'API non
- **Origin**: croisement du 2026-12-21 : deux branches actives découvertes par hasard

`feature/orchestration` a avancé de treize commits et `feature/visu_stage` est née sans que le fork
le voie. Le travail d'un étudiant se perd ainsi, ou se refait.

## Pistes, à choisir ou à remplacer

- [ ] Une liste régulière : branche, auteur, dernier commit, déjà repris ou non, conflits avec les
      nôtres
- [ ] Signaler tôt un numéro de migration déjà pris ou un fichier déplacé
- [ ] Lire seulement ; écrire à un étudiant reste un geste humain

## Files

- `.github/scripts/pr-report.sh` — source of truth du style de rapport

## Done when

La commande retrouve ces deux branches et ce qui n'est pas repris, et ne signale plus celles déjà
traitées.
