<?php

// Les pages légales, publiques : mentions légales, données personnelles, accessibilité. Ce que
// l'établissement seul sait (éditeur, hébergeur, contacts) vient du .env de l'instance.

require_once __DIR__ . '/i18n.php';

const LEGAL_RETENTION_DEFAULT_DAYS = 365;

/** Un réglage de l'établissement, ou null tant qu'il n'est pas rempli. */
function legalSetting(string|false $value): ?string
{
    $trimmed = trim((string) $value);
    return $trimmed === '' ? null : $trimmed;
}

/** Le délai que la purge applique (`DATA_RETENTION_DAYS`), pour que la page dise le même. */
function legalRetentionDays(): int
{
    $configured = trim((string) getenv('DATA_RETENTION_DAYS'));
    return ctype_digit($configured) ? (int) $configured : LEGAL_RETENTION_DEFAULT_DAYS;
}

function registerLegalRoutes(Template $t): void
{
    $t->router->get('/mentions-legales', 'legal-notice', static function () use ($t): void {
        echo $t->render('legal/notice', [
            'publisher' => legalSetting(getenv('LEGAL_PUBLISHER')),
            'director' => legalSetting(getenv('LEGAL_PUBLICATION_DIRECTOR')),
            'hostingProvider' => legalSetting(getenv('LEGAL_HOSTING_PROVIDER')),
            'contact' => legalSetting(getenv('LEGAL_CONTACT')),
        ]);
    });

    $t->router->get('/confidentialite', 'legal-privacy', static function () use ($t): void {
        echo $t->render('legal/privacy', [
            'dpoContact' => legalSetting(getenv('LEGAL_DPO_CONTACT')),
            'retentionDays' => legalRetentionDays(),
            'hasGoogleMaps' => legalSetting(getenv('GOOGLE_MAPS_API_KEY')) !== null,
        ]);
    });

    $t->router->get('/accessibilite', 'legal-accessibility', static function () use ($t): void {
        echo $t->render('legal/accessibility', [
            'contact' => legalSetting(getenv('LEGAL_CONTACT')),
        ]);
    });
}
