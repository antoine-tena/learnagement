# learnagement#T-96 · Une bibliothèque indépendante : chaque conteneur ne reçoit que ses variables
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: review
- **Opened**: 2026-12-12
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude opus low, refactor/t96-env-library
- **Touches**: nouveau paquet (dossier à choisir, hors de `launcher/`), `launcher/env.py`, `launcher/env_secrets.py`, `app/*/compose.yaml`, `deploy/compose/`, `deploy/env.*`, lecture de la configuration dans `app/api/`, `app/dashboards/`, `app/importers/`, `app/assistant/` ; migration non ; contrat d'API non
- **Origin**: mail de Flavien du 2026-12-11 ; `upstream/dev` a déjà sorti le `.env` des applications (`6f04cdf2`, `c102d6c0`, `8c099855`)

Flavien : le lanceur génère le `.env` et envoie le fichier entier à tous les conteneurs, « ce
n'est pas propre ». Chaque conteneur ne doit avoir que les variables dont il a besoin, ce qui
demande une description de qui a besoin de quoi, portée par **une bibliothèque indépendante de
Learnagement, même si elle est à l'intérieur du projet**. Il n'a pas cherché si elle existe déjà.

- [x] Chercher l'existant d'abord (outils qui décrivent les variables par service et produisent
      l'environnement de chacun) ; retenir ou écarter chacun avec sa raison dans `docs/adr/`
      ([NEW-DEPENDENCY] si une dépendance est retenue) — voir `docs/adr/0004-manifeste-variables-par-conteneur.md`
- [x] Relever, par conteneur, les variables lues (nom, où, défaut, secret ou non) ; doublons et
      noms divergents (`INSTANCE_SECRET` encore lu dans `app/assistant/service` vs `JWT_SIGNING_KEY`,
      `CAS_ALLOWED_GROUPS` lu dans `app/web/utils/cas.php` vs `CAS_ALLOWED_GROUPS_4_*` dans `env.skeleton`,
      `PHP_BACKEND_DOCKER_URL` dans Next.js, `FRONT_NEXTAUTH_URL_URL` absent ici)
- [x] La description : un fichier déclaratif (`deploy/env.manifest.toml` : variable, conteneurs
      qui la reçoivent, secret, défaut, validation) ; la bibliothèque (`packages/env_manifest/`)
      le lit, valide les valeurs ([VALIDATE-AT-BOUNDARIES]) et produit l'environnement de chaque
      conteneur
- [x] Indépendante : son propre `pyproject.toml` (`requires-python = ">=3.14"`), `uv.lock`, aucun
      import de Learnagement, zéro dépendance runtime, ses tests (`uv run pytest`), utilisable par
      un autre projet ; le lanceur l'appelle via `launcher/env_propagation.py`
- [x] compose passe à chaque conteneur seulement ses variables (`.env.<conteneur>`) ; le PHP aussi
      (`.env.web`, plus le `.env` entier en `env_file`)
- [x] Aucun nom de variable publié ne change sans ligne dans le README ; carte du repo à jour
- [ ] Proposée à Flavien (learnagement#T-89), après learnagement#T-95

## Tests attendus
| Cas | Attendu |
|---|---|
| Environnement produit pour `web` | ni mot de passe root MySQL, ni clé JWT s'il ne les lit pas |
| Variable requise absente | arrêt avec son nom, jamais sa valeur |
| Variable lue par un conteneur mais absente de la description | un test le signale |
| `python Learnagement.py start` sur une instance existante | mêmes services, mêmes réponses qu'avant |
| La bibliothèque seule (`uv run pytest` dans son dossier) | verte sans le reste du repo |
