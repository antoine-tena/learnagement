# learnagement#T-60 · Reprendre dev : le front PHP
- **Type**: task
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-08
- **Effort**: M · **Owner**: @antoine-tena · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `app/web/` sauf `Containerfile`, `container/`, `compose.yaml`, `.containerignore` ; migration non ; contrat d'API non
- **Origin**: `origin/dev` 44441b77

Contrat partagé par learnagement#T-58, learnagement#T-59 et learnagement#T-60 (les noms de Flavien
remplacent ceux du fork, posés le 2026-12-08 et jamais publiés en production) : variable
`INTERNAL_PROXY_SECRET` (au lieu de `PROXY_SHARED_SECRET`), en-têtes `X-Client-IP` et
`X-Internal-Token` (au lieu de `X-Forwarded-For` et `X-Proxy-Token`) du PHP vers l'API,
`TRUSTED_PROXY_IPS` lue par le PHP pour croire Traefik.

- [ ] `utils/apiProxy.php` (adresse du client, en-têtes), `utils/endpoint.php`, `api.php`, `index.php`
- [ ] Connexion : `views/base/@post/login.php`, `views/base/login.php` ; le message du 429 reste
- [ ] Stages : `create_stage.php`, `stage.php`, l'entrée de menu de `layouts/dashboard.php`
- [ ] Les corrections des cartes et de l'administration de la mobilité, dans les fichiers découpés
- [ ] `hash_pwd.php`, l'outil de Flavien pour ses bêta-testeurs, repris tel quel
- [ ] Aucun jeton, mail, nom ni réponse CAS dans les logs ou la page (`login.php`, `index.php`,
      `utils/cas.php`, `utils/endpoint.php`) : l'id seulement
- [ ] PHPStan, PHP-CS-Fixer, deptrac et `pnpm --dir app/web test` verts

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
