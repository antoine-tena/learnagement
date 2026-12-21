<?php

declare(strict_types=1);

const I18N_SUPPORTED_LOCALES = ['fr', 'en'];
const I18N_DEFAULT_LOCALE = 'fr';
const I18N_COOKIE_NAME = 'lnm_lang';
const I18N_SESSION_KEY = 'lnm_lang';
const I18N_COOKIE_TTL_SECONDS = 31536000;
const I18N_LOCALES_DIR = __DIR__ . '/../locales';

/** @var string|null */
$GLOBALS['__i18n_active_locale'] = $GLOBALS['__i18n_active_locale'] ?? null;
/** @var array<string, array<string, mixed>> */
$GLOBALS['__i18n_catalog_cache'] = $GLOBALS['__i18n_catalog_cache'] ?? [];

function i18n_normalize_locale(?string $candidate): ?string
{
    if ($candidate === null) {
        return null;
    }
    $cleaned = strtolower(trim($candidate));
    if ($cleaned === '') {
        return null;
    }
    $primaryTag = preg_split('/[-_]/', $cleaned)[0] ?? '';
    return in_array($primaryTag, I18N_SUPPORTED_LOCALES, true) ? $primaryTag : null;
}

function i18n_parse_accept_language(?string $header): ?string
{
    if ($header === null || trim($header) === '') {
        return null;
    }

    $candidates = [];
    foreach (explode(',', $header) as $index => $entry) {
        $parts = explode(';', trim($entry));
        $locale = i18n_normalize_locale($parts[0] ?? '');
        if ($locale === null) {
            continue;
        }
        $quality = i18n_extract_quality($parts);
        if ($quality > 0.0) {
            $candidates[] = ['locale' => $locale, 'quality' => $quality, 'index' => $index];
        }
    }

    if ($candidates === []) {
        return null;
    }

    usort($candidates, static function (array $left, array $right): int {
        if ($left['quality'] !== $right['quality']) {
            return $right['quality'] <=> $left['quality'];
        }
        return $left['index'] <=> $right['index'];
    });

    return $candidates[0]['locale'];
}

/**
 * @param array<int, string> $parts
 */
function i18n_extract_quality(array $parts): float
{
    foreach (array_slice($parts, 1) as $param) {
        $trimmed = trim($param);
        if (str_starts_with(strtolower($trimmed), 'q=')) {
            $value = substr($trimmed, 2);
            return is_numeric($value) ? max(0.0, min(1.0, (float) $value)) : 0.0;
        }
    }
    return 1.0;
}

/**
 * @param array<string, mixed>|null $cookies
 * @param array<string, mixed>|null $session
 */
function i18n_detect_locale(
    ?array $cookies = null,
    ?array $session = null,
    ?string $acceptLanguage = null
): string {
    $cookieSource = $cookies ?? $_COOKIE;
    $cookieLocale = i18n_normalize_locale(
        is_string($cookieSource[I18N_COOKIE_NAME] ?? null) ? $cookieSource[I18N_COOKIE_NAME] : null
    );
    if ($cookieLocale !== null) {
        return $cookieLocale;
    }

    $sessionSource = $session ?? ($_SESSION ?? []);
    $sessionLocale = i18n_normalize_locale(
        is_string($sessionSource[I18N_SESSION_KEY] ?? null) ? $sessionSource[I18N_SESSION_KEY] : null
    );
    if ($sessionLocale !== null) {
        return $sessionLocale;
    }

    $headerValue = $acceptLanguage ?? (is_string($_SERVER['HTTP_ACCEPT_LANGUAGE'] ?? null) ? $_SERVER['HTTP_ACCEPT_LANGUAGE'] : null);
    return i18n_parse_accept_language($headerValue) ?? I18N_DEFAULT_LOCALE;
}

function i18n_get_locale(): string
{
    if (!is_string($GLOBALS['__i18n_active_locale'])) {
        $GLOBALS['__i18n_active_locale'] = i18n_detect_locale();
    }
    return $GLOBALS['__i18n_active_locale'];
}

function i18n_set_locale(string $locale, bool $persistCookie = true): string
{
    $validated = i18n_normalize_locale($locale) ?? I18N_DEFAULT_LOCALE;
    $GLOBALS['__i18n_active_locale'] = $validated;

    if (session_status() === PHP_SESSION_ACTIVE) {
        $_SESSION[I18N_SESSION_KEY] = $validated;
    }

    if ($persistCookie && !headers_sent()) {
        $isHttps = !empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off';
        setcookie(I18N_COOKIE_NAME, $validated, [
            'expires' => time() + I18N_COOKIE_TTL_SECONDS,
            'path' => '/',
            'secure' => $isHttps,
            'httponly' => false,
            'samesite' => 'Lax',
        ]);
    }

    return $validated;
}

function i18n_reset_state(): void
{
    $GLOBALS['__i18n_active_locale'] = null;
    $GLOBALS['__i18n_catalog_cache'] = [];
}

/**
 * @return array<string, mixed>
 */
function i18n_load_catalog(string $locale): array
{
    $validated = i18n_normalize_locale($locale) ?? I18N_DEFAULT_LOCALE;
    if (isset($GLOBALS['__i18n_catalog_cache'][$validated])) {
        return $GLOBALS['__i18n_catalog_cache'][$validated];
    }

    $filePath = I18N_LOCALES_DIR . '/' . $validated . '.json';
    if (!is_file($filePath)) {
        return $GLOBALS['__i18n_catalog_cache'][$validated] = [];
    }

    $rawContent = file_get_contents($filePath);
    if ($rawContent === false) {
        return $GLOBALS['__i18n_catalog_cache'][$validated] = [];
    }

    $decoded = json_decode($rawContent, true);
    $catalog = is_array($decoded) ? $decoded : [];
    return $GLOBALS['__i18n_catalog_cache'][$validated] = $catalog;
}

/**
 * @param array<string, mixed> $catalog
 */
function i18n_lookup_key(array $catalog, string $key): ?string
{
    $current = $catalog;
    foreach (explode('.', $key) as $segment) {
        if (!is_array($current) || !array_key_exists($segment, $current)) {
            return null;
        }
        $current = $current[$segment];
    }
    return is_string($current) ? $current : null;
}

/**
 * @param array<string, scalar> $params
 */
function i18n_interpolate(string $template, array $params): string
{
    if ($params === []) {
        return $template;
    }
    $replacements = [];
    foreach ($params as $name => $value) {
        $replacements['{' . $name . '}'] = (string) $value;
    }
    return strtr($template, $replacements);
}

/**
 * @param array<string, scalar> $params
 */
function t(string $key, array $params = [], ?string $locale = null): string
{
    $targetLocale = $locale !== null
        ? (i18n_normalize_locale($locale) ?? I18N_DEFAULT_LOCALE)
        : i18n_get_locale();

    $message = i18n_lookup_key(i18n_load_catalog($targetLocale), $key);
    if ($message === null && $targetLocale !== I18N_DEFAULT_LOCALE) {
        $message = i18n_lookup_key(i18n_load_catalog(I18N_DEFAULT_LOCALE), $key);
    }

    return i18n_interpolate($message ?? $key, $params);
}

/**
 * Les textes affichés par le JavaScript (section `js`), complétés par le français.
 *
 * @return array<string, mixed>
 */
function i18n_client_catalog(): array
{
    $fallback = i18n_load_catalog(I18N_DEFAULT_LOCALE)['js'] ?? [];
    $localized = i18n_load_catalog(i18n_get_locale())['js'] ?? [];
    return array_replace_recursive(
        is_array($fallback) ? $fallback : [],
        is_array($localized) ? $localized : []
    );
}

function i18n_sanitize_redirect(?string $target): string
{
    if ($target === null) {
        return '/';
    }
    $trimmed = trim($target);
    if ($trimmed === '' || !str_starts_with($trimmed, '/') || str_starts_with($trimmed, '//')) {
        return '/';
    }
    if (preg_match('/[\r\n]/', $trimmed) === 1) {
        return '/';
    }
    return $trimmed;
}

function registerI18nRoutes(Template $template): void
{
    $template->router->get('/lang', 'set-lang', static function (): void {
        $requestedLocale = is_string($_GET['lang'] ?? null) ? $_GET['lang'] : I18N_DEFAULT_LOCALE;
        i18n_set_locale($requestedLocale);
        $redirectTarget = i18n_sanitize_redirect(
            is_string($_GET['redirect'] ?? null) ? $_GET['redirect'] : null
        );
        header('Location: ' . $redirectTarget);
        exit;
    });
}
