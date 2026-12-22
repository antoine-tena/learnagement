# Glossaire

Le code parle anglais, avec les mots du métier ; les textes que lisent les utilisateurs restent en
français (règle [VOCABULARY] de la charte). Ce glossaire fixe, pour chaque mot du métier, le nom
qu'il prend dans le code et la table qui le porte aujourd'hui.

- Pour nommer une variable, une fonction, un fichier ou un dossier, prendre le mot de la colonne
  « Code ». Un mot qui manque s'ajoute ici, dans le commit qui l'utilise.
- Un nom anglais déjà en place et juste est gardé (`learning_unit`, `partner_university`, `wish`).
- Les tables gardent leur nom tant que la base reste en MySQL ; le passage à Postgres (T-39) est
  le moment de les renommer, un schéma par domaine.
- Le dossier d'un domaine porte le même nom dans l'API, le web, les tableaux de bord et le lab.
- Les préfixes `appNN_` (tableaux de bord) et `lnm_` (modules de l'API) disparaissent : ils ne
  disent rien du domaine.

## Les domaines

| Domaine (dossier) | Ce qu'il couvre | Préfixes des tables aujourd'hui |
|---|---|---|
| `people` | étudiants, enseignants, administratifs, rôles, groupes, responsabilités | `LNM_` |
| `curriculum` | maquettes : filières, classes, semestres, UE, modules, séquençage, MCCC | `MAQUETTE_`, `LNM_` |
| `competencies` | approche par compétences (APC) | `APC_` |
| `teaching_load` | charges et prévisionnel des enseignants | (calculées) |
| `timetable` | emploi du temps : séances, séances importées d'ADE, calendriers | `CLASS_`, `EXT_`, `LNM_` |
| `attendance` | absences | `CLASS_` |
| `grades` | évaluations, notes, polypoints | `ETU_`, `LNM_` |
| `deliverables` | rendus attendus dans un module | `LNM_` |
| `internships` | stages | `LNM_` |
| `mobility` | mobilité internationale | `MOB_`, `LNM_` |
| `system` | contrôles, droits, projets, et les libellés de clés hérités de [MRDBF](mrdbf.md) | `ExplicitSecondaryKs_` (vues) |

## Les mots

### Personnes (`people`)

| Métier | Code | Table |
|---|---|---|
| étudiant | `student` | `LNM_etudiant` |
| enseignant | `teacher` | `LNM_enseignant` |
| administratif | `staff` | `LNM_administratif` |
| personne, dans une seule des trois tables (login, mail) | `person` | `LNM_etudiant`, `LNM_enseignant`, `LNM_administratif` |
| numéro de personne unique sur les trois tables (attribué par l'API) | `person_id` | vue `account_id` |
| utilisateur connecté, quel que soit son rôle | `user` | (modèle `User`) |
| rôle | `role` | `LNM_role`, `LNM_*_as_role` |
| groupe (CM, TD, TP) | `student_group` | `LNM_groupe`, `LNM_etudiant_as_groupe` |
| type de groupe | `group_type` | `LNM_groupe_type` |
| origine (établissement et formation d'avant) | `prior_education` | `LNM_origine` |
| responsabilité (de module, de filière, des études) | `responsibility` | `LNM_responsabilite`, `LNM_enseignant_responsabilites` |

### Maquettes (`curriculum`)

| Métier | Code | Table |
|---|---|---|
| maquette | `curriculum` | |
| écart d'heures avec la maquette (mesuré moins prévu) | `gap` | (calculé) |
| filière | `program` | `LNM_filiere` |
| classe : une année d'étude d'une filière (IDU 4), dite « promo » dans l'interface | `program_year` | `LNM_promo` |
| promotion : les diplômés d'une même année ([ADR 0020](adr/0020-promo-classe-et-promotion.md)) | `graduating_cohort` | (aucune) |
| parcours | `track` | colonne `parcour` |
| statut de la classe (étudiant ou apprenti) | `study_mode` | `LNM_statut` |
| semestre | `semester` | `LNM_semestre` |
| UE | `learning_unit` | `MAQUETTE_learning_unit` |
| module | `module` | `MAQUETTE_module` |
| discipline | `discipline` | `MAQUETTE_discipline` |
| séquençage d'un module (séances par type) | `module_sequencing` | `MAQUETTE_module_sequencage` |
| séquence | `module_sequence` | `MAQUETTE_module_sequence` |
| dépendance entre séquences | `sequence_dependency` | `MAQUETTE_dependance_sequence` |
| type de séance (CM, TD, TP) | `session_type` | `LNM_seanceType` |
| intervenant principal | `lead_teacher` | colonne `id_intervenant_principal` |
| MCCC | `assessment_rules` | |
| DAG (graphe des modules, des apprentissages et des compétences) | `curriculum_graph` | |
| ajout d'étudiants en lot | `student_import` | `LNM_etudiant` |

### Compétences (`competencies`)

| Métier | Code | Table |
|---|---|---|
| compétence | `competency` | `APC_competence` |
| niveau | `competency_level` | `APC_niveau` |
| apprentissage critique | `critical_learning` | `APC_apprentissage_critique` |
| lien entre un module et un apprentissage critique | `critical_learning_module` | `APC_apprentissage_critique_as_module` |
| composante essentielle | `essential_component` | `APC_composante_essentielle` |
| situation professionnelle | `professional_situation` | `APC_situation_professionnelle` |

### Charges, emploi du temps, absences

| Métier | Code | Table |
|---|---|---|
| charge d'enseignement | `teaching_load` | (calculée) |
| prévisionnel | `forecast` | |
| séance | `class_session` | `CLASS_session` |
| séance prévue, importée d'ADE | `planned_session` | `EXT_seance_planned` |
| agenda ADE d'une filière, source d'un import | `calendar` | `EXT_seance_planned_as_calendar` |
| instantané d'un agenda, à un moment donné | `snapshot` | `EXT_calendar_import` |
| ancien horaire d'une séance déplacée | `session_move` | `EXT_seance_planned_move` |
| texte d'ADE que l'import n'a pas reconnu | `unrecognized` | `EXT_seance_planned_unrecognized` |
| lien de calendrier d'une personne | `calendar_link` | `LNM_calendar` |
| absence | `absence` | `CLASS_absence` |
| absentéisme | `absenteeism` | |

### Évaluations et rendus

| Métier | Code | Table |
|---|---|---|
| évaluation | `assessment` | |
| type d'évaluation | `assessment_type` | `LNM_evaluation_type` |
| note | `grade` | `ETU_classical_evaluation` |
| état d'une évaluation : noté, absent justifié, absent non justifié, dispensé (« défaillant » qualifie un module ou un semestre, pas une évaluation) | `assessment_status` : `graded`, `excused_absence`, `unexcused_absence`, `exempted` | `ETU_classical_evaluation` |
| coefficient d'une évaluation dans son module | `assessment_coefficient` | `LNM_assessment_coefficient` |
| coefficient d'un module dans une UE | `module_coefficient` | `MAQUETTE_module_coefficient` |
| moyenne, pondérée ou non | `average`, `is_weighted` | (calculée) |
| évaluation d'une compétence | `competency_assessment` | `ETU_competence_evaluation` |
| polypoint (nom propre) | `polypoint` | `ETU_polypoint` |
| rendu | `deliverable` | `LNM_rendu_module`, `LNM_rendu_module_as_*` |

### Stages et mobilité

| Métier | Code | Table |
|---|---|---|
| stage | `internship` | `LNM_stage` |
| responsabilité « stage » (une dimension absente est un joker) | `internship_responsibility` | `LNM_responsabilite` |
| ville située (le centre d'une ville, jamais une adresse) | `city` | `LNM_city` |
| carte des stages | `city_map` | (calculée) |
| mobilité | `mobility` | |
| université partenaire | `partner_university` | `MOB_partner_university` |
| places d'une université | `partner_university_places` | `MOB_partner_university_places` |
| quota par filière | `program_quota` | `MOB_filiere_quota` |
| vœu | `wish` | `MOB_wish` |
| affectation | `assignment` | `MOB_assignment` |
| étudiant sans place, une fois l'affectation faite | `unassigned_student` | |
| campagne de vœux | `campaign` | `MOB_campaign` |
| phase de saisie des vœux (ouverte, puis close) | `wish_phase` | colonne `wishes_closed_at` |
| lancement de l'affectation | `assignment_run` | `MOB_assignment_run` |
| note de mobilité | `mobility_score` | colonne `mobility_note` |
| redoublant | `repeating_student` | |
| relations internationales | `international_office` | |
| année scolaire (« 2026-2027 », du 1er septembre) | `school_year` | champ `annee_scolaire` |
| fiche d'université et avis des étudiants | `university` | `LNM_universite` |

### Système (`system`)

| Métier | Code | Table |
|---|---|---|
| requête stockée | `stored_query` | `MRDBF_system_request`, supprimée en `V0.3.8` |
| vue stockée (affichage, contrôle, modification) | `stored_view` | `VIEW_*`, supprimées en `V0.3.8` |
| libellé lisible d'une ligne, tiré de sa clé `SECONDARY` | `explicit_secondary_key` | vues `ExplicitSecondaryKs_*` |
| projet (application du lab ou promue dans `app/projects/`) | `project` | |
| laissez-passer d'accès à un projet (30 s, usage unique) | `project_pass` | `LNM_project_pass` |
| jeton court transmis au projet | `project_token` | |
| compteur d'une limite (échecs de connexion, débit), partagé par les processus de l'API | `throttle_counter` | `LNM_throttle_counter` |

### Données de travail

| Métier | Code | Table |
|---|---|---|
| données fictives (personnes inventées, pour le dev, la recette, la CI) | `fake_data` | |
| jeu public (maquettes publiques de Polytech Annecy-Chambéry) | `public_set` | |
| compte de test (mot de passe connu, un par rôle) | `test_account` | |
| activation d'un compte (lien à usage unique, mot de passe choisi) | `account_activation`, `activation` | `LNM_account_activation` |
| cours magistral (CM) | `lecture` | `MAQUETTE_module_sequencage` |
| diagnostic d'une instance qui ne démarre pas | `doctor`, un résultat : `finding` | |
| changement de tous les secrets | `secret_rotation` | |

## Confirmé par Flavien (2026-12-09)

- `LNM_statut` : le statut d'une classe, étudiant (FISE) ou apprenti (FISA), `study_mode`.
- `MRDBF_` : « Meta Relational Data Base Framework ».
- `LNM_universite` et `MOB_partner_university` : Flavien fusionnera les deux tables plus tard,
  avec les relations internationales ; le fork ne le fait pas.
