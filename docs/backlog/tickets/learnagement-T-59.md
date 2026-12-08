# learnagement#T-59 · Reprendre dev : le lanceur, Traefik et les images
- **Type**: task
- **Priority**: 🟠 important
- **Status**: done — branch feat/t59-dev-launcher, check vert ; reste le cookie `lnm_token` en mode domain (question dans le Bilan)
- **Opened**: 2026-12-08
- **Effort**: L · **Owner**: @antoine-tena · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `launcher/`, `deploy/`, `bootstrap.py`, `Learnagement.py`, `Containerfile`, `container/`, `compose.yaml` et `.containerignore` de chaque application ; migration non ; contrat d'API non
- **Origin**: `origin/dev` 44441b77

Contrat partagé par learnagement#T-58, learnagement#T-59 et learnagement#T-60 (les noms de Flavien
remplacent ceux du fork, posés le 2026-12-08 et jamais publiés en production) : variable
`INTERNAL_PROXY_SECRET` (au lieu de `PROXY_SHARED_SECRET`), en-têtes `X-Client-IP` et
`X-Internal-Token` (au lieu de `X-Forwarded-For` et `X-Proxy-Token`) du PHP vers l'API,
`TRUSTED_PROXY_IPS` lue par le PHP pour croire Traefik.

- [x] Traefik et le proxy du socket en production (modes `local` et `domain`), docker et podman ; le
      socket de podman vient de son chemin réel ; ce qui n'a pas pu être lancé est dit
- [x] Les URL publiques et les nouvelles variables d'`env.py` dans `deploy/env.*`
- [x] Les cibles `dev` et `prod` des images : code dans l'image en production, plus monté
- [x] `Learnagement_Security.py` → `launcher/security.py` ; `docker.py`, options de sauvegarde
- [x] `INTERNAL_PROXY_SECRET` généré, ajouté au démarrage à un `.env` qui ne l'a pas
- [x] Le `.env` n'entre jamais dans l'image ni sous la racine du web : test sur le
      `.containerignore` de chaque application, et les tests existants restent verts
      (`test_env_never_lands_under_the_web_root`, `app/web/tests/apache-hidden-files.test.mjs`)
- [x] phpMyAdmin reste hors de la production par défaut (décision en attente de Flavien), mais son
      routage Traefik avec mot de passe est porté : l'ajouter à la liste `prod` suffit (test)
- [x] La sauvegarde quotidienne (`data_mysql_backup`) reste en production
- [x] `docs/prod.md` décrit Traefik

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

- Production : `python Learnagement.py start --env prod` demande le mode de Traefik (`local`, par
  défaut, avec une autorité locale à installer sur les postes ; `domain`, avec Let's Encrypt) puis
  sert le web sur `www.<hôte>` et Dash sur `dash.<hôte>`, ou sur `FRONT_PHP_PORT` et
  `FRONT_DASH_PORT` en mode local. Détail : `docs/prod.md`.
- En production le code est dans l'image (cible `prod`), rien n'est monté : le démarrage reconstruit
  l'image. En dev, le code reste monté (cible `dev`).
- Options du démarrage : `--docker-options` et `--from-scratch` (les anciens `--docker_option`,
  `--docker_options` et `--from_scratch` restent acceptés).
- Variables : `INSTANCE_URL`, `FRONT_PHP_URL` et `FRONT_DASH_URL` portent leur protocole ;
  `INTERNAL_PROXY_SECRET` est généré au démarrage s'il manque ; `TRAEFIK_MODE`, `DOMAIN`,
  `ACME_EMAIL`, `ACME_STAGING`, `TRAEFIK_API_PORT` (tableau de bord sur 127.0.0.1 seulement).
- Hors terminal, les questions de la production se lisent dans `ANSWER_TRAEFIK_MODE`,
  `ANSWER_DOMAIN`, `ANSWER_ACME_EMAIL`, `ANSWER_PMA_USER`, `ANSWER_PMA_PASSWORD`.
- phpMyAdmin reste hors de la production (learnagement#T-45) ; la sauvegarde quotidienne y reste.

## Bilan

Branche `feat/t59-dev-launcher`, `antoine-tena` fusionné (T-58, T-60, T-61, T-62 y étaient). Tests
du lanceur : `uv run pytest launcher/tests`, 138 verts. Traefik n'a pas été lancé de bout en bout
(ni docker ni podman) : la compose générée est testée (YAML, labels, ports, volumes), pas
démarrée.

| Commit source (Flavien) | Sort |
|---|---|
| e878a4ee Traefik et proxy du socket | reporté : `deploy/compose/traefik.yml`, `socket_proxy.yml` |
| f08af6d1 socket protégé, tentatives limitées | reporté : proxy en lecture seule, socket du moteur à son chemin réel |
| 7befe103 production sécurisée | reporté : images `prod`, `.env` hors image, API de Traefik sur 127.0.0.1 |
| 0bc20d7d sécurité, casse | reporté : `launcher/security.py`, `ANSWER_*` ; reste de la sécurité dans T-58 à T-61 |
| e10bfa13 adresses affichées | reporté : `launcher/access_urls.py` |
| fa82fd85, 116fe72e Traefik local, routes publiques | reportés : mode `local`, `launcher/local_cert.py`, routes par sous-domaine |
| 86f38f58 domaine local (bug) | reporté : règles `Host()` jointes par `\|\|`, domaine local de `launcher/public_urls.py` ; les requirements n'existent plus (uv) |
| c102d6c0 env et URL | reporté : `public_urls.py`, `INSTANCE_URL` avec protocole ; la partie Dash est dans T-61 |
| 8922643c env critique | reporté : `instance.switch_env` régénère le `.env` |
| ae29e6d1, 0fed8de6, b78fcedc port de phpMyAdmin | déjà présents : `PHPMYADMIN_PORT`, entrée `ep_phpmyadmin` (test) ; l'option de sauvegarde : `backupdb --backup_folder` |
| 5c97d0c8 nom du conteneur MySQL | déjà présent : `db.mysql_container()` (`data_mysql`) |
| 99ca5ddd graphviz | déjà présent : `app/dashboards/Containerfile` |
| 6b6e9d6b rebuild hors `main` en prod | reporté en plus sûr : la production reconstruit toujours (`_production_options`) ; le reste (ajout d'étudiants) hors périmètre |
| cf94d49a, fe294e89 nettoyage, carte de mobilité | écartés ici : code mort ou API et web, autres tickets |

**Cookie `lnm_token` entre le web et Dash (point non tranché).** Sur `origin/dev` 44441b77,
Flavien ne règle rien : le web redirige vers `SERVER_NAME:FRONT_DASH_PORT` avec `?jwt_token=` dans
l'URL (même hôte, autre port), sans cookie ni domaine de cookie ; ses routes par sous-domaine
(`www.`, `dash.`) existent pourtant, et son redirigeur ne les suit pas. Chez nous, en mode local
(même hôte, ports) le cookie sans `Domain` arrive à Dash : rien à changer. En mode `domain`
(`www.<DOMAIN>` et `dash.<DOMAIN>`) il n'arrive plus, et `app/web/views/dashboard/python.php`
construit encore l'adresse de Dash par `SERVER_NAME:FRONT_DASH_PORT` au lieu de `FRONT_DASH_URL`.
Rien n'est changé ici (code du web et de Dash hors des `Touches`). Choix à faire : (a) `Domain=<DOMAIN>`
sur le cookie en mode `domain` : le plus court, mais le cookie part aussi à `phpmyadmin.<DOMAIN>` ;
(b) Dash sur le même hôte que le web par chemin (`/dash`, route Traefik `PathPrefix`), cookie sans
`Domain` : le plus étroit, mais Dash doit connaître son préfixe d'URL ; (c) revenir au jeton dans
l'URL, écarté par T-61.
