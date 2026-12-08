# learnagement#T-63 · Reprendre le socle Kubernetes
- **Type**: task
- **Priority**: 🟡 normal
- **Status**: done on branch feat/t63-kubernetes (2026-12-08), to merge ; `ion repo check` green ; `kubectl` absent de la machine, voir le bilan
- **Opened**: 2026-12-08
- **Effort**: L · **Owner**: @antoine-tena · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `deploy/kubernetes/`, `docs/kubernetes/`, `tests/integration/`, `.github/workflows/kubernetes-images.yml` ; migration non ; contrat d'API non
- **Origin**: `origin/feature/orchestration` 2688bf41 (ZANA-JB)

Source figée : `git log --no-merges 2688bf41 --not 44441b77 6b6d3f62` (4 commits, 43 fichiers).

- [x] `kubernetes/` et `docker/kubernetes/` → `deploy/kubernetes/` (`Containerfile`, chemins du fork) ;
      `python validate_base.py` passe
- [x] Les documents → `docs/kubernetes/`, reliés à `docs/README.md`, chemins corrigés
- [x] Les tests d'intégration adaptés aux chemins du fork ; ceux sans base passent
- [x] Le workflow des images ne se lance qu'à la main (`workflow_dispatch`) : rien n'est publié par un push
- [x] Aucun secret dans les manifestes ; aucun `.env` dans une image

## Règles communes du report
- Source figée : `origin/dev` au commit `44441b77`, base commune `0b17a19b`. Lire le changement par
  `git diff 0b17a19b 44441b77 -- <ancien chemin>` et `git log 0b17a19b..44441b77 -- <ancien chemin>` ;
  correspondance des chemins : `docs/moved.md` (`backend_python/` → `app/api/`, `front_PHP/` →
  `app/web/`, `front_DashPlotly/` → `app/dashboards/`, `docker/`, `docker_compose.py`, `env.py`,
  `config.py`, `Learnagement.py` → `launcher/` et `deploy/`).
- Reporter le comportement, pas le texte : dans les fichiers découpés du fork, avec ses règles.
  Deux corrections du même défaut : garder la plus sûre, sans perdre un cas couvert par l'autre.
- Une route, un champ JSON, une clé d'URL ou une variable d'environnement de Flavien garde son nom.
- Chaque commit cite sa source dans son corps : `Repris de <sha> (<auteur>).`
- Ne pas toucher au `README.md` ni au `CLAUDE.md` de la racine : écrire les lignes à y ajouter dans
  la section « Pour le README » de ce ticket, l'orchestrateur les y met.
- Finir par la section « Bilan » de ce ticket : chaque commit source concerné, reporté, déjà
  présent (où) ou écarté (pourquoi). Rien n'est écarté en silence.

## Pour le README

- Section « Kubernetes » : le socle est préliminaire, **rien n'est déployé** (images en placeholders, aucun
  cluster). Les manifestes (Kustomize) sont dans `deploy/kubernetes/base/`, les `Containerfile` des quatre
  images dans `deploy/kubernetes/images/`, la documentation dans `docs/kubernetes/` (index
  `docs/kubernetes/README.md`).
- Contrôle statique de la base (demande `kubectl`) : `uv sync --project deploy/kubernetes` puis
  `uv run --project deploy/kubernetes python deploy/kubernetes/validate_base.py`. Il vérifie aussi qu'aucun
  `.env` n'entre dans une image et que le workflow des images ne part qu'à la main.
- Tests de contrat entre les services (sans base, sans conteneur) :
  `uv run --project tests/integration pytest tests/integration`.
- Le workflow `.github/workflows/kubernetes-images.yml` ne se lance qu'à la main (Actions, « Run workflow ») :
  il construit les quatre images avec podman, les teste, ne publie rien.
- Dans la section de la carte du repo (`CLAUDE.md`) : `deploy/kubernetes/` (`base/`, `images/`, `validation/`,
  `validate_base.py`, son `pyproject.toml` et son `uv.lock`), `docs/kubernetes/`, `tests/integration/` (son
  `pyproject.toml` et son `uv.lock`), `.github/workflows/kubernetes-images.yml` ; les composants Python avec
  leur `uv.lock` s'allongent de `deploy/kubernetes/` et `tests/integration/`.
- Le diagramme de topologie Compose de `ARCHITECTURE.md` d'origine n'est pas repris (voir le bilan) : à placer
  dans `docs/architecture.md` quand T-59 y aura décrit Traefik.

## Bilan

Branche `feat/t63-kubernetes`, `antoine-tena` fusionné deux fois (la seconde avec T-59). Reprise d'un travail
interrompu : les fichiers non commités de `deploy/kubernetes/` étaient complets (`workloads.py` finissait
proprement, tout compile), commités tels quels, rien jeté.

Vérifié : `validate_base.py` passe (15 ressources) avec un `kubectl kustomize` de remplacement posé hors du dépôt,
**pas avec le vrai `kubectl`, absent de la machine** ; le rendu réel reste à lancer par un humain ou par le
workflow. `tests/integration` : 32 verts, 1 échec attendu (strict). Aucun build d'image ni lancement du
workflow (par consigne).

| Commit source (ZANA-JB) | Sort |
|---|---|
| 9c7b3067 `kubernetes/base/*`, `kubernetes/validate_base.py` | reportés : `deploy/kubernetes/base/`, validateur découpé en paquet `validation/` (uv, `uv.lock`) |
| 9c7b3067 `docker/kubernetes/*` (4 Dockerfile, `.dockerignore`, `apache-kubernetes.conf`, README) | reportés : `deploy/kubernetes/images/<image>/Containerfile`, `Containerfile.containerignore`, `apache.conf` ; dépendances par `uv sync --frozen` et `pnpm install --frozen-lockfile`, images de base par digest, accès aux fichiers cachés refusé par Apache (le `.env` d'un Secret est à sa racine) ; l'index PyTorch et les bibliothèques système qu'il demandait ne sont plus nécessaires (Dash ne dépend plus de torch) |
| 9c7b3067 `.github/workflows/kubernetes-images.yml` | reporté : `workflow_dispatch` seul (le déclencheur sur pull request est retiré), uv, podman ; le job des tests du Backend est retiré, `ci.yml` les lance déjà |
| 9c7b3067 `docs/*` (readiness, checklist, release guide, passation, 4 docs modifiés) | reportés : `docs/kubernetes/`, chemins et commandes du fork, constats datés gardés avec un bandeau ; deux écarts corrigés, voir ci-dessous |
| 9c7b3067 `front_PHP/composer.lock` | déjà présent : `app/web/composer.lock` (le fork a le sien) |
| 9c7b3067 `.gitignore` | reporté : la copie locale de la route `/health` de Next.js ; le reste (réinclusions de `.github/`) est sans objet, le fork suit déjà son `.github/` |
| 9c7b3067 `tests/integration/requirements.txt`, `test_compose_startup_order.py` | reportés : `pyproject.toml` + `uv.lock`, test réécrit sur `launcher.compose` |
| 55481895 `tests/integration/*` (smoke, 4 tests) | reportés : `tests/integration/` ; `test_windows_cli_import.py`, cité par les rapports, n'est pas dans la source : non porté |
| 55481895 `docs/*` (4 documents) | reportés : `docs/kubernetes/` |
| 55481895 `docker_compose.py`, `docker/docker-compose.yml.skeleton` (`:ro` sur les scripts SQL) | **non reporté, signalé** : `deploy/compose/data_mysql.yml` est dans la zone de T-59 ; `:ro` à y poser, le test `test_sql_staging_mount_is_read_only` est un échec attendu strict qui le rappelle. Le `:ro` de phpMyAdmin est déjà là (`config.user.inc.php:ro`) ; le nom `config.inc.php` de la source est un recul, écarté |
| 55481895 `ARCHITECTURE.md`, `Doc/doc.md`, `Doc/Security/GeneralSecurity.md`, `README.md` | écartés ici : le diagramme décrit la topologie Compose et Traefik de l'ancien dépôt, que `docs/architecture.md` et T-59 recouvrent ; `Doc/` n'existe plus ; le README est à l'orchestrateur. À reprendre dans `docs/architecture.md` après T-59 |
| 3114d4a0 retrait d'un artefact Mermaid du README | sans objet (le README d'origine n'est pas repris) |
| 2688bf41 phrases « Objectif » des livrables | reporté avec chaque fichier (`> Objectif` des docs, « Rôle » des manifestes et Containerfile) |

**Écarts de comportement trouvés (docs corrigées, code non touché).**
1. Les rapports disent que `python app.py` n'exécute plus `init.init()` et que le DDL des vues
   `ExplicitSecondaryKs_*` est derrière `python init.py --apply`. Faux dans le dépôt, source comprise :
   `app/api/app.py` appelle `init.init()` sous `__main__` et `app/api/init/` n'a pas d'option `--apply`. La
   commande de l'image Kubernetes est `python app.py` : chaque démarrage exécuterait `CREATE OR REPLACE VIEW`.
   La séparation décrite vient d'une modification locale de l'auteur. À trancher (hors `Touches`) : la porter
   dans l'API, ou faire valider ce DDL avant tout déploiement.
2. Le proxy Next.js a changé depuis le rapport (JWT de la session en `Authorization: Bearer`, code HTTP du
   Backend conservé) : le test de contrat et `interservice-contracts.md` suivent le code actuel.
