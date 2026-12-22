# Learnagement

Outil d'intégration des données de l'enseignement de l'USMB : le pont entre étudiants,
enseignants et administratifs (planning prévisionnel, cohérence MCCC, absences, stages, mobilité).
Développé surtout par des étudiants (IDU de Polytech Annecy, Licence SCEM), sous la
responsabilité de Flavien Vernier.

<!-- This file belongs to the project: ion-repo wrote it once and never changes it. ion-repo's rules live
in .claude/rules/ion-repo/ and are kept current by `ion repo update`. Write here what Claude cannot
guess about this project, and keep it under 200 lines: every session reads it. -->

## Carte du repo

À lire avant d'ouvrir des fichiers ; à mettre à jour dans le commit qui ajoute, déplace ou
supprime un dossier, un domaine ou un point d'entrée.

- `Learnagement.py` : point d'entrée du lanceur (`python Learnagement.py start`, `stop`,
  `generate-env`, `backupdb`, `doctor`, `rotate-secrets`…), dont le code est dans `launcher/` :
  `cli.py` (les commandes click), `doctor/` (diagnostic en lecture seule, un contrôle par
  fonction, bibliothèque standard seule : `Learnagement.py` le lance avant le reste), `rotation/`
  (changer tous les secrets : une étape réversible par service, `restic_keys.sh` pour les clés
  des sauvegardes), `masking.py` (masquer secrets et données personnelles d'un texte),
  `secrets_state.py` (date des secrets et fichiers d'une rotation), `instance.py` (changer d'environnement, remise à zéro, export, import), `docker.py` et
  `compose.py` (commandes compose, `compose.yaml` assemblé, attente des sondes), `db.py`
  (initialisation, administrateur, sauvegardes), `teacher_data/` (accès et effacement RGPD d'un enseignant sur les séances d'ADE),
  `fake_data/` (le générateur de données fictives,
  commande `fake-data`, proposé au premier lancement hors production), `backups/` (ancienne sauvegarde planifiée en Python,
  pas branchée), `env.py` et `env_propagation.py` (génération et propagation filtrée des
  `.env.<conteneur>` via `packages/env_manifest/`), `git.py` (commit dans `.env.git`),
  `config.py` (conteneurs par environnement), `traefik.py` (mode et réglages de Traefik),
  `local_cert.py` (son certificat en mode local), `public_urls.py` et `access_urls.py` (adresses de
  l'instance), `prod_questions.py` (questions de la production), `e2e.py` (instance jetable), `startup.py` (ce qu'une instance lancée
  prépare avant de servir : compte MySQL de l'API, vues, administrateur, sondes), `compose_tags.py` (lignes
  `# si:` des fragments compose), `dev_hooks.py` (hooks de pré-commit, posés par
  `bootstrap.py`), `security.py` (certificats :
  `python -m launcher.security`), `tools.py`, `tests/`.
  `bootstrap.py` lance `Learnagement.py` avec `uv run`. Chaque composant Python (la racine pour
  le lanceur, `app/api/`, `app/dashboards/`, `app/importers/`, `app/assistant/`, `deploy/kubernetes/`, `tests/integration/`, `tests/e2e/`) a son
  `pyproject.toml` et son `uv.lock`.
- `app/` : ce qui tourne en production, une application par dossier (`docs/architecture.md`) ;
  chacune porte son `Containerfile`, son `container/` (entrypoint, configuration copiée dans
  l'image), son `.containerignore` et son `compose.yaml`, un fragment que le lanceur assemble
  (chemins relatifs à `deploy/`). Les anciens chemins : `docs/moved.md`. `app/projects/` : les
  projets promus depuis le lab (`learnagement#T-65`). `app/portal/` : la
  porte d'entrée, à construire (learnagement#T-41), un README seulement.
- `lab/` : pour apprendre, rien n'y part en production ; `README.md` (le tableau pour choisir),
  un dossier par langage (`php/`, `python/`, `javascript/`, `java/`, `csharp/`, `go/`, `rust/`,
  leur kit à venir avec learnagement#T-50) ; `lab/javascript/nextjs/` : le front Next.js
  (`app/`, proxy vers l'API), lancé en dev seulement, son conteneur rangé comme ceux de `app/`.
- `packages/env_manifest/` : bibliothèque Python autonome (zéro import de Learnagement, zéro
  dépendance externe, son propre `pyproject.toml` et `uv.lock`) qui lit un manifeste déclaratif
  TOML (`deploy/env.manifest.toml`), valide les valeurs aux frontières et génère l'environnement
  minimal de chaque conteneur.
- `deploy/` : `env.skeleton`, `env.dev`, `env.prod` (les modèles des `.env`), `env.manifest.toml`
  (manifeste déclaratif des variables par conteneur), `compose/` (les
  fragments des services sans application : MySQL, sa sauvegarde, phpMyAdmin, ETL, `_head`,
  `_tail`), `backup/` (`backup.sh`, la sauvegarde quotidienne de la prod), `phpmyadmin/`,
  `certs/` (ignoré : les certificats de `python -m launcher.security`), `kubernetes/` (socle
  préliminaire, rien de déployé : `base/` Kustomize, `images/`, `validation/`, `validate_base.py`) ; le lanceur y écrit
  `deploy/compose.yaml` (ignoré).
- `archive/` : le code mort gardé pour mémoire (vide pour l'instant).
- `app/api/` : l'API FastAPI (`app.py`) ; `api/` (routes, `dependencies/`), `auth/` (LNM et
  `authenticate_cas/`), `access_control/` (règles, prédicats, responsabilités), `domains/` (requêtes métier par
  domaine : `import_ade/` (séances prévues d'ADE), `lnm_university/`, `maquette_module/`, `lnm_etudiant/`, `lnm_evaluation/`, `lnm_mobility_assignment/`…, en snake_case ; les tables SQL gardent leur casse), `models/`, `db/` (connexion
  SQLAlchemy), `tools/` (`export_openapi.py` : le schéma `app/api/openapi.json`), `tests/`
  (pytest) ; les couches import-linter sont dans `pyproject.toml`.
- `app/web/` : le front principal, en PHP (Apache) ; `index.php` + `utils/router.php`, `hash_pwd.php` (hash bcrypt pour les bêta-testeurs), `views/`
  (pages, dont `views/legal/` (mentions, données, accessibilité), `views/dashboard/mobility-admin/`, `views/dashboard/stage/`), `components/`, `locales/` (dictionnaires FR/EN, lus par `utils/i18n.php` ; leur section `js` arrive au navigateur par `scripts/i18n.js`), `scripts/` (`dependance_module/`, `mobility-admin/`, `mobility-map/` : les deux cartes de mobilité),
  `container/web-libraries.json` (les bibliothèques des pages : versions dans `package.json`, servies par
  Apache sous `/lib/`, aucune d'un CDN), `utils/apiProxy.php` (appels à l'API), `theme/` (dont `theme/theme/`, `theme/mobility-map-streetview/`), `assets/` ; `tests/` (tests Node du JavaScript,
  `pnpm --dir app/web test`) ; `tools/run.sh` (PHP, ou podman sans PHP) et la
  configuration de PHP-CS-Fixer, PHPStan, deptrac, ESLint, Prettier (`package.json`).
- `app/dashboards/` : les tableaux de bord Dash (`main.py`, `identity.py` (jeton, identifiant et rôle lus au serveur, jamais dans la page), `clock.py` (date du jour à Paris), `core/logging.py` (journal), `main_app/`, `pages/` : un paquet par domaine (`attendance/`, `competencies/`, `curriculum/`, `deliverables/`, `grades/`, `internships/`, `people/`, `teaching_load/`), plus `checks_administratif/`, `checks_tools.py` et `dependances_new.py` en attente de T-49), `apc_dash/` (approche par compétences, sans préfixes `apc20_`/`app_` : `chatbot_tools/`, `competence_ac/`, `heatmap_apc/`, `ens_contribution/`, `ens_fiche_module/`, `ens_reseau_gaps/`, `metier_orientation/`, `reseaupolytech_etudiant/`, `polytech_rag/` : l'assistant qui lit les PDF, sans index).
- `app/assistant/` : le paquet `learnagement_assistant`, la recherche vectorielle de l'assistant APC
  (RAG : PDF → morceaux → vecteurs → index FAISS ; commandes `learnagement-assistant-chunks` et
  `-index`), hors de l'image Dash ; pas encore en production. `app/assistant/service/` : API IA
  FastAPI (`learnagement-ai-service`, projet `uv`, Ollama + Qdrant + routeur JSON + `eval/routing/`).
- `app/importers/` : le paquet `learnagement_scraping` (commande `learnagement-scraping`) : `parsers.py`
  (HTML vers données), `browser.py` (Selenium), `api_client.py` (écritures, par l'API), `cli.py`,
  `ical_sync.py` (instantanés d'ADE), `ade_import.py` et `ade_cli.py` (leur envoi à l'API) ;
  `out/` est ignoré.
  `app/importers/scripts/` : les scripts autonomes de l'équipe (`ical2json.py` + `ical2json_lib/`
  emplois du temps ADE, `scrape_maquette.py` + `scrape_maquette_lib/` catalogue des formations, `scrapped_data/` :
  leurs sorties, ignoré). La comparaison maquette, heures saisies, emploi du temps est la commande
  `matching` du paquet (`learnagement_scraping/matching/`).
- `database/` : `migrations/` (schéma, migrations versionnées `VX.Y.Z__*.sql`), `open-data/`
  (jeux de données libres), `fake-data/` (README du jeu fictif, généré par `launcher/fake_data/`),
  `tools/` ; `database/data/` et `database/backup/` sont privés et
  ignorés.
- `docs/` : la documentation (`README.md` en est l'index) ; `runbook.md` (le carnet d'exploitation : installer, mettre à jour, restaurer, pannes) ; `architecture.md` (la cible : `app/`
  pour la production, `lab/` pour apprendre, et ses étapes), `glossary.md` (le nom de chaque mot
  du métier dans le code), `docs/mobility/` pour le module de mobilité, `kubernetes/` pour le socle Kubernetes, `adr/` (une décision
  d'architecture par fichier). `CONTRIBUTING.md`, à la
  racine : comment contribuer aujourd'hui ; `SECURITY.md` : comment signaler une faille.
- `docs/backlog/` : le travail à faire ; `charter.toml` : les règles vérifiées ;
  `.claude/rules/ion-repo/` : les règles d'ion-repo pour Claude.
- `tests/integration/` : les contrats entre services, sans base ni conteneur.
- `tests/e2e/` : le parcours Playwright de bout en bout sur une instance jetable (`Learnagement.py e2e`).
- `.github/` : `workflows/ci.yml` (la CI d'une release), `workflows/kubernetes-images.yml` (images
  Kubernetes, à la main seulement), `pr-report.yml` et `pr-comment.yml` (le
  rapport commenté sur chaque PR), `scripts/` (le calcul de ce rapport ; `student_branches.py`
  et ses modules : ce que font les branches des étudiants sur `upstream`, `docs/git.md`, avec leurs
  tests ; `check_docs.py` : liens internes et numéros d'ADR, `test_dependabot.py` : verrous et
  Containerfile couverts), `student-branches.toml` (les branches déjà examinées), `CODEOWNERS`,
  `unverified-rules.txt` (les règles appliquées en relecture, lu par `charter.toml`).

## Notes

- Les branches de Flavien : `main` (production), `prerelease`, `dev` (intégration), puis
  `feature/`, `bugfix/`, `refactor/`… (`docs/git.md`). Son dépôt est le remote `upstream`, le
  fork `antoine-tena/learnagement` est `origin`. Le fork intègre sur `develop` et livre par
  `release/vX.Y.Z` puis `main` ; `upstream/dev` se fusionne dans `develop` à chaque synchro.
  Un changement pour Flavien part d'une branche créée depuis `upstream/dev` à jour (suffixe
  `-pr`), avec seulement les commits de son sujet ; jamais `main` ni `develop` en PR. Jamais plus
  de deux PR ouvertes à la fois chez lui, les suivantes attendent sur leur branche. Titre et
  corps de la PR : `docs/pull-request-flavien.md` (le ticket réécrit pour lui).
- Les `.env` sont générés par le lanceur à partir de `deploy/env.skeleton` et
  `deploy/env.<env>`, puis filtrés par conteneur dans `deploy/.env.<conteneur>` d'après
  `deploy/env.manifest.toml` (`packages/env_manifest/`) : on ne les édite jamais à la main dans
  les sous-dossiers. Le web (`app/web/`, servi par Apache) n'en reçoit pas de copie sur disque et
  compose ne lui passe que `deploy/.env.web`.
- Des étudiants travaillent sur le repo par promotion : on ne casse pas une interface (route de
  l'API, variable d'environnement, commande du lanceur) sans le signaler dans le README.
- Un nom dans le code (variable, fonction, fichier, dossier) prend le mot de `docs/glossary.md` ;
  un mot qui manque y est ajouté dans le même commit.
