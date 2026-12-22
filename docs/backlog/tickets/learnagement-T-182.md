# learnagement#T-182 · Changer tous les secrets en une commande
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: to verify — `rotate-secrets` sur une instance jetable (secrets changés, application qui répond, ancien mot de passe refusé, ancienne sauvegarde restaurée) ; seulement testé avec de faux conteneurs
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `launcher/env_secrets.py`, `launcher/cli_extra.py`, `docs/prod.md` ; migration non ; contrat d'API non
- **Origin**: learnagement#T-57 et mail du 2026-12-08 : la marche à suivre est manuelle et dans un ordre précis

Après une fuite, il faut changer les mots de passe dans la base puis dans le `.env`, sans se couper
l'accès. À la main, sous stress, c'est l'accident assuré.

## Pistes, à choisir ou à remplacer

- [x] Chaque secret avec sa façon de changer : la base, la clé des jetons (déconnecte tout le
      monde), les sauvegardes (l'ancienne clé doit rester utilisable)
- [x] Une étape ratée revient à l'état d'avant
- [x] Rappeler l'âge des secrets dans `doctor` (learnagement#T-116)

## Files

- `launcher/env_secrets.py` — edit
- `deploy/env.manifest.toml` — source of truth de la liste des secrets

## Done when

Sur une instance jetable, tous les secrets changent, l'application répond, l'ancien mot de passe est
refusé et une ancienne sauvegarde se restaure encore.
