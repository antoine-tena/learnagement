<?php

declare(strict_types=1);

require_once __DIR__ . '/fixtures/web_instance.php';

const LEGAL_PATHS = ['/mentions-legales', '/confidentialite', '/accessibilite'];

/**
 * @param array<string, string> $env
 * @param callable(string): void $scenario
 */
function withLegalPages(array $env, callable $scenario): void
{
    $web = startWebWithApi(__DIR__ . '/fixtures/stage_api.php', $env);
    try {
        $scenario($web['base']);
    } finally {
        stopWeb($web);
    }
}

function assertLegalLinks(string $base, string $page, string $body): void
{
    foreach (LEGAL_PATHS as $path) {
        assertStringContains("href=\"{$base}{$path}\"", $body, "{$page} ne mène pas à {$path}");
    }
}

registerTest('legal: the pages open without a session and link to each other', function (): void {
    withLegalPages([], function (string $base): void {
        foreach (LEGAL_PATHS as $path) {
            $res = httpRequest($base . $path);
            assertSame(200, $res['status'], $path);
            assertLegalLinks($base, $path, $res['body']);
        }
    });
});

registerTest('legal: every kind of screen leads to them', function (): void {
    withLegalPages([], function (string $base): void {
        foreach (['/', '/login', '/404', '/activateAccount', '/dashboard/mobility-map_open'] as $page) {
            assertLegalLinks($base, $page, httpRequest($base . $page)['body']);
        }
        $res = httpRequest($base . '/dashboard/ressource', headers: [sessionCookieFor('etudiant')]);
        assertSame(200, $res['status']);
        assertLegalLinks($base, '/dashboard/ressource', $res['body']);
    });
});

registerTest('legal: what the institution has not filled in is shown as missing', function (): void {
    $placeholder = 'À compléter par l&#039;établissement';
    withLegalPages(['LEGAL_CONTACT' => ' '], function (string $base) use ($placeholder): void {
        $notice = httpRequest($base . '/mentions-legales')['body'];
        assertSame(4, substr_count($notice, $placeholder));
        assertSame(2, substr_count(httpRequest($base . '/confidentialite')['body'], $placeholder));
        assertSame(1, substr_count(httpRequest($base . '/accessibilite')['body'], $placeholder));
    });
});

registerTest('legal: the settings are shown, escaped, a mail as a link', function (): void {
    $env = [
        'LEGAL_PUBLISHER' => 'Éditeur <b>fictif</b>',
        'LEGAL_CONTACT' => 'contact@example.invalid',
        'LEGAL_DPO_CONTACT' => 'dpo@example.invalid',
    ];
    withLegalPages($env, function (string $base): void {
        $notice = httpRequest($base . '/mentions-legales')['body'];
        assertStringContains('Éditeur &lt;b&gt;fictif&lt;/b&gt;', $notice);
        assertStringContains('href="mailto:contact@example.invalid"', $notice);
        $privacy = httpRequest($base . '/confidentialite')['body'];
        assertStringContains('href="mailto:dpo@example.invalid"', $privacy);
    });
});

registerTest('legal: the retention shown is the one the purge applies', function (): void {
    foreach (['' => '365 jours', '90' => '90 jours'] as $days => $shown) {
        withLegalPages(['DATA_RETENTION_DAYS' => (string) $days], function (string $base) use ($shown): void {
            assertStringContains("puis {$shown} après", httpRequest($base . '/confidentialite')['body']);
        });
    }
});

registerTest('legal: Google Maps is named only when the instance asks for it', function (): void {
    foreach (['' => false, 'cle-fictive' => true] as $key => $isNamed) {
        withLegalPages(['GOOGLE_MAPS_API_KEY' => $key], function (string $base) use ($isNamed): void {
            $body = httpRequest($base . '/confidentialite')['body'];
            assertSame($isNamed, str_contains($body, 'Google Maps'));
        });
    }
});

registerTest('legal: every cookie the web sets is on the page', function (): void {
    $webDir = dirname(__DIR__, 2);
    $page = (string) file_get_contents("{$webDir}/views/legal/privacy.php");
    $cookieCount = 0;
    foreach (glob("{$webDir}/utils/*.php") ?: [] as $file) {
        preg_match_all("~const \w*COOKIE(?:_NAME)? = ['\"](\w+)['\"]~", (string) file_get_contents($file), $names);
        foreach ($names[1] as $name) {
            $cookieCount++;
            assertStringContains("<code>{$name}</code>", $page, basename($file));
        }
    }
    assertSame(3, $cookieCount);
});
