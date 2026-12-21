# learnagement#T-22 · Interface multilingue
- **Type**: idea
- **Priority**: ⚪ background
- **Status**: in progress — branch feat/t22-externalisation, since 2026-12-21
- **Opened**: 2026-10-30
- **Effort**: L · **Owner**: — · **Due**: —
- **Origin**: ancien `ToDo/ToDo.md`

Une option de langue (FR/EN, défaut FR) pour l'interface.

## Socle en place (branche `feat/t22-i18n-foundation`)

### Côté PHP (`app/web/`)
- Dictionnaires JSON natifs : `app/web/locales/fr.json` et `app/web/locales/en.json` (navigation, authentification, actions courantes, erreurs).
- Helper `app/web/utils/i18n.php` :
  - Détection par priorité : cookie `lnm_lang` > session `lnm_lang` > en-tête HTTP `Accept-Language` > défaut `fr`.
  - Validation stricte contre `["fr", "en"]`.
  - Fonction `t(string $key, array $params = [], ?string $locale = null): string` avec interpolation `{param}` et fallback automatique sur `fr`.
  - Route `GET /lang?lang=fr|en&redirect=...` avec validation de redirection locale (protection open redirect).
- Sélecteur FR/EN léger (`app/web/components/lang_switcher.php`) branché dans `navbar.php` et `sidebar.php`, attribut `<html lang="...">` dynamique dans `views/layouts/global.php`.
- Tests unitaires : `app/web/tests/i18n.test.mjs` et `app/web/tests/php/I18nTest.php`.

### Côté Next.js (`lab/javascript/nextjs/`)
- Dictionnaires JSON sans dépendance externe : `lab/javascript/nextjs/locales/fr.json` et `lab/javascript/nextjs/locales/en.json`.
- Module `lab/javascript/nextjs/lib/i18n.ts` : validation stricte de locale (`fr`/`en`, défaut `fr`), lecture/écriture du cookie partagé `lnm_lang`, fonction `translate()` avec fallback `fr`.
- Contexte client `I18nProvider` (`lab/javascript/nextjs/lib/I18nProvider.tsx`) branché sur `app/layout.tsx` et composant `LanguageSwitcher` (`lab/javascript/nextjs/lib/LanguageSwitcher.tsx`) branché sur le formulaire de connexion (`app/connection/page.tsx`).

## Vues PHP et pages Next.js externalisées (branche `feat/t22-i18n-views-nextjs`)

### Côté PHP (`app/web/`)
- Vues `views/base/404.php`, `views/base/home.php`, `views/base/init_password.php`, `views/base/login.php` externalisées via `t(...)`.
- Layout `views/layouts/dashboard.php` (libellés du menu latéral et fallback de contenu) externalisé via `t(...)`.
- Dictionnaires `app/web/locales/{fr,en}.json` complétés avec parité stricte des clés et placeholders.
- Tests enrichis dans `app/web/tests/i18n.test.mjs` (parité clés/placeholders et vérification des clés `t()` des vues externalisées) et `app/web/tests/php/I18nTest.php` (parité clés/placeholders).

### Côté Next.js (`lab/javascript/nextjs/`)
- Pages et composants externalisés via `useI18n()` : `app/page.tsx`, `app/activateAccount/page.tsx`, `app/homepage/homepage.tsx`, `app/filieres/{listFilieres,modaleFiliere,listCompetences,composantesEssentielles}.tsx`, `app/filieres/apprentissagesCritiques/listApprentissagesCritiques.tsx`, `app/modules/{page,listModules}.tsx`, `app/modules/maquetteModule/maquetteFlow.tsx`.
- Dictionnaires `lab/javascript/nextjs/locales/{fr,en}.json` complétés avec parité stricte des clés et placeholders.
- Test automatisé ajouté dans `lab/javascript/nextjs/tests/i18n.test.mjs` (script `pnpm --dir lab/javascript/nextjs test`).

## Ce qu'il reste à faire
- Externaliser les chaînes des vues dashboard PHP restantes (`views/dashboard/*`, messages flash/alertes PHP, fallback de `views/layouts/base.php`).
- Harmoniser les messages d'erreur API/Dash si une traduction complète bout-en-bout est souhaitée.
- Ajouter un test E2E vérifiant la persistance du choix de langue entre PHP et Next.js via le cookie `lnm_lang`.
