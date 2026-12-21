# learnagement#T-129 · Un accueil qui répond à « qu'est-ce que j'ai à faire ? »
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/web/views/dashboard/home/`, `app/api/domains/` ; migration non ; contrat d'API oui (route ajoutée)
- **Origin**: idée, 2026-12-21

L'accueil montre des raccourcis et un agenda à coller soi-même. Il ne dit rien de ce qui attend la
personne.

## Pistes, à choisir ou à remplacer

- [ ] Étudiant : prochains cours, rendus de la semaine, vœux à envoyer, stage à déclarer
- [ ] Enseignant : séances du jour, appels non faits, modules incomplets
- [ ] Administratif : ce qui bloque, avec le lien qui le règle
- [ ] Une seule route qui rassemble tout, ou un appel par bloc ?

## Files

- `app/web/views/dashboard/home/view.php` — edit

## Done when

Chacun des six comptes de test voit un accueil différent, et chaque ligne mène à l'action.
