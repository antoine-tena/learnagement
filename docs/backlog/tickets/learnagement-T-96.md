# learnagement#T-96 · Une bibliothèque commune pour lire le `.env` de chaque conteneur
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-12
- **Effort**: M · **Owner**: — · **Due**: — · **Session**: claude sonnet medium, refactor/t96-env-library
- **Touches**: `launcher/env.py`, `launcher/env_secrets.py`, `app/api/`, `app/dashboards/`, `app/importers/`, `app/assistant/` (lecture de la configuration), `app/*/compose.yaml`, `deploy/env.*` ; migration non ; contrat d'API non
- **Origin**: synchro learnagement#T-93 ; `upstream/dev` a refait son système de `.env` (`c102d6c0`, `6f04cdf2`, `8c099855` : URL calculées, plus de `.env` dans les applications)

Aujourd'hui le lanceur génère un `.env` puis le recopie dans chaque conteneur ; chaque
application le relit à sa façon (`os.getenv` épars, `pydantic-settings` dans l'API seulement),
avec des noms parfois différents pour la même valeur. Flavien a pris le même chemin : ne plus
copier de `.env` dans les applications et calculer les URL une fois.

- [ ] Relever, par conteneur, les variables lues (nom, où, valeur par défaut) ; les doublons
      et les noms divergents (`FRONT_NEXTAUTH_URL_URL` chez Flavien)
- [ ] Une petite bibliothèque Python partagée (paquet `uv` local, dépendance de chaque
      composant) : un modèle `pydantic-settings` par conteneur, validation au démarrage
      ([VALIDATE-AT-BOUNDARIES]), message clair sur la variable manquante, secrets jamais affichés
- [ ] compose passe à chaque conteneur seulement ses variables (`env_file` ou `environment`),
      plus de copie de `.env` dans les dossiers des applications
- [ ] Le PHP (`app/web/`) garde `env_file` ; ses noms alignés sur ceux de la bibliothèque
- [ ] Aucun nom de variable publié ne change sans ligne dans le README (`CLAUDE.md`, Notes)

## Tests attendus
| Cas | Attendu |
|---|---|
| Conteneur démarré sans une variable requise | arrêt immédiat, le nom de la variable dans le message, pas sa valeur |
| `python Learnagement.py start` sur une instance existante | même comportement qu'avant, aucun `.env` copié dans `app/*/` |
| Test unitaire par modèle | les valeurs par défaut et les URL calculées attendues |
| Secret mal formé | refusé, journal sans la valeur |
