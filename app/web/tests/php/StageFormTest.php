<?php

declare(strict_types=1);

require_once __DIR__ . '/fixtures/web_instance.php';

const REFILLED_COMPANY = 'Entreprise Fictive';

/** @param callable(string, string): void $scenario reçoit la base et le cookie de session */
function withStageApi(callable $scenario): void
{
    $web = startWebWithApi(__DIR__ . '/fixtures/stage_api.php');
    try {
        $scenario($web['base'], sessionCookieFor('administratif'));
    } finally {
        stopWeb($web);
    }
}

/**
 * @param array<string, string> $changes
 * @return array{status: int, headers: array<string, string>, body: string}
 */
function postStage(string $base, string $cookie, array $changes = []): array
{
    $form = $changes + [
        'entreprise' => REFILLED_COMPANY, 'intitule' => 'Stage', 'nature' => 'Développement',
        'description' => 'Mission', 'adresse' => '1 rue Imaginaire', 'code_postal' => '00000',
        'ville' => 'Ville-Fictive', 'pays' => 'France', 'date_debut' => '2026-03-02',
        'date_fin' => '2026-08-28', 'id_enseignant' => '', 'id_etudiant' => '7',
    ];
    return httpRequest($base . '/dashboard/create-stage', 'POST', [$cookie], http_build_query($form));
}

function createStagePage(string $base, string $cookie, string $query = ''): string
{
    $res = httpRequest($base . '/dashboard/create-stage' . $query, headers: [$cookie]);
    assertSame(200, $res['status']);
    return $res['body'];
}

registerTest('stage form: a refused stage leaves nothing in the address', function (): void {
    withStageApi(function (string $base, string $cookie): void {
        foreach ([['code_postal' => '99999'], ['date_fin' => '2026-01-01']] as $refusedInput) {
            $res = postStage($base, $cookie, $refusedInput);
            assertSame(302, $res['status']);
            assertSame("{$base}/dashboard/create-stage", $res['headers']['location'] ?? '');
        }
    });
});

registerTest('stage form: after an error the input comes back, only once', function (): void {
    withStageApi(function (string $base, string $cookie): void {
        postStage($base, $cookie, ['code_postal' => '99999']);
        $page = createStagePage($base, $cookie);
        foreach ([REFILLED_COMPANY, '1 rue Imaginaire', '99999', 'Ville-Fictive'] as $value) {
            assertStringContains("value=\"{$value}\"", $page);
        }
        assertTrue(preg_match('/<option value="7"\s+selected/', $page) === 1, 'étudiant perdu');
        $second = createStagePage($base, $cookie);
        assertFalse(str_contains($second, REFILLED_COMPANY), 'la saisie reste en session');
    });
});

registerTest('stage form: after a success the form comes back empty', function (): void {
    withStageApi(function (string $base, string $cookie): void {
        postStage($base, $cookie, ['code_postal' => '99999']);
        $res = postStage($base, $cookie);
        assertSame("{$base}/dashboard/create-stage", $res['headers']['location'] ?? '');
        $page = createStagePage($base, $cookie);
        assertStringContains('Stage créé avec succès', html_entity_decode($page, ENT_QUOTES));
        assertFalse(str_contains($page, REFILLED_COMPANY), 'le formulaire est resté rempli');
    });
});

registerTest('stage form: the address does not fill it, except the chosen student', function (): void {
    withStageApi(function (string $base, string $cookie): void {
        $page = createStagePage($base, $cookie, '?entreprise=Venue-Adresse&ville=Venue-Adresse');
        assertFalse(str_contains($page, 'value="Venue-Adresse'), 'l’adresse remplit la page');
        $page = createStagePage($base, $cookie, '?id_etudiant=7');
        assertTrue(preg_match('/<option value="7"\s+selected/', $page) === 1, 'choix perdu');
    });
});

registerTest('stage search: a name is posted, never put in the address', function (): void {
    withStageApi(function (string $base, string $cookie): void {
        $list = httpRequest($base . '/dashboard/stage', headers: [$cookie]);
        assertFalse((bool) preg_match('/<form method="GET"/i', $list['body']), 'recherche en GET');
        $form = http_build_query(['filtre' => 'tous', 'q' => 'Élodie', 'id_enseignant' => '']);
        $res = httpRequest($base . '/dashboard/stage', 'POST', [$cookie], $form);
        assertSame(200, $res['status']);
        assertStringContains('ee@example.invalid', $res['body'], 'É et é diffèrent');
        assertStringContains('value="Élodie"', $res['body']);
        $miss = httpRequest($base . '/dashboard/stage', 'POST', [$cookie], 'filtre=tous&q=Zoé');
        assertFalse(str_contains($miss['body'], 'ee@example.invalid'), 'rien n’est filtré');
        $hostile = http_build_query(['q' => '<b>test</b>"']);
        $echoed = httpRequest($base . '/dashboard/stage', 'POST', [$cookie], $hostile);
        assertFalse(str_contains($echoed['body'], '<b>test</b>'), 'recherche rendue en HTML');
    });
});

// [REGRESSION-TEST] T-79 : Flowbite met en erreur une fenêtre qu'aucun bouton n'ouvre
registerTest('stage list: every dialog has the button that opens it', function (): void {
    $web = startWebWithApi(__DIR__ . '/fixtures/stage_api.php');
    try {
        foreach (['administratif', 'enseignant'] as $type) {
            $res = httpRequest($web['base'] . '/dashboard/stage', headers: [sessionCookieFor($type)]);
            assertSame(200, $res['status']);
            preg_match_all('/data-modal-hide="([^"]+)"/', $res['body'], $closed);
            preg_match_all('/data-modal-target="([^"]+)"/', $res['body'], $opened);
            assertSame([], array_values(array_diff($closed[1], $opened[1])), "fenêtre sans bouton ({$type})");
        }
    } finally {
        stopWeb($web);
    }
});
