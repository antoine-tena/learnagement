# learnagement#T-186 · Les pages légales de l'application
- **Type**: task
- **Priority**: 🟠 important
- **Status**: to verify — branch feat/t186-t185-legal-handover ; manquent les réglages de
  l'établissement et la validation du DPO (listes ci-dessous)
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/web/views/`, `docs/legal/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21 : ni mentions légales, ni page de confidentialité

L'application traite des notes, des absences et des vœux, sans dire à l'utilisateur ce qu'elle
garde, combien de temps, ni à qui s'adresser. `docs/legal/` a déjà une bonne part du contenu.

## Pistes, à choisir ou à remplacer

- [x] Mentions légales, confidentialité, et l'accessibilité avec learnagement#T-152
- [x] Écrites pour être lues par un étudiant, pas par un juriste
- [ ] Le registre des traitements de l'université connaît-il Learnagement ? Au DPO

## Décidé le 2026-12-22

- Les pages disent ce que le code fait. Un nom, une adresse ou un contact inconnu est un réglage ;
  vide, la page affiche « À compléter par l'établissement ».
- Pas de bandeau : les cookies servent au fonctionnement ou au choix de la langue (à confirmer par le
  DPO).

## Ce qui manque

À remplir dans le `.env` de production : `LEGAL_PUBLISHER`, `LEGAL_PUBLICATION_DIRECTOR`,
`LEGAL_HOSTING_PROVIDER`, `LEGAL_CONTACT`, `LEGAL_DPO_CONTACT`.

À valider par le DPO, détaillé dans `docs/legal/README.md` : le registre des traitements ; le
responsable de traitement et la base légale hors annuaire et mobilité ; la durée, et qui inscrit la
date de fin d'études (aucun code trouvé ne l'écrit, donc la purge automatique n'atteint personne sans
saisie) ; ce qui reste après l'anonymisation ; les sauvegardes ; la durée des journaux ; les services
qui reçoivent l'adresse IP ; les cookies ; le texte des trois pages.

## Files

- `app/web/components/footer.php` — edit
- `docs/legal/` — source of truth

## Done when

Les pages sont atteignables sans connexion depuis chaque écran, et validées par le DPO.
