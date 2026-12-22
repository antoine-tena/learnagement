# learnagement#T-116 · Une commande qui dit pourquoi Learnagement ne démarre pas
- **Type**: improvement
- **Priority**: 🟠 important
- **Status**: to verify — `doctor` sur un Windows et un macOS neufs (essayé sous Linux seulement), et l'erreur de roa250
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium
- **Touches**: `launcher/`, `README.md` ; migration non ; contrat d'API non
- **Origin**: commit de roa250, 2026-12-13 : « non testé a cause de probleme de lancement de learnagement »

Un étudiant a rendu du code sans pouvoir le lancer. Le premier démarrage est la première impression
du projet, et rien n'aide quand il échoue.

## Pistes, à choisir ou à remplacer

- [ ] Demander à roa250 l'erreur rencontrée : c'est le premier cas à couvrir
- [x] `python Learnagement.py doctor` : podman ou docker, mémoire, disque, ports pris, `.env`
      périmé, conteneur en échec et ses dernières lignes de journal
- [x] Chaque problème donne la commande qui le règle
- [ ] Essayer sur un Windows et un macOS neufs, pas seulement sous Linux

## Files

- `launcher/cli_extra.py` — edit
- `launcher/docker.py` — source of truth des commandes de conteneur
- `launcher/tests/` — test

## Done when

Port occupé, moteur de conteneurs arrêté et `.env` incomplet donnent chacun une phrase claire et une
commande ; aucun secret affiché.
