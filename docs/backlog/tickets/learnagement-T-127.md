# learnagement#T-127 · Justifier une absence
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `database/migrations/`, `app/api/domains/`, `app/web/` ; migration oui ; contrat d'API oui
- **Origin**: relecture du schéma, 2026-12-21

Une absence n'est qu'un couple étudiant et séance : ni motif, ni statut, ni date de saisie. La
scolarité ne peut pas distinguer une absence justifiée.

## Pistes, à choisir ou à remplacer

- [ ] Le certificat médical est une donnée de santé : faut-il le stocker, ou noter seulement «
      justificatif vu » ?
- [ ] Qui valide, dans quel délai, et que voit l'enseignant ?
- [ ] Le retard et le départ anticipé sont-ils des absences ?
- [ ] À écrire avec le DPO avant tout code

## Files

- `docs/legal/conservation.md` — edit
- `app/dashboards/pages/attendance/staff.py` — edit

## Done when

Le circuit est décidé et écrit avec la scolarité ; un étudiant dépose une demande, la scolarité
tranche, l'enseignant ne voit que « justifiée ».
