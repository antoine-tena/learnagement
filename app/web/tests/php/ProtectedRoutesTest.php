<?php

declare(strict_types=1);

registerTest('protected web routes without session redirect to /login', function (): void {
    $webDir = dirname(__DIR__, 2);
    $server = startPhpServer($webDir, $webDir . '/index.php', [
        'ENV' => 'dev',
        'GLITCHTIP_DSN' => '',
    ]);
    try {
        $base = "http://127.0.0.1:{$server['port']}";
        foreach (['/dashboard', '/dashboard/stage', '/dashboard/mobility-map', '/dashboard/dependance_module'] as $path) {
            $res = httpRequest($base . $path);
            assertSame(302, $res['status'], "Expected 302 for {$path}");
            assertSame("{$base}/login", $res['headers']['location'] ?? '', "Expected redirect to /login for {$path}");
        }

        foreach (['/dashboard/profile', '/dashboard/mobility-admin', '/dashboard/rendus/etudiant'] as $rolePath) {
            $res = httpRequest($base . $rolePath);
            assertSame(302, $res['status'], "Expected 302 for {$rolePath}");
            assertSame("{$base}/", $res['headers']['location'] ?? '', "Expected redirect to / for {$rolePath}");
        }

        $loginRes = httpRequest($base . '/login');
        assertSame(200, $loginRes['status'], 'Expected 200 for /login');
    } finally {
        proc_terminate($server['proc']);
        proc_close($server['proc']);
    }
});
