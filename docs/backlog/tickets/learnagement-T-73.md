# learnagement#T-73 · Les données personnelles effacées après une durée paramétrable (1 an)
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: to verify — validation du DPO ; la purge automatique n'atteint personne avant learnagement#T-212
- **Opened**: 2026-12-10
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `launcher/` (nouvelle commande), `deploy/env.*`, `deploy/backup/`, `database/migrations/`, `app/api/` (lecture seule), `docs/legal/` ; migration oui (date de fin de scolarité si absente) ; contrat d'API non
- **Origin**: réponse de Flavien du 2026-12-09 (point 16 : paramétrable, 1 an par défaut) ; durée à faire valider par le DPO

Rien n'efface aujourd'hui un étudiant parti. Flavien veut une durée paramétrable, un an par
défaut. Décidé (plein pouvoir) : on **anonymise** plutôt que supprimer, pour garder les
statistiques (stages par entreprise, mobilité par université) sans personne derrière.

- [x] Reproduire d'abord : un test sur le jeu fictif, un étudiant sorti depuis plus d'un an
      encore lisible en clair (il échoue une fois la commande écrite)
- [x] `DATA_RETENTION_DAYS=365` dans `deploy/env.*` ; la date de départ : fin de la dernière année
      d'inscription (ajoutée par une migration de schéma seule si elle manque)
- [x] `python Learnagement.py purge-personal-data [--dry-run]` : nom, prénom, mails, téléphone,
      adresse, login remplacés ; absences supprimées ; stages et vœux de mobilité gardés sans
      lien vers la personne. `--dry-run` compte sans écrire
- [x] Planifiée chaque jour par le sidecar de sauvegarde, **après** la sauvegarde ; le nombre de
      personnes traitées dans le log, jamais leurs noms ([PERSONAL-DATA])
- [x] À la demande d'une personne (RGPD) : `export-personal-data <id>` (tout ce qui la concerne,
      en JSON) et la même anonymisation sans attendre la durée
- [x] Les sauvegardes ne vont pas au-delà de la durée + 1 mois (learnagement#T-44)
- [x] Les dates comparées en `Europe/Paris` ([TIME-ZONE])
- [x] `docs/legal/conservation.md` : quoi, combien de temps, comment ; à transmettre au DPO avec
      `docs/legal/annuaire.md` (learnagement#T-72) ; README
- [x] Essai sur une MySQL 8.4 jetable avec le jeu fictif, `--dry-run` puis réel ; jamais sur la
      base de prod (le premier passage en prod : un ticket `Post-release`)

## Tests attendus
| Cas (`DATA_RETENTION_DAYS=365`, aujourd'hui 2026-09-01, Paris) | Attendu |
|---|---|
| Étudiant sorti le 2025-08-31 | anonymisé, ses absences supprimées, ses stages gardés sans lui |
| Étudiant sorti le 2025-09-01 | gardé tel quel (pile 365 jours) |
| Étudiant inscrit cette année | gardé |
| Enseignant ou administratif | jamais touché par cette commande |
| `--dry-run` | les mêmes comptes, base inchangée |
| Deuxième passage le même jour | rien de plus traité |

Migration SQL numérotée (`docs/adr/0006-flyway-pour-le-schema.md`). N'attend plus la table mère
(learnagement#T-71, après PostgreSQL), qui devra reprendre cette anonymisation.

## Constat du 2026-12-22

Aucun code n'écrit `date_fin_scolarite` : ni l'import des étudiants, ni le lien CAS, ni une migration.
La purge quotidienne exige cette date, donc elle n'efface personne ; seul l'effacement à la demande
(`--student-id`) marche. Les tests ci-dessus passaient parce qu'ils posent la date eux-mêmes. Suite :
learnagement#T-212.
