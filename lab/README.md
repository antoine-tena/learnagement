# Le lab

Ici, on apprend : on choisit un langage, on essaie, on se trompe, on recommence. Rien de `lab/`
n'entre dans une image de production ; ce qui tourne pour les utilisateurs est dans `app/`
([architecture](../docs/architecture.md)).

| Je veux… | Niveau | Dossier | Première page |
|---|---|---|---|
| le web côté serveur | débutant | `php/vanilla/` | 30 min |
| Python et les données | débutant | `python/flask/`, `python/dash/` | 30 min |
| JavaScript sans framework | débutant | `javascript/vanilla/` | 30 min |
| un framework front | intermédiaire | `javascript/react/`, `vue/`, `svelte/`, `nextjs/` | 1 h |
| un back typé | intermédiaire | `java/spring-boot/`, `csharp/aspnet/`, `go/net-http/`, `rust/axum/` | 2 h |

Aujourd'hui, les modèles disponibles sont `php/vanilla/`, `python/dash/` et `javascript/nextjs/`
(le front Next.js, absent de la production). Les autres dossiers et leur kit arrivent avec
learnagement#T-50.

## Les quatre commandes

```bash
uv run python Learnagement.py lab new <modèle> <nom>     # copie le modèle vers lab/<modèle>/projects/<nom>/
uv run python Learnagement.py lab run <nom>              # lance le projet, l'API et les données fictives sur <nom>.localhost
uv run python Learnagement.py lab check <nom>            # vérifie fiche, routes, secrets, image, tests et page d'accueil
uv run python Learnagement.py lab promote <nom>          # déplace vers app/projects/<nom>/ sur une nouvelle branche git
```

- Le lab tourne sur la vraie API et sur des données fictives, jamais sur des données réelles.
- Le lab suit les mêmes règles que `app/` (`charter.toml`) : les apprendre fait partie du travail.
- Un projet fini passe dans `app/projects/`, quel que soit son langage, par une PR qui déplace son
  dossier ([comment](../docs/architecture.md#du-lab-à-la-production-t-65)).
