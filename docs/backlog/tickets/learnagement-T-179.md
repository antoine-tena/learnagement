# learnagement#T-179 · Les alertes de sécurité couvrent toutes les dépendances
- **Type**: bug
- **Priority**: 🟡 normal
- **Status**: blocked — waiting for ion-repo (`.github/dependabot.yml` y est généré)
- **Opened**: 2026-12-21
- **Effort**: XS · **Owner**: — · **Due**: —
- **Session**: claude sonnet low
- **Touches**: `.github/dependabot.yml` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21

Dependabot ne surveille que `app/api` et Next. Les tableaux de bord, l'assistant, les imports, le
lanceur, le PHP (composer), le JavaScript du web et le module Rust n'y sont pas.

## Pistes, à choisir ou à remplacer

- [ ] Le fichier vient-il d'ion-repo ? Alors le corriger là-bas
- [x] Un test qui compare la liste aux `uv.lock`, `pnpm-lock.yaml`, `composer.lock` et `Cargo.lock`
      du dépôt
- [x] Les images de base des conteneurs aussi : oui pour les `Containerfile` (écosystème `docker`)

## Files

- `.github/dependabot.yml` — edit

## Done when

Chaque fichier de verrouillage du dépôt est couvert, et en ajouter un sans le déclarer se voit.

## Reste, dans ion-repo

Le fichier vient du gabarit `template/.github/dependabot.yml.jinja` d'ion-repo, qui ne connaît que
les dossiers back et front. À changer là-bas : une entrée par dossier qui porte un verrou ou un
`Containerfile` (comme le fait déjà `add_dependabot` d'ion-score, à compléter de `composer` et
`cargo`), puis `ion repo update` ici. `.github/scripts/test_dependabot.py` liste ce qui manque
(`PENDING_IN_ION_REPO`) et échoue sur tout nouveau verrou ; vider la liste à la mise à jour.
