<?php

declare(strict_types=1);

require_once __DIR__ . '/fixtures/web_instance.php';
require_once dirname(__DIR__, 2) . '/utils/stageForm.php';

/** @return array<int, array{0: string, 1: string}> rôle et adresse de chaque page qui affiche la base */
function pagesShowingDatabaseValues(): array
{
    $reflected = rawurlencode('<b>test</b>"\'');
    return [
        ['etudiant', '/dashboard/annuaire?list=prof'],
        ['etudiant', '/dashboard/annuaire?list=etu'],
        ['etudiant', '/dashboard'],
        ['etudiant', '/dashboard/profile'],
        ['etudiant', '/dashboard/rendus/etudiant'],
        ['etudiant', '/dashboard/dependance_module'],
        ['enseignant', '/dashboard/rendus/enseignant'],
        ['enseignant', '/dashboard/dependance_module'],
        ['enseignant', '/dashboard/stage'],
        ['administratif', "/dashboard/stage?q=test&filtre={$reflected}"],
        ['administratif', '/dashboard/create-stage'],
        ['administratif', '/dashboard/mobility-admin'],
    ];
}

function assertShownAsText(string $body, string $page): void
{
    assertFalse(str_contains($body, '<b>test</b>'), "{$page} rend du HTML venu des données");
    assertFalse(str_contains($body, 'test</b>"\''), "{$page} laisse passer des guillemets");
    foreach (['Fatal error', 'Warning:', 'Deprecated:'] as $phpMessage) {
        assertFalse(str_contains($body, $phpMessage), "{$page} affiche « {$phpMessage} »");
    }
}

registerTest('escaping: a student named <b>test</b> is shown as text in the directory', function (): void {
    $web = startWebWithApi(__DIR__ . '/fixtures/hostile_api.php');
    try {
        $page = '/dashboard/annuaire?list=etu';
        $res = httpRequest($web['base'] . $page, headers: [sessionCookieFor('etudiant')]);
        assertSame(200, $res['status'], $page);
        assertStringContains('&lt;b&gt;test&lt;/b&gt;', $res['body'], $page);
        assertShownAsText($res['body'], $page);
    } finally {
        stopWeb($web);
    }
});

registerTest('escaping: no page renders a database or URL value as HTML', function (): void {
    $web = startWebWithApi(__DIR__ . '/fixtures/hostile_api.php', [
        'PROJECTS_MANIFEST' => json_encode([[
            'name' => 'demo', 'title' => '<b>test</b>"\'', 'roles' => ['etudiant'],
        ]]),
    ]);
    $hostile = '<b>test</b>"\'';
    // La saisie d'un stage refusé est réaffichée depuis la session.
    $session = ['email' => $hostile, 'stage_form_input' => array_fill_keys(STAGE_FORM_FIELDS, $hostile)];
    // La gestion de la mobilité demande en plus le rôle de l'API, lu dans le jeton.
    $claims = base64_encode((string) json_encode(['roles' => ['relations_internationales']]));
    $session['jwt_token'] = "header.{$claims}.signature";
    try {
        foreach (pagesShowingDatabaseValues() as [$role, $page]) {
            $cookie = sessionCookieFor($role, $session);
            $res = httpRequest($web['base'] . $page, headers: [$cookie]);
            assertSame(200, $res['status'], $page);
            assertShownAsText($res['body'], "{$role} {$page}");
        }
    } finally {
        stopWeb($web);
    }
});
