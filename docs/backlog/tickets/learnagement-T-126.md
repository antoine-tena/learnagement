# learnagement#T-126 · Faire l'appel depuis un téléphone
- **Type**: idea
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: L · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/api/domains/`, `app/web/` ou `app/projects/`, `database/migrations/` ; migration à décider ; contrat d'API oui
- **Origin**: README (« la gestion des absences des étudiants »), croisé avec les routes d'écriture de l'API

Les absences s'affichent, mais aucune route ne permet d'en saisir une : la fonction annoncée en tête
du README s'arrête à la lecture.

## Pistes, à choisir ou à remplacer

- [ ] L'enseignant ouvre sa séance en cours et touche les absents ; tout le monde est présent par
      défaut
- [ ] Code affiché en salle que les étudiants saisissent, ou appel par l'enseignant ? Contre la
      triche, lequel tient ?
- [ ] Que faire sans réseau dans un amphi ?
- [ ] Qui corrige après coup, et jusqu'à quand ?

## Files

- `app/api/domains/lnm_etudiant/` — edit
- `app/dashboards/pages/attendance/` — source of truth de l'affichage actuel

## Done when

Sur le jeu fictif, un enseignant fait l'appel d'un groupe de 30 en moins d'une minute sur un écran
de téléphone, et ne peut pas le faire pour la séance d'un autre.
