# learnagement#T-155 · Chercher n'importe quoi au même endroit
- **Type**: idea
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-21
- **Effort**: M · **Owner**: — · **Due**: —
- **Session**: claude opus low
- **Touches**: `app/api/`, `app/web/components/` ; migration à décider ; contrat d'API oui
- **Origin**: idée, 2026-12-21, à partir de `search_bar.php`

Trouver un module, un collègue, un stage ou une page demande de savoir où il est rangé.

## Pistes, à choisir ou à remplacer

- [ ] Un champ ouvert par Ctrl+K : pages, personnes, modules, universités
- [ ] Chaque résultat passe par les droits de la personne connectée, et c'est là toute la difficulté
- [ ] La recherche de la base suffit-elle ? Ne rien ajouter sans mesure

## Files

- `app/web/components/search_bar.php` — edit
- `app/api/access_control/` — source of truth des droits

## Done when

Une faute de frappe trouve quand même le module ; un étudiant ne trouve rien qu'il ne puisse ouvrir.
