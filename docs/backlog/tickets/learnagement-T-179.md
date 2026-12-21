# learnagement#T-179 · Les alertes de sécurité couvrent toutes les dépendances
- **Type**: bug
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: XS · **Owner**: — · **Due**: —
- **Session**: claude sonnet low
- **Touches**: `.github/dependabot.yml` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21

Dependabot ne surveille que `app/api` et Next. Les tableaux de bord, l'assistant, les imports, le
lanceur, le PHP (composer), le JavaScript du web et le module Rust n'y sont pas.

## Pistes, à choisir ou à remplacer

- [ ] Le fichier vient-il d'ion-repo ? Alors le corriger là-bas
- [ ] Un test qui compare la liste aux `uv.lock`, `pnpm-lock.yaml`, `composer.lock` et `Cargo.lock`
      du dépôt
- [ ] Les images de base des conteneurs aussi ?

## Files

- `.github/dependabot.yml` — edit

## Done when

Chaque fichier de verrouillage du dépôt est couvert, et en ajouter un sans le déclarer se voit.
