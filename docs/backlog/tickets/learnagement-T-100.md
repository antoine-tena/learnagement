# learnagement#T-100 · Plus aucun affichage de débogage dans les pages PHP
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: in progress — branch fix/t100-t104-t105-php-pages, since 2026-12-21
- **Opened**: 2026-12-21
- **Effort**: XS · **Owner**: — · **Due**: —
- **Session**: claude sonnet low
- **Touches**: `app/web/views/` ; migration non ; contrat d'API non
- **Origin**: relecture du code, 2026-12-21

La page des dépendances de modules exécute `var_dump($options_modules)` à chaque affichage. L'ajout
d'un agenda, qui affichait l'exception entière, est corrigé avec learnagement#T-99.

## Pistes, à choisir ou à remplacer

- [ ] Retirer le `var_dump` qui reste
- [ ] Une règle qui refuse `var_dump`, `print_r`, `dd` et `console.log` à l'avenir (PHPStan, ESLint
      `no-console`)

## Files

- `app/web/views/dashboard/curriculum/module_dependencies/view.php` — edit

## Done when

`git grep -nE 'var_dump|print_r' -- app/web` ne rend rien hors `vendor/`, et la CI échoue si l'un
d'eux revient.
