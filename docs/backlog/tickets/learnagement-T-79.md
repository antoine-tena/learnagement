# learnagement#T-79 · Un parcours de toutes les pages sur une instance lancée
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: to verify — `feat/t79-e2e-page-walkthrough`
- **Opened**: 2026-12-10
- **Effort**: M · **Owner**: @antoine-tena · **Due**: — · **Session**: claude sonnet high
- **Touches**: `tests/` (nouveau dossier de bout en bout), `launcher/` (commande), `.github/workflows/ci.yml` ; migration non ; contrat d'API non
- **Origin**: essai du 2026-12-10 ; learnagement#T-34, learnagement#T-32

Le 2026-12-10, un parcours à la main a trouvé en quelques minutes une page cassée pour tous après
une visite anonyme, des routes en 500 et dix pages de Dash en erreur, que les tests ne voyaient
pas. Il doit pouvoir se relancer.

- [x] Une instance jetable avec le jeu fictif, sans clavier ni Let's Encrypt : prévoir dans le
      lanceur les réponses qui manquent hors terminal (questions de la base) et des ports hauts
      pour Traefik (podman sans droits ne publie pas 80 ni 443)
- [x] Playwright : pour chaque compte de démonstration, connexion, chaque entrée des menus du web
      et de Dash, déconnexion ; d'abord un visiteur anonyme
- [x] Échec si : réponse 500, erreur dans la console, jeton dans une URL, page « No Token » pour un
      utilisateur connecté
- [x] Modes `local` et `domain` ; passkeys et CAS hors champ
- [x] En CI à la release seulement (trop long pour chaque commit, [FAST-CI])
- [ ] Vérification sur une instance complète (`uv run python Learnagement.py e2e --mode local` et `--mode domain`)

## Vérification locale (2026-12-11)
- `tests/e2e/test_guards.py` : 2 passed
- `launcher/tests/test_e2e.py` : 4 passed (dans les 192 tests de `launcher/tests/`)
- Reste à vérifier : exécution sur une instance complète (`uv run python Learnagement.py e2e --mode local` et `--mode domain`).
