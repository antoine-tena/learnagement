<?php

declare(strict_types=1);

require_once __DIR__ . '/fixtures/web_instance.php';

registerTest('error: a failing API shows a clear sentence, never the PHP error', function (): void {
    $web = startWebWithApi(__DIR__ . '/fixtures/failing_api.php');
    try {
        foreach (['/dashboard', '/dashboard/annuaire?list=etu', '/dashboard/profile'] as $page) {
            $res = httpRequest($web['base'] . $page, headers: [sessionCookieFor('etudiant')]);
            assertSame(500, $res['status'], $page);
            assertStringContains('Une erreur inattendue est survenue', $res['body'], $page);
            foreach (['Fatal error', 'Stack trace', 'Uncaught', 'HTTP error', '.php'] as $leak) {
                assertFalse(str_contains($res['body'], $leak), "{$page} montre « {$leak} »");
            }
        }
    } finally {
        stopWeb($web);
    }
});

registerTest('error: the log line names the error and its place, not its message', function (): void {
    require_once dirname(__DIR__, 2) . '/utils/errorPage.php';
    $line = errorLogLine(new RuntimeException('https://ade.example.invalid/secret?mail=a@b.fr', 422));
    assertStringContains('RuntimeException (code 422) at ', $line);
    assertFalse(str_contains($line, 'ade.example'), $line);
    assertFalse(str_contains($line, 'a@b.fr'), $line);
});
