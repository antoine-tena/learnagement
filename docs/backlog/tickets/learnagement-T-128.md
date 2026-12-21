# learnagement#T-128 · S'abonner à son emploi du temps depuis son téléphone
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/api/domains/`, `app/web/views/dashboard/people/profile/` ; migration oui (jeton d'abonnement) ; contrat d'API oui
- **Origin**: idée, 2026-12-21, à partir de `GET /etudiants/{id}/edt`

Learnagement connaît les séances, les rendus et les stages, mais il faut l'ouvrir pour les voir. Un
lien iCal les mettrait dans l'agenda de chacun.

## Pistes, à choisir ou à remplacer

- [ ] Un agenda qu'ADE n'a pas : rendus, soutenances, dates de mobilité
- [ ] Le lien vaut un mot de passe : un jeton par personne, révocable depuis le profil, limité à
      cette lecture
- [ ] À quelle fréquence les téléphones relisent-ils ?

## Files

- `app/api/domains/lnm_rendu_module.py` — source of truth des rendus
- `app/web/views/dashboard/people/profile/view.php` — edit

## Done when

Le lien s'ajoute dans un agenda Google et Apple, montre un rendu fictif, et ne répond plus après
révocation.
