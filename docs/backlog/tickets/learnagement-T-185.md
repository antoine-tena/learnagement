# learnagement#T-185 · Pouvoir faire tourner Learnagement sans Flavien
- **Type**: task
- **Priority**: 🟠 important
- **Status**: to verify — branch feat/t186-t185-legal-handover ; manquent la personne (décision de
  Flavien) et son essai du carnet, seule, sur une machine vide
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `docs/prod.md`, `docs/` ; migration non ; contrat d'API non
- **Origin**: `docs/architecture.md` : « un seul mainteneur »

Une seule personne connaît le serveur, relit les PR et déploie. Un congé suffit à tout arrêter.

## Pistes, à choisir ou à remplacer

- [x] Un carnet par situation : le site ne répond plus, la base est pleine, une fuite, un certificat
      expiré
- [ ] Une deuxième personne suit le carnet, seule, sur une instance jetable ; ce qui la bloque est à
      réécrire
- [ ] Qui, à l'université, peut être cette deuxième personne ? À décider par Flavien

## Décidé le 2026-12-22

- Le carnet est `docs/runbook.md` ; `docs/prod.md` reste le détail de chaque réglage.
- L'instance est confiée à systemd (unité utilisateur) : `start` reste au premier plan, et fermer le
  terminal arrêtait le site.
- `launcher/tests/test_runbook.py` et `test_readme_commands.py` échouent si le carnet cite une
  commande du lanceur, un conteneur, un service ou une variable qui n'existe plus.

Essayé par un agent, sur une instance jetable réduite à la base, aux migrations et à la sauvegarde
(sans le site, l'API ni Traefik) : `generate-env`, certificats, démarrage et arrêt par systemd,
sauvegarde, liste des instantanés, purge des journaux MySQL, une migration de plus, retour en arrière
par `restore-backup`. Un démarrage a échoué une fois sur une erreur de podman (`flyway` introuvable
dans son image), sans cause trouvée ; relancé, il a abouti.

Pas essayé : l'installation complète sur une machine vide, le mode `domain`, `rotate-secrets`, le
certificat interne expiré, une restauration sur un serveur neuf.

## Files

- `docs/runbook.md` — source of truth
- `docs/prod.md` — edit
- `launcher/tests/test_runbook.py` — create

## Done when

Quelqu'un d'autre que Flavien installe, met à jour et restaure une instance avec la doc seule.
