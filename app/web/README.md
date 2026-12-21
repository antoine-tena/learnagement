# Le web

Le front principal, en PHP sous Apache. Il ne lit jamais la base : il appelle l'API
(`utils/apiProxy.php`, `api.php`).

- `index.php` et `utils/router.php` : l'entrée et les routes.
- `views/` : les pages ; `components/` : les morceaux de page ; `scripts/` : leur JavaScript ;
  `theme/`, `assets/` : styles et images.
- `tests/` : les tests Node du JavaScript et de la configuration d'Apache.
- `package.json` : les bibliothèques des pages, à version exacte (voir plus bas).
- `Containerfile`, `container/` (vhosts, PHP, entrypoint), `compose.yaml` : son conteneur.
- `hash_pwd.php` : l'outil de Flavien qui rend un hash bcrypt compatible avec l'API, pour les
  bêta-testeurs.

Le PHP lit `INTERNAL_PROXY_SECRET` (envoyé à l'API dans `X-Internal-Token`, avec l'adresse du
client dans `X-Client-IP`) et `TRUSTED_PROXY_IPS` (Traefik) ; `INSTANCE_URL` porte le protocole
(retour CAS).

## Les bibliothèques des pages

Aucune ne vient d'un CDN. À la construction de l'image, pnpm installe les versions de
`pnpm-lock.yaml` et `container/web-libraries.mjs` copie les fichiers listés dans
`container/web-libraries.json` ; Apache les sert sous `/lib/<paquet>@<version>/`, avec un cache
d'un an. Monter une version : `package.json` **et** les adresses dans les pages, puis
reconstruire l'image (`python Learnagement.py start --rebuild`, en dev aussi : `/lib/` est dans
l'image, pas dans le dossier monté). Seules adresses extérieures : les tuiles d'OpenStreetMap et,
si `GOOGLE_MAPS_API_KEY` est renseignée, Google Maps.

```bash
app/web/tools/run.sh vendor/bin/phpstan analyse   # le PHP (PHP de la machine, sinon podman)
pnpm --dir app/web test                           # le JavaScript
```
