# learnagement#T-212 · La purge automatique atteint vraiment les anciens étudiants
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-22
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/api/domains/student_import/`, `app/api/auth/`, `launcher/personal_data.py`, `launcher/fake_data/`, `docs/legal/` ; migration non ; contrat d'API non
- **Origin**: learnagement#T-186 et learnagement#T-185, 2026-12-22

La purge quotidienne (learnagement#T-73) ne vise que les étudiants dont `date_fin_scolarite` est
remplie. Rien ne la remplit : tout ancien étudiant garde son nom, son mail et ses absences.

Relu dans le code le 2026-12-22, pas rejoué sur une base :

- `date_fin_scolarite` est ajoutée à `NULL` par `V0.4.6__student_retention.sql`, sans valeur pour
  les étudiants déjà là ; seuls les tests l'écrivent.
- Les deux créations d'un étudiant l'omettent : `INSERT_STUDENT` (`student_import/queries.py`) et le
  lien CAS (`authenticate_cas/provisioning.py`). Le jeu fictif aussi.
- `backup.sh` et `launcher/personal_data.py` exigent `date_fin_scolarite IS NOT NULL`.
- L'import ignore un étudiant déjà présent (`ALREADY_IGNORED`) : une réinscription ne laisse pas de
  trace, et aucune requête ne change `id_promo`. La base ne sait donc pas qui est encore inscrit.

L'effacement à la demande (`purge-personal-data --student-id`) n'est pas touché : il ne lit pas la date.

## Proposition

La date est le 31 août de l'année scolaire en cours, à Paris (`current_school_year` dans
`app/api/core/clock.py`). Elle avance quand l'étudiant est vu inscrit, et ne recule jamais.

- [ ] Reproduire : un étudiant importé, puis la purge deux ans plus tard, qui n'efface rien
- [ ] L'import et le lien CAS écrivent la date à la création ; un étudiant déjà présent dans le
      fichier importé voit sa date avancer, et rien d'autre ne change
- [ ] Une connexion réussie d'un étudiant avance aussi la date : un oubli dans le fichier annuel ne
      doit pas effacer quelqu'un qui étudie encore
- [ ] Les étudiants déjà en base : une commande du lanceur avec `--dry-run`, qui donne une date à ceux
      qui n'en ont pas. L'anonymisation est irréversible : la date de départ est celle de l'année
      en cours, jamais une date passée devinée
- [ ] `docs/legal/conservation.md`, `docs/legal/README.md` et la page « Vos données » disent qui écrit
      la date
- [ ] Le passage en production : un ticket `Post-release`, `--dry-run` d'abord

## Tests attendus
Jour calculé à Paris, `DATA_RETENTION_DAYS=365`, étudiants fictifs.

| Cas | Attendu |
|---|---|
| Importé le 2026-12-22 | `date_fin_scolarite` = 2027-08-31 |
| Créé par le CAS le 2026-12-22 | 2027-08-31 |
| Importé le 2027-08-31 à 22:30 UTC (1er septembre à Paris) | 2028-08-31 |
| Déjà présent à 2027-08-31, réimporté le 2027-09-15 | 2028-08-31, nom, mail et promo inchangés |
| Même fichier importé deux fois | même date, aucune ligne en plus |
| Absent du fichier, se connecte le 2027-10-01 | 2028-08-31 |
| Date déjà plus lointaine (2029-08-31), réimporté le 2027-09-15 | 2029-08-31 |
| Étudiant à 2027-08-31, purge du 2028-08-30 | gardé (pile 365 jours) |
| Le même, purge du 2028-08-31 | anonymisé, absences et agenda supprimés, stages gardés |
| Étudiant déjà en base, date `NULL`, commande lancée le 2026-12-22 | 2027-08-31 ; `--dry-run` : base inchangée |
| Enseignant ou administratif | jamais touché |

## Files

- `app/api/domains/student_import/queries.py`, `analysis.py` — edit
- `app/api/auth/authenticate_cas/provisioning.py` — edit
- `launcher/personal_data.py`, `deploy/backup/backup.sh` — source of truth de la purge

## Done when

Sur le jeu fictif, un étudiant importé puis jamais revu est anonymisé par la purge quotidienne à la
date attendue, et un étudiant réinscrit ne l'est pas.
