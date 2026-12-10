# learnagement#T-82 · Préparer la proposition du fork, en une fois
- **Type**: task
- **Priority**: 🟠 important
- **Status**: blocked — waiting for learnagement#T-77, learnagement#T-78, learnagement#T-79
- **Opened**: 2026-12-10
- **Effort**: L · **Owner**: @antoine-tena · **Due**: — · **Session**: claude opus low
- **Touches**: `docs/` (guide de migration), README ; migration non ; contrat d'API non
- **Origin**: décidé le 2026-12-09 : le fork se propose et se fusionne en une fois ; mail du 2026-12-09 (« l'ensemble n'a pas encore tourné en conditions réelles »)

Seules exceptions à « en une fois » : les failles de sa branche (PR 18, 19, 20,
learnagement#T-80).

- [ ] Reprendre d'abord tout ce que `origin` a gagné (learnagement#T-81, learnagement#T-74)
- [ ] Le parcours de learnagement#T-79 vert ; une instance mise à jour **depuis `main`** avec une
      base existante, sans perte
- [ ] Le guide de migration : chemins (`docs/moved.md`), variables et commandes changées (README,
      « Changements d'interface »), étapes sur le serveur, retour arrière
- [ ] Sa réponse à la partie 2 du mail (arborescence, front) intégrée si elle est arrivée
- [ ] Branche à ses noms (`refactor/…`, `docs/git.md`) vers `dev` ; texte de la PR soumis à
      l'utilisateur avant ouverture
