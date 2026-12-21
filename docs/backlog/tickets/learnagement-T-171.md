# learnagement#T-171 · Une sauvegarde prouvée chaque mois
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `deploy/backup/`, `launcher/`, `docs/prod.md` ; migration non ; contrat d'API non
- **Origin**: idée, 2026-12-21, suite de learnagement#T-97

`restic check` prouve que les fichiers sont lisibles, pas que Learnagement redémarre avec. Une
restauration jamais essayée est un espoir.

## Pistes, à choisir ou à remplacer

- [ ] Restaurer seul dans une base jetable, compter les lignes de quelques tables, effacer
- [ ] Prévenir par le suivi de production si l'essai échoue ou n'a pas eu lieu
- [ ] Écrire combien de temps prend une vraie restauration

## Files

- `deploy/backup/backup.sh` — edit
- `launcher/backup_restore.py` — source of truth

## Done when

L'essai mensuel tourne sans personne, une sauvegarde abîmée exprès le fait échouer, et aucune copie
des données ne reste après.
