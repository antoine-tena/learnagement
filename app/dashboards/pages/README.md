# pages

Les pages des tableaux de bord, une par vue et par rôle. Chaque page expose un layout et une
fonction `register_callbacks`, que `main_app/registry.py` importe et range dans le menu du rôle
(`administratif`, `enseignant`, `etudiant`). Aucune page ne lit la base : elles appellent l'API.

## Les vues

| Sujet | Domaine / fichiers | Clé du registre | Données partagées |
| --- | --- | --- | --- |
| Absences | `attendance/` (`staff`, `teacher`, `student`) | `app3_*` | `attendance/data.py` |
| Notes | `grades/` (`teacher`, `student`) | `app4_*` | `grades/data.py` |
| Modules | `curriculum/` (`modules_teacher_view`, `modules_teacher_edit/`) | `app5_*` | `curriculum/modules_data.py` |
| Charge de travail | `teaching_load/` (`staff`, `teacher`, `student`) | `app7_*` | `teaching_load/data.py` |
| Rendus | `deliverables/` (`student`) | `app9` | `deliverables/data.py` |
| Stages | `internships/` (`staff/`, `teacher`, `student`) | `app10_*` | `internships/data.py` |
| Dépendances entre séances | `curriculum/dependencies.py`, `dependances_new.py` (en attente de suppression, T-49) | `app11`, `app11_new` | `curriculum/dependencies_data.py` |
| MCCC | `curriculum/assessment_rules.py` | `app13_administratif` | `curriculum/assessment_rules_data.py` |
| Contrôles de cohérence | `checks_administratif/` (non renommé) | `app14_administratif` | `checks_tools.py` |
| Compétences | `competencies/` (`student`) | `app2` | `competencies/data.py` |
| Ajout d'étudiants (unitaire ou fichier JSON) | `people/staff/` | `app15_administratif` | `people/data.py` |
| Maquette : fichier JSON contre la base | `curriculum/staff/` | `app16_administratif` (aussi au menu enseignant : le backend ne répond qu'aux responsables de filière) | `curriculum/curriculum_data/` |

L'approche par compétences a son propre hub, dans [`../apc_dash/`](../apc_dash/README.md).

## La forme d'une page

- Un domaine regroupe `data.py` (appels à l'API et calculs) et un module par rôle (`staff.py`,
  `teacher.py`, `student.py`, ou un sous-paquet si le module dépasse 300 lignes).
- Un sous-paquet de page expose son layout et `register_callbacks` depuis `__init__.py`
  (`layout.py`, `callbacks.py`, `queries.py`).

## Ajouter une page

1. Placer la page et ses helpers dans le dossier du domaine ([glossaire](../../../docs/glossary.md)).
2. L'importer dans `import_apps()` de `main_app/registry.py`, sous une nouvelle clé.
3. L'ajouter au menu du rôle dans `build_menu_items()` (une icône dans `icon_map` si besoin).
4. Écrire ses tests dans `../tests/`.

Les clés `appN` sont dans les URL : en renommer une casse les liens déjà partagés.
