# learnagement#T-65 · Un projet du lab passe dans app/ en une commande
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: blocked — waiting for learnagement#T-58, learnagement#T-59, learnagement#T-60
- **Opened**: 2026-12-08
- **Effort**: L · **Owner**: @antoine-tena · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `launcher/`, `lab/`, `app/projects/`, `app/api/` (nouveau domaine, `auth/`), `app/web/` (menu), `deploy/` ; migration oui (laissez-passer) ; contrat d'API oui (routes ajoutées)
- **Origin**: demande d'Antoine, 2026-12-08 ; le fonctionnement est décrit dans `docs/architecture.md`, « Du lab à la production »

Un projet est branché dès son premier jour comme en production, quel que soit son langage : le
faire passer dans `app/` déplace son dossier, sans réécrire son code. « Projet » et pas « module » :
un module est un module d'enseignement (`docs/glossary.md`, à compléter).

## La fiche et les commandes
- [ ] `learnagement.toml`, validé par un schéma : `name`, `title`, `roles` (`etudiant`,
      `enseignant`, `administratif`), `api` (méthode et route de `app/api/openapi.json`), `port`,
      `test` (la commande des tests), `owner`
- [ ] `lab new <modèle> <nom>` : copie le modèle ; refuse un nom déjà pris, dans `lab/` ou `app/`
- [ ] `lab run <nom>` : le projet, l'API et les données fictives, sur `http://<nom>.localhost`
- [ ] `lab check <nom>` : fiche valide, routes existantes, image construite, tests verts, page
      d'accueil qui répond, aucun secret ; une phrase par manque, qui dit quoi faire
- [ ] `lab promote <nom>` : sur un arbre propre, refuse si `lab check` est rouge ou si `owner` est
      vide ; sinon crée la branche, fait le `git mv` vers `app/projects/<nom>/` et le commit. Ni
      push, ni PR, ni déploiement

## Le branchement
- [ ] Le lanceur lit les fiches et écrit le conteneur, la route Traefik et l'entrée de menu. La
      production ne lit que `app/projects/` (test : un projet du lab n'y est jamais lancé)
- [ ] Connexion : le web demande à l'API un laissez-passer à usage unique (30 s) ; Traefik
      (`forwardAuth`) le fait échanger contre un cookie propre à l'adresse du projet, puis
      fait vérifier chaque requête par l'API
- [ ] Le projet reçoit un jeton court dans un en-tête, jamais la session : il porte l'utilisateur et
      le nom du projet. L'API exige les droits de l'utilisateur **et** une route de la fiche
- [ ] Le conteneur est sur un réseau interne à lui : il joint l'API, ni la base, ni un autre projet,
      ni Internet
- [ ] Le web et l'API refusent une écriture envoyée par la page d'un projet (contrôle de `Origin`)

## La preuve
- [ ] Deux modèles : `php/vanilla`, `python/dash` (les autres : learnagement#T-50)
- [ ] « Mes absences » (`GET /etudiants/{id_etudiant}/absences`) créé par `lab new`, passé par
      `lab promote`, ouvert avant et après dans un navigateur : même code, même page
- [ ] `lab/README.md` et le README : les quatre commandes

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
