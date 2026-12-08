# learnagement#T-60 · Reprendre dev : le front PHP
- **Type**: task
- **Priority**: 🟠 important
- **Status**: in progress — branch feat/t60-dev-web, since 2026-12-08; code fait, reste la fusion par l'orchestrateur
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

- [x] `utils/apiProxy.php` (adresse du client, en-têtes), `utils/endpoint.php`, `api.php`, `index.php`
- [x] Connexion : `views/base/@post/login.php`, `views/base/login.php` ; le message du 429 reste
- [x] Stages : `create_stage.php`, `stage.php`, l'entrée de menu de `layouts/dashboard.php`
- [x] Les corrections des cartes et de l'administration de la mobilité, dans les fichiers découpés
- [x] `hash_pwd.php`, l'outil de Flavien pour ses bêta-testeurs, repris tel quel
- [x] Aucun jeton, mail, nom ni réponse CAS dans les logs ou la page (`login.php`, `index.php`,
      `utils/cas.php`, `utils/endpoint.php`) : l'id seulement
- [x] PHPStan, PHP-CS-Fixer, deptrac et `pnpm --dir app/web test` verts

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

- `app/web/` : le PHP lit `INTERNAL_PROXY_SECRET` (secret partagé avec l'API, posé dans l'en-tête
  `X-Internal-Token`) et `TRUSTED_PROXY_IPS` (adresses ou CIDR de Traefik : `X-Forwarded-For` n'est
  cru que de elles) ; il envoie l'adresse du client à l'API dans `X-Client-IP`.
- `INSTANCE_URL` porte le protocole (`https://domaine`) pour le web (retour CAS) : `FRONT_PHP_PROTOCOL`
  n'y sert plus. Cela suppose que `deploy/env.*` (learnagement#T-59) le pose ainsi.
- `app/web/hash_pwd.php` : l'outil de Flavien qui rend un hash bcrypt compatible avec l'API, pour les
  bêta-testeurs ; ne pas l'exposer publiquement.
- Carte du repo (`CLAUDE.md`), ligne `app/web/` : ajouter `hash_pwd.php` à côté de `index.php`.
## Bilan

Commits de la branche : c44a0c30, c1b803f3, 0f979081, 99db0768, 1f8f810a, c973d467.

| Source | Sort |
|---|---|
| e878a4ee (proxy Traefik) | reporté : journal de l'appel sans données ni jeton (c1b803f3) |
| 7befe103 (sécurise la prod) | reporté : le secret part dans `forwardToBackend`, pour tous les appels et non le seul login (c44a0c30) ; le log « JWT key defined » écarté, il n'apporte rien |
| 0bc20d7d (limite de débit) | reporté sous les noms du contrat `X-Client-IP`, `X-Internal-Token`, `INTERNAL_PROXY_SECRET`, `TRUSTED_PROXY_IPS` (c44a0c30) ; le 429 garde le message du fork (`loginFailure.php`) ; l'IP complète n'est pas journalisée ([PERSONAL-DATA]) |
| c102d6c0 (URL d'instance) | reporté : `INSTANCE_URL` sans `FRONT_PHP_PROTOCOL` dans `index.php` et `login.php` ; lignes de jeton commentées retirées des cartes (c1b803f3, c973d467) ; dépend de `deploy/env.*` (T-59) |
| 84707726 (hash_pwd) | reporté tel quel (0f979081) ; le bout touchant `@post/login.php` était déjà dans le fork |
| dd33b713 (403 sans exception) | reporté dans `endpoint.php` (c1b803f3) ; correction du `mobility-admin.php` reportée dans les fichiers découpés (1f8f810a) |
| fe294e89 (cartes, mobilité) | reporté : query string de `api.php`, délais curl, appels `/api.php?path=` des scripts découpés (dont la chaîne `"…${…}"` qui n'interpolait pas), détail de l'erreur, test de non-régression ; `connectDB.php` : absent du fork, rien à faire ; bloc des quotas par filière commenté chez Flavien : écarté, le conteneur n'existe dans aucune vue et le fork le garde par `if (container)` ; message d'erreur `Invalid path: <chemin>` écarté (renvoie l'entrée du client) |
| 85284b9d, 40b43dca, 512a1886 (stages) | reportés (99db0768) : menu Stage, étudiants du périmètre (`get_etudiants_stage_assignable`, route de T-58), `maxlength` 50 |
| 44441b77 (maquette) | reporté pour `stage.php` : titre sans « Promotion 2023–2024 », dans `stage/kpis_toolbar.php` (99db0768) |

Logs : `index.php`, `login.php`, `cas.php`, `endpoint.php` ne journalisent plus jeton, mail, nom, ticket ni réponse CAS ; l'id seulement. Le web n'affiche plus l'utilisateur ni le message d'un jeton invalide.
Vérifié : PHPStan, PHP-CS-Fixer, deptrac et `pnpm test` verts (12 tests, 4 ajoutés : `client-ip`, `mobility-admin-api-path`).
