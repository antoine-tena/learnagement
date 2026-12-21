<?php

declare(strict_types=1);

require_once dirname(__DIR__, 2) . '/utils/i18n.php';

registerTest('i18n: default locale is fr', static function (): void {
    i18n_reset_state();
    assertSame('fr', i18n_detect_locale([], [], ''));
    assertSame('fr', i18n_detect_locale(['lnm_lang' => 'es'], ['lnm_lang' => 'de'], 'ja'));
});

registerTest('i18n: locale detection priority cookie > session > Accept-Language', static function (): void {
    assertSame('en', i18n_detect_locale(['lnm_lang' => 'en'], ['lnm_lang' => 'fr'], 'fr-FR'));
    assertSame('en', i18n_detect_locale([], ['lnm_lang' => 'en'], 'fr-FR'));
    assertSame('en', i18n_detect_locale([], [], 'en-US,en;q=0.9,fr;q=0.8'));
    assertSame('fr', i18n_detect_locale([], [], 'fr-CA,en;q=0.5'));
});

registerTest('i18n: t() translates, interpolates, and falls back to fr', static function (): void {
    i18n_reset_state();
    assertSame('Se connecter', t('nav.login', [], 'fr'));
    assertSame('Log in', t('nav.login', [], 'en'));
    assertSame('Password must contain at least 6 characters.', t('errors.password_min_length', ['min' => 6], 'en'));
    assertSame('unknown.key', t('unknown.key', [], 'en'));
});

/**
 * @param array<string, mixed> $tree
 * @return array<string, string>
 */
function flattenI18nCatalog(array $tree, string $prefix = ''): array
{
    $flat = [];
    foreach ($tree as $key => $value) {
        $fullKey = $prefix === '' ? (string)$key : $prefix . '.' . $key;
        if (is_array($value)) {
            $flat += flattenI18nCatalog($value, $fullKey);
        } else {
            $flat[$fullKey] = is_string($value) ? $value : '';
        }
    }
    ksort($flat);
    return $flat;
}

registerTest('i18n: fr.json and en.json have exact key and placeholder parity', static function (): void {
    i18n_reset_state();
    $fr = flattenI18nCatalog(i18n_load_catalog('fr'));
    $en = flattenI18nCatalog(i18n_load_catalog('en'));
    assertSame(array_keys($fr), array_keys($en));
    foreach ($fr as $key => $frMessage) {
        $enMessage = $en[$key];
        assertTrue(trim($frMessage) !== '', "Empty FR translation for {$key}");
        assertTrue(trim($enMessage) !== '', "Empty EN translation for {$key}");
        preg_match_all('/\{(\w+)\}/', $frMessage, $frMatches);
        preg_match_all('/\{(\w+)\}/', $enMessage, $enMatches);
        sort($frMatches[1]);
        sort($enMatches[1]);
        assertSame($frMatches[1], $enMatches[1], "Placeholder mismatch for {$key}");
    }
});

registerTest('i18n: sanitize redirect prevents open redirects', static function (): void {
    assertSame('/login', i18n_sanitize_redirect('/login'));
    assertSame('/', i18n_sanitize_redirect('https://evil.example'));
    assertSame('/', i18n_sanitize_redirect('//evil.example'));
    assertSame('/', i18n_sanitize_redirect("/login\r\nX-Test: 1"));
});
