# learnagement#T-22 · Interface multilingue
- **Type**: idea
- **Priority**: ⚪ background
- **Status**: in-progress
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

## Ce qu'il reste à faire
- Externaliser les chaînes de toutes les vues PHP (`views/base/*`, `views/dashboard/*`, `views/layouts/dashboard.php`, messages flash/alertes).
- Externaliser les chaînes des autres pages Next.js (`app/page.tsx`, `app/homepage/*`, `app/filieres/*`, `app/modules/*`, `app/activateAccount/*`).
- Harmoniser les messages d'erreur API/Dash si une traduction complète bout-en-bout est souhaitée.
- Ajouter un test E2E vérifiant la persistance du choix de langue entre PHP et Next.js via le cookie `lnm_lang`.
