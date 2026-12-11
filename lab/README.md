# Le lab

Ici, on apprend : on choisit un langage, on essaie, on se trompe, on recommence. Rien de `lab/`
n'entre dans une image de production ; ce qui tourne pour les utilisateurs est dans `app/`
([architecture](../docs/architecture.md)).

## Choisir un langage et un framework

| Langage / Framework | Dossier | Niveau | Ce qu'on apprend | Durée visée |
|---|---|---|---|---|
| PHP vanilla | `php/vanilla/` | débutant | le web côté serveur, les requêtes HTTP vers l'API | 30 min |
| Python · Flask | `python/flask/` | débutant | un micro-framework Python, les routes et gabarits HTML | 30 min |
| Python · Dash | `python/dash/` | débutant | Python et la visualisation de données | 30 min |
| JavaScript vanilla | `javascript/vanilla/` | débutant | le DOM, `fetch` et les appels API sans framework | 30 min |
| JavaScript · React | `javascript/react/` | intermédiaire | les composants, l'état local et un front Vite/React | 1 h |
| JavaScript · Next.js | `javascript/nextjs/` | intermédiaire | un framework React complet avec routage et TypeScript | 1 h |
| Java · Spring Boot | `java/spring-boot/` | intermédiaire | un back typé, les contrôleurs REST et la validation | 2 h |

Chaque dossier de framework suit le même kit :
- `README.md` : démarrer en 10 minutes
- `lab.toml` : niveau, port et commandes pour lancer et tester
- `example/` : une page (ou un service) complète et commentée
- `template/` : ce que copie `lab new`
- `projects/` : un dossier par projet, nommé par ce qu'il fait

D'autres langages (`javascript/vue/`, `javascript/svelte/`, `csharp/aspnet/`, `go/net-http/`,
`rust/axum/`) peuvent être ajoutés avec le même kit complet.

## Les quatre commandes

```bash
uv run python Learnagement.py lab new <modèle> <nom>     # copie le modèle vers lab/<modèle>/projects/<nom>/
uv run python Learnagement.py lab run <nom>              # lance le projet, l'API et les données fictives sur <nom>.localhost
uv run python Learnagement.py lab check <nom>            # vérifie fiche, routes, secrets, image, tests et page d'accueil
uv run python Learnagement.py lab promote <nom>          # déplace vers app/projects/<nom>/ sur une nouvelle branche git
```

- Le lab tourne sur la vraie API et sur des données fictives, jamais sur des données réelles.
- Le lab suit les mêmes règles que `app/` (`charter.toml`) : les apprendre fait partie du travail.
- Les projets du lab s'affichent sur l'instance de recette, jamais en production.
- Un projet fini passe dans `app/projects/`, quel que soit son langage, par une PR qui déplace son
  dossier ([comment](../docs/architecture.md#du-lab-à-la-production-t-65)).

## Client API et tests de contrat

- **Générer un client typé** à partir de `app/api/openapi.json` (jamais commité, ignoré par `.gitignore`) :
  ```bash
  ./lab/tools/generate_client.sh <python|javascript|typescript|php|java|all>
  ```
- **Tester le contrat OpenAPI d'un projet back** (ex. `java/spring-boot`, `python/flask`) avec Schemathesis :
  ```bash
  ./lab/tools/contract_test.sh --url http://127.0.0.1:8080
  ```

## Règles d'archivage

- **Projet terminé** : promu vers `app/projects/<nom>/` avec `lab promote <nom>` (PR dédiée).
- **Inactivité (1 an)** : un projet sans activité depuis un an part dans `archive/`, par une PR que la CI propose.
- **Conservation et reprise** : un projet archivé reste consultable dans `archive/` et dans l'historique git, sans tourner ni en recette ni en production ; il peut être restauré par une PR si un étudiant ou un mentor le reprend.
