# learnagement#T-186 · Les pages légales de l'application
- **Type**: task
- **Priority**: 🟠 important
- **Status**: in progress — branch feat/t186-t185-legal-handover, since 2026-12-22
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/web/views/`, `docs/legal/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21 : ni mentions légales, ni page de confidentialité

L'application traite des notes, des absences et des vœux, sans dire à l'utilisateur ce qu'elle
garde, combien de temps, ni à qui s'adresser. `docs/legal/` a déjà une bonne part du contenu.

## Pistes, à choisir ou à remplacer

- [ ] Mentions légales, confidentialité, et l'accessibilité avec learnagement#T-152
- [ ] Écrites pour être lues par un étudiant, pas par un juriste
- [ ] Le registre des traitements de l'université connaît-il Learnagement ? Au DPO

## Files

- `app/web/components/footer.php` — edit
- `docs/legal/` — source of truth

## Done when

Les pages sont atteignables sans connexion depuis chaque écran, et validées par le DPO.
