# views

Les pages du web. Une route de `index.php` rend une vue par son chemin sans `.php` :
`$t->render('dashboard/internships/list/view')` affiche
`views/dashboard/internships/list/view.php`.

| Dossier | Contenu |
| --- | --- |
| `layouts/` | Les gabarits : `global.php` (le HTML commun), `base.php` (pages publiques), `dashboard.php` (pages connectées, barre latérale). |
| `base/` | Les pages publiques : accueil, connexion, activation d'un compte, 404, erreur, sonde de santé. |
| `legal/` | Les pages légales, publiques : mentions, données, accessibilité (`utils/legalPages.php`). |
| `dashboard/` | Les pages connectées, rangées par domaine du [glossaire](../../../docs/glossary.md). |

## Les domaines dans `dashboard/`

| Domaine | Pages |
| --- | --- |
| `home/` | Accueil connecté et calendrier (`view.php`, `actions.php`). |
| `mobility/` | `admin/` (gestion de la mobilité et ses modales), `map/` (carte étudiante et publique). |
| `internships/` | `list/` (suivi des stages, `view.php`, `actions.php`, morceaux), `create/` (création d'un stage). |
| `curriculum/` | `module_dependencies/` (Gantt des dépendances entre modules, `view.php`, `actions.php`, CSS). |
| `deliverables/` | `student/` et `teacher/` (rendus attendus par rôle). |
| `people/` | `directory/` (annuaire, `view.php`, `style.css`), `profile/` (profil étudiant). |
| `system/` | `resources/` (ressources universitaires), `dashboards/` (redirection Dash), `nextjs/` (dev). |

## Les conventions

- **Un dossier par page** : `view.php` (ce qu'on affiche), `actions.php` (le traitement POST de la
  même route, s'il y en a un), `style.css` (ou feuilles CSS dédiées) et les morceaux propres à la
  page.
- **Gabarit** : une vue commence par `$t->extend('layouts/dashboard')` et remplit ses emplacements
  entre `$t->startSlot('title')` / `$t->endSlot()` (et `content`).
- **Feuilles de style** : `$t->stylesheet('dashboard/<domaine>/<page>/style')`.
- **Composants** : `$t->component('select', props: [...])`, voir [`../components/`](../components/README.md).
- **JavaScript** : dans [`../scripts/`](../scripts/README.md), jamais en long dans la vue.
- **Affichage** : rien ne sort sans être échappé. `$t->e()` en HTML (texte, attribut, adresse),
  `$t->js()` dans un `<script>`, `$t->e($t->js())` dans un attribut `on…`, `$t->mailto()` pour un
  lien mail ; `raw_html()` pour du HTML construit par l'application. PHPStan refuse le reste
  (`tools/phpstan/`), comme `var_dump`, `print_r`, `dd` et `console.log`.
- **Données** : par l'API seulement (`utils/apiProxy.php`, avec le jeton de `$user`), jamais de SQL.

## Ajouter une page

1. Créer `views/dashboard/<domaine>/<page>/view.php` (et `actions.php` si la route accepte POST)
   sur le gabarit `layouts/dashboard`.
2. Déclarer sa route dans `index.php`, avec `requireAuth` ou `requireRole` selon qui la voit.
3. L'ajouter à la barre latérale si elle doit y paraître : la liste `$urls` en tête de
   `layouts/dashboard.php`.

Une URL publiée est une interface : la renommer se signale dans le [README](../../../README.md).
