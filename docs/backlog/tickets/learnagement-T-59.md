# learnagement#T-59 · Reprendre dev : le lanceur, Traefik et les images
- **Type**: task
- **Priority**: 🟠 important
- **Status**: in progress — branch feat/t59-dev-launcher, since 2026-12-08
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

- [ ] Traefik et le proxy du socket en production (modes `local` et `domain`), docker et podman ; le
      socket de podman vient de son chemin réel ; ce qui n'a pas pu être lancé est dit
- [ ] Les URL publiques et les nouvelles variables d'`env.py` dans `deploy/env.*`
- [ ] Les cibles `dev` et `prod` des images : code dans l'image en production, plus monté
- [ ] `Learnagement_Security.py` → `launcher/security.py` ; `docker.py`, options de sauvegarde
- [ ] `INTERNAL_PROXY_SECRET` généré, ajouté au démarrage à un `.env` qui ne l'a pas
- [ ] Le `.env` n'entre jamais dans l'image ni sous la racine du web : test sur le
      `.containerignore` de chaque application, et les tests existants restent verts
      (`test_env_never_lands_under_the_web_root`, `app/web/tests/apache-hidden-files.test.mjs`)
- [ ] phpMyAdmin reste hors de la production par défaut (décision en attente de Flavien), mais son
      routage Traefik avec mot de passe est porté : l'ajouter à la liste `prod` suffit (test)
- [ ] La sauvegarde quotidienne (`data_mysql_backup`) reste en production
- [ ] `docs/prod.md` décrit Traefik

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

## Bilan
