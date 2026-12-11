# 0004 · Un manifeste déclaratif et une bibliothèque indépendante pour isoler les variables par conteneur

Décision liée au ticket `learnagement#T-96` (suite au mail de Flavien Vernier du 2026-12-11).

## Contexte

Le lanceur génère un fichier `.env` unique à la racine puis le recopie dans chaque dossier
d'application et dans `deploy/.env`, passé tel quel aux conteneurs via `env_file`. Chaque
conteneur reçoit ainsi l'ensemble des secrets de la plateforme — par exemple `app/web/` (PHP)
reçoit `MYSQL_ROOT_PASSWORD`, `JWT_SIGNING_KEY` ou `BACKUP_PASSWORD` alors qu'il ne les lit pas.

Flavien demande que chaque conteneur ne reçoive que les variables dont il a réellement besoin,
à partir d'une description déclarative portée par **une bibliothèque indépendante de Learnagement**
(utilisable par un autre projet, même si son code vit dans le dépôt).

## Décision

- Créer un paquet Python autonome `packages/env_manifest/` (zéro import de Learnagement, zéro
  dépendance tierce à l'exécution : uniquement la bibliothèque standard Python, dont `tomllib`),
  avec son propre `pyproject.toml` (`requires-python = ">=3.14"`), son `uv.lock` et sa propre
  suite `pytest`.
- Décrire les variables d'environnement dans un manifeste TOML unique (`deploy/env.manifest.toml`) :
  pour chaque variable, ses conteneurs destinataires (`containers`), son caractère secret
  (`secret`), son caractère obligatoire (`required`), sa valeur par défaut (`default`) et ses
  règles de validation runtime (`type`, `choices`, `pattern`, `min`, `max`).
- La bibliothèque charge le manifeste, valide les valeurs aux frontières (`[VALIDATE-AT-BOUNDARIES]`)
  et génère l'environnement minimal d'un conteneur donné (dictionnaire ou fichier `.env`), en
  mentionnant toujours le nom de la variable fautive dans les erreurs et **jamais sa valeur**.
- `launcher/env.py` appelle `env_manifest` pour produire un fichier `.env` dédié par conteneur
  (sous `deploy/.env.containers/<service>.env`, ignoré par Git), et chaque fragment `compose.yaml`
  (y compris `app/web/compose.yaml`) monte uniquement le fichier de son service.
- Un test scanner vérifie automatiquement que toute variable lue dans le code des conteneurs est
  déclarée dans `deploy/env.manifest.toml`.

## Ce que ça coûte

- Toute nouvelle variable d'environnement ajoutée dans un conteneur doit être déclarée dans
  `deploy/env.manifest.toml` (le scanner en CI empêche les oublis).
- Un paquet Python supplémentaire à maintenir dans le dépôt (`packages/env_manifest/`), avec sa
  propre boucle de tests.
- `deploy/.env` reste présent uniquement pour l'interpolation des fragments `compose.yaml` par
  `podman compose` / `docker compose`, mais n'est plus passé aux conteneurs en `env_file`.

## Écarté

- **`pydantic-settings`** : valide efficacement les variables à l'intérieur d'un processus Python,
  mais ne couvre ni les conteneurs non-Python (`app/web/` PHP, `lab/javascript/nextjs/`, MySQL,
  Traefik, Flyway, Keycloak), ni le découpage d'un `.env` maître en environnements isolés par
  service avant le lancement de Compose.
- **`dotenvx`** : outil orienté chiffrement multi-environnements (`.env` chiffrés dans Git). Ne
  modélise pas l'affectation déclarative d'une variable à un sous-ensemble de conteneurs et
  introduit un binaire externe hors écosystème Python/`uv`.
- **`varlock` (`@env-spec`)** : schéma déclaratif en commentaires `.env.schema` avec validation et
  masquage des secrets, mais conçu pour un service par schéma et adossé à l'écosystème Node.js.
- **`dotenv-linter`** : analyseur statique Rust pour la syntaxe des fichiers `.env` uniquement ;
  ne gère ni les conteneurs destinataires ni la génération de fichiers filtrés.
- **`envshield`** : vérifie un contrat `env.schema.toml` contre du code Python et des manifestes,
  mais ne produit pas les fichiers `.env` filtrés par conteneur et introduirait une dépendance
  externe jeune (`[NEW-DEPENDENCY]`).
- **Interpolation native Compose (`${VAR:?message}` dans `environment:`)** : détecte les variables
  manquantes au lancement, mais disperse la spécification dans plus de vingt fragments YAML sans
  inventaire central, sans validation de type/format, sans suivi du caractère secret et sans
  réutilisabilité hors Compose.
