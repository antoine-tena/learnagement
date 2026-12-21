# learnagement#T-105 · Tout ce qui vient de la base est échappé dans le PHP
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: in progress — branch fix/t100-t104-t105-php-pages, since 2026-12-21
- **Opened**: 2026-12-21
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet high
- **Touches**: `app/web/views/`, `app/web/tools/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21

L'annuaire affiche nom, prénom, mail et promo sans `$t->e()`. Un nom importé qui contient du HTML
s'exécuterait chez tous ceux qui ouvrent la page. Une quinzaine d'affichages directs du même genre
existent dans les vues.

## Pistes, à choisir ou à remplacer

- [ ] Reproduire avec un étudiant fictif nommé `<b>test</b>`
- [ ] Échapper par défaut dans le moteur de gabarits, et rendre l'affichage brut explicite ?
- [ ] Une vérification en CI des `<?= $` sans `e(`

## Files

- `app/web/views/dashboard/people/directory/view.php` — edit
- `app/web/views/dashboard/internships/list/` — edit

## Done when

Le test affiche `<b>test</b>` en toutes lettres ; la CI refuse un nouvel affichage non échappé.
