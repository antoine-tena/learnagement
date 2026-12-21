# learnagement#T-123 · Où ranger le semestre : dans le module ou dans l'UE
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `docs/adr/` ; migration non ; contrat d'API non
- **Origin**: https://github.com/FlavienVernier/learnagement/issues/6

Le semestre est porté par `MAQUETTE_module`, pas par l'unité d'enseignement. Un module et son UE
peuvent donc se contredire, et un module partagé entre deux formations ne peut avoir qu'un semestre.

## Pistes, à choisir ou à remplacer

- [ ] Compter les cas réels dans les données libres : modules dans plusieurs UE, contradictions
- [ ] Un module donné en S5 pour une formation et en S7 pour une autre, est-ce que cela existe ?
- [ ] Décider avec learnagement#T-144, qui touche les mêmes tables

## Files

- `database/migrations/V0.0.0__schema_init.sql` — source of truth
- `database/open-data/` — source of truth des cas réels

## Done when

Une décision écrite avec les chiffres, et l'issue reçoit sa réponse.
