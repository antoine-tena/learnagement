# learnagement#T-72 · L'annuaire des étudiants, minimal et justifié pour le DPO
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: to verify — prêt pour validation DPO
- **Opened**: 2026-12-10
- **Effort**: S · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `app/api/domains/lnm_etudiant/`, `app/api/access_control/`, `docs/legal/` ; migration non ; contrat d'API oui (champs de `GET /etudiants` réduits)
- **Origin**: réponse de Flavien du 2026-12-09 (point 12 : annuaire voulu, comme le webmail et l'annuaire de l'université)

Flavien veut que `GET /etudiants` reste un annuaire ouvert aux utilisateurs connectés. C'est sa
décision ; le RGPD demande alors que cet annuaire ne montre que le nécessaire (minimisation) et
que le traitement soit écrit pour le DPO de l'USMB.

- [x] Reproduire d'abord : un test qui liste les champs renvoyés par `GET /etudiants` à un
      étudiant connecté, et échoue s'il y en a hors de la liste ci-dessous
- [x] Champs de l'annuaire : nom, prénom, formation, promotion, mail institutionnel ; le reste
      (date de naissance, mail personnel, téléphone, adresse, absences, stages) seulement par les
      routes qui vérifient un droit sur l'étudiant
- [x] Sans connexion : 401 ; aucune recherche par un champ hors de l'annuaire
- [x] `docs/legal/annuaire.md` : finalité, base légale (mission d'intérêt public de
      l'université), destinataires, champs, durée (learnagement#T-73), droits des personnes ; une
      page à transmettre au DPO
- [x] README (« Changements d'interface ») : les champs retirés de `GET /etudiants`

## Tests attendus
| Cas | Attendu |
|---|---|
| Étudiant connecté, `GET /etudiants` | 200, exactement les cinq champs de l'annuaire |
| Sans jeton | 401 |
| Enseignant responsable, fiche d'un étudiant de son périmètre | les autres champs, comme aujourd'hui |
| Étudiant, fiche complète d'un autre étudiant | 403 |
