<?php

declare(strict_types=1);

require_once __DIR__ . '/fixtures/web_instance.php';

/** @param list<string> $apiRoles */
function staffCookie(string $type, array $apiRoles): string
{
    $claims = base64_encode((string) json_encode(['roles' => $apiRoles]));
    return sessionCookieFor($type, ['jwt_token' => "header.{$claims}.signature"]);
}

/** @param callable(string): void $scenario reçoit la base du web */
function withWeb(callable $scenario): void
{
    $web = startWebWithApi(__DIR__ . '/fixtures/stage_api.php');
    try {
        $scenario($web['base']);
    } finally {
        stopWeb($web);
    }
}

// [REGRESSION-TEST] T-79 : la page s'ouvrait à tout le personnel, et l'API refusait chaque appel
registerTest('mobility admin: staff without the API role get neither link nor page', function (): void {
    withWeb(function (string $base): void {
        foreach (['enseignant', 'administratif'] as $type) {
            $cookie = staffCookie($type, [$type]);
            $menu = httpRequest($base . '/dashboard/ressource', headers: [$cookie]);
            assertSame(200, $menu['status']);
            assertFalse(str_contains($menu['body'], '/dashboard/mobility-admin'), "lien montré à {$type}");
            $page = httpRequest($base . '/dashboard/mobility-admin', headers: [$cookie]);
            assertSame(302, $page['status']);
            assertSame("{$base}/", $page['headers']['location'] ?? '');
        }
    });
});

registerTest('mobility admin: the international relations role opens link and page', function (): void {
    withWeb(function (string $base): void {
        $cookie = staffCookie('administratif', ['administratif', 'relations_internationales']);
        $menu = httpRequest($base . '/dashboard/ressource', headers: [$cookie]);
        assertStringContains('/dashboard/mobility-admin', $menu['body']);
        assertSame(200, httpRequest($base . '/dashboard/mobility-admin', headers: [$cookie])['status']);
    });
});
