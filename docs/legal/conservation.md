# Politique de conservation et d'effacement des données personnelles

Ce document décrit les données personnelles conservées dans Learnagement, leur durée de conservation et les mécanismes d'anonymisation et d'exercice des droits RGPD. Il est destiné à être transmis au Délégué à la Protection des Données (DPO) pour validation.

## Quoi : données concernées

Learnagement conserve des données relatives aux étudiants (`LNM_etudiant`) :

- **Données nominatives et d'accès** : nom (`nom`), prénom (`prenom`), adresse e-mail (`mail`), identifiant de connexion (`login`), mot de passe haché pour les comptes internes (`password`), liens de calendrier personnel (`LNM_calendar`).
- **Données de suivi de scolarité** : absences aux séances (`CLASS_absence`), groupes (`LNM_etudiant_as_groupe`), évaluations (`ETU_classical_evaluation`, `ETU_competence_evaluation`, `ETU_polypoint`), rendus (`LNM_rendu_module_as_etudiant`).
- **Données conservées à des fins statistiques sans personne identifiable** : stages (`LNM_stage` : entreprise, intitulé, ville, dates, nature) et vœux/affectations de mobilité internationale (`MOB_wish`, `MOB_assignment`).

Les comptes enseignants (`LNM_enseignant`) et administratifs (`LNM_administratif`) ne sont pas concernés par la purge automatique des anciens étudiants.

L'import de l'emploi du temps d'ADE (`learnagement#T-110`) relie une séance prévue à la fiche de
l'enseignant ; le lien disparaît avec la fiche. Les lignes d'ADE qu'il n'a pas reconnues sont
gardées telles quelles (`EXT_seance_planned_unrecognized`) et peuvent porter le nom d'un
enseignant : seuls les administratifs les lisent et elles sont absentes des journaux. Leur texte est
effacé au premier import qui suit de plus de 30 jours la fin de la séance ; la raison reste, pour
les comptes. L'accès et l'effacement à la demande d'un enseignant sont décrits plus bas (partie 4).

Les compteurs des limites de connexion (`LNM_throttle_counter`, `learnagement#T-101`) tiennent le
nombre d'essais par identifiant et adresse IP, et par adresse. La table ne garde que leur empreinte
(HMAC avec la clé de signature) : ni identifiant ni adresse en clair. Une ligne périme une heure au
plus après le dernier essai et elle est effacée à la connexion suivante de quiconque ; les
sauvegardes la gardent comme le reste de la base. Elle n'entre pas dans l'export d'une personne.

## Combien de temps

- **Durée de conservation active** : définie par la variable d'environnement `DATA_RETENTION_DAYS` (par défaut **365 jours**, soit 1 an, à valider par le DPO).
- **Point de départ** : la date de fin de la dernière année d'inscription de l'étudiant (`LNM_etudiant.date_fin_scolarite`, comparée en fuseau `Europe/Paris`). Tant que cette date est `NULL` (étudiant en cours de scolarité) ou que `date_fin_scolarite >= aujourd'hui - DATA_RETENTION_DAYS`, les données sont conservées en clair.
- **Qui remplit cette date** : aujourd'hui, aucun écran, import ou connexion ne l'écrit. Elle se saisit dans la base ; sans elle, la purge automatique ne concerne personne.
- **Sauvegardes** : chiffrées, gardées par `restic` 7 jours, 4 semaines et 12 mois (`deploy/backup/backup.sh`). Une donnée effacée de la base reste donc lisible dans les sauvegardes pendant un an environ. `BACKUP_RETENTION_DAYS` n'a plus d'effet.

## Comment : purge automatique et droits RGPD

### 1. Purge automatique quotidienne

Chaque jour, **après** l'exécution et la vérification de la sauvegarde (`deploy/backup/backup.sh`), le conteneur `data_mysql_backup` lance l'anonymisation des étudiants dont `date_fin_scolarite < aujourd'hui - DATA_RETENTION_DAYS` (en `Europe/Paris`) et qui n'ont pas encore été anonymisés (`anonymized_at IS NULL`) :

- `nom` est remplacé par `'ANONYME'` ;
- `prenom` est remplacé par `'ETU-<id_etudiant>'` ;
- `mail` est remplacé par `'anonyme-<id_etudiant>@anonymized.invalid'` ;
- `login` et `password` sont mis à `NULL`, `password_updated` et `intern_account` à `0` ;
- `anonymized_at` reçoit l'horodatage UTC de l'opération ;
- les lignes de `CLASS_absence` et `LNM_calendar` de l'étudiant sont supprimées ;
- tout le reste est conservé, rattaché au seul identifiant technique : groupes, évaluations, polypoints, rendus, stages (`LNM_stage`), note et score de mobilité, vœux et affectations (`MOB_wish`, `MOB_assignment`).

Seul le **nombre d'étudiants anonymisés** est écrit dans les journaux ; aucun nom, prénom, mail ou identifiant n'est journalisé.

### 2. Exécution manuelle et simulation

```bash
# Compter les étudiants éligibles sans modifier la base
uv run python Learnagement.py purge-personal-data --dry-run

# Exécuter l'anonymisation immédiatement
uv run python Learnagement.py purge-personal-data
```

### 3. Exercice des droits RGPD (accès et effacement à la demande)

- **Droit d'accès** : exporter en JSON l'ensemble des données concernant un étudiant :
  ```bash
  uv run python Learnagement.py export-personal-data <id_etudiant> [--output fichier.json]
  ```
- **Droit à l'effacement** : anonymiser immédiatement un étudiant sans attendre l'expiration de `DATA_RETENTION_DAYS` :
  ```bash
  uv run python Learnagement.py purge-personal-data --student-id <id_etudiant>
  ```

### 4. Droits d'un enseignant sur les séances d'ADE

```bash
# Accès : ses séances prévues et les lignes non reconnues qui écrivent son nom, en JSON
uv run python Learnagement.py export-teacher-data <id_enseignant> [--output fichier.json]

# Effacement : ces liens et ces lignes, après confirmation
uv run python Learnagement.py erase-teacher-data <id_enseignant>
```

- Une séance effacée ne lui est plus reliée aux imports suivants, même si l'agenda publie encore son
  nom : `EXT_seance_planned_erased_enseignant` garde les deux identifiants, jamais le nom.
- Une séance publiée après la demande sera reliée : il faut alors relancer la commande.
- Une ligne qui écrit le nom autrement (initiale, nom seul) n'est pas trouvée ; son texte s'efface
  30 jours après la séance.
- La fiche de l'enseignant (`LNM_enseignant`) et ses homonymes ne changent pas.
