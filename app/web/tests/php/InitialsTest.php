<?php

declare(strict_types=1);

require_once __DIR__ . '/fixtures/web_instance.php';

registerTest('initials: accented first letters stay whole and upper case', function (): void {
    $web = startWebWithApi(__DIR__ . '/fixtures/stage_api.php');
    try {
        $admin = sessionCookieFor('administratif');
        $list = httpRequest($web['base'] . '/dashboard/stage', headers: [$admin]);
        assertStringContains('>ÉÉ</span>', $list['body']);
        $student = sessionCookieFor('etudiant');
        $profile = httpRequest($web['base'] . '/dashboard/profile', headers: [$student]);
        assertSame(200, $profile['status']);
        assertTrue(preg_match('/>\s*ÉÉ\s*</u', $profile['body']) === 1, 'initiales du profil');
    } finally {
        stopWeb($web);
    }
});
