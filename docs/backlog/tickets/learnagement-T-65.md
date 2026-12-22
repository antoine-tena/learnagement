# learnagement#T-65 · Un projet du lab passe dans app/ en une commande
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: to verify — « Mes absences » ouvert dans un navigateur après `lab promote` ; avant la promotion, le menu et le laissez-passer mènent à sa page (2026-12-22)
- **Opened**: 2026-12-08
- **Effort**: L · **Owner**: @antoine-tena · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `launcher/`, `lab/`, `app/projects/`, `app/api/` (nouveau domaine, `auth/`), `app/web/` (menu), `deploy/` ; migration oui (laissez-passer) ; contrat d'API oui (routes ajoutées)
- **Origin**: demande d'Antoine, 2026-12-08 ; le fonctionnement est décrit dans `docs/architecture.md`, « Du lab à la production »

Un projet est branché dès son premier jour comme en production, quel que soit son langage : le
faire passer dans `app/` déplace son dossier, sans réécrire son code. « Projet » et pas « module » :
un module est un module d'enseignement (`docs/glossary.md`, à compléter).

## La fiche et les commandes
- [x] `learnagement.toml`, validé par un schéma : `name`, `title`, `roles` (`etudiant`,
      `enseignant`, `administratif`), `api` (méthode et route de `app/api/openapi.json`), `port`,
      `test` (la commande des tests), `owner`
- [x] `lab new <modèle> <nom>` : copie le modèle ; refuse un nom déjà pris, dans `lab/` ou `app/`
- [x] `lab run <nom>` : le projet, l'API et les données fictives, sur `http://<nom>.localhost`
- [x] `lab check <nom>` : fiche valide, routes existantes, image construite, tests verts, page
      d'accueil qui répond, aucun secret ; une phrase par manque, qui dit quoi faire
- [x] `lab promote <nom>` : sur un arbre propre, refuse si `lab check` est rouge ou si `owner` est
      vide ; sinon crée la branche, fait le `git mv` vers `app/projects/<nom>/` et le commit. Ni
      push, ni PR, ni déploiement

## Le branchement
- [x] Le lanceur lit les fiches et écrit le conteneur, la route Traefik et l'entrée de menu. La
      production ne lit que `app/projects/` (test : un projet du lab n'y est jamais lancé)
- [x] Connexion : le web demande à l'API un laissez-passer à usage unique (30 s) ; Traefik
      (`forwardAuth`) le fait échanger contre un cookie propre à l'adresse du projet, puis
      fait vérifier chaque requête par l'API
- [x] Le projet reçoit un jeton court dans un en-tête, jamais la session : il porte l'utilisateur et
      le nom du projet. L'API exige les droits de l'utilisateur **et** une route de la fiche
- [x] Le conteneur est sur un réseau interne à lui : il joint l'API, ni la base, ni un autre projet,
      ni Internet
- [x] Le web et l'API refusent une écriture envoyée par la page d'un projet (contrôle de `Origin`)

## La preuve
- [x] Deux modèles : `php/vanilla`, `python/dash` (les autres : learnagement#T-50)
- [ ] « Mes absences » (`GET /etudiants/{id_etudiant}/absences`) créé par `lab new`, passé par
      `lab promote`, ouvert avant et après dans un navigateur : même code, même page
- [x] `lab/README.md` et le README : les quatre commandes

## Tests attendus
| Cas | Attendu |
|---|---|
| Étudiant, route de la fiche, ses absences | 200 |
| Même projet, absences d'un autre étudiant | 403 |
| Même projet, route absente de la fiche | 403 |
| Enseignant sur un projet réservé à `etudiant` | 403, et rien dans son menu |
| Laissez-passer rejoué, ou après 30 s | 401 |
| Jeton d'un projet présenté par un autre | 401 |

Limite connue : il faut un nom par projet, donc le mode Traefik `domain` et une entrée DNS `*` sur
le domaine ; le mode `local`, par ports, ne sert pas les projets.

## Vérification locale (2026-12-11)
- `launcher/tests/test_lab_projects.py` : 5 passed
- `app/api/tests/test_projects_auth.py` : 7 passed (dans les 454 tests de `app/api/tests/`)
- `app/web/tests/projects.test.mjs` : 3 passed (dans les 30 tests de `app/web`)
- Reste à vérifier : essai réel en conteneurs et navigateur de « Mes absences » avant et après `lab promote`.

## Essai réel (2026-12-22)
Une instance jetable en mode `domain`, le projet créé par `lab new php/vanilla mes-absences` et
lancé par `lab run`, a révélé les défauts corrigés dans `fix/t65-mes-absences` (API qui ne démarrait
pas, liens en `http` derrière Traefik, projet non isolé, Ctrl-C qui coupait `compose down`).
Le navigateur, connecté en étudiant, voit « Mes absences » dans son menu et arrive sur
`https://mes-absences.localhost:…/`. L'essai s'est arrêté là : il reste `lab promote`, puis la même
page servie depuis `app/projects/`.
