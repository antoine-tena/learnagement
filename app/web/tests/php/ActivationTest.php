<?php

declare(strict_types=1);

require_once __DIR__ . '/fixtures/web_instance.php';

/** @return array{status: int, headers: array<string, string>, body: string} */
function postActivation(string $base, string $token, string $password, ?string $confirmation = null): array
{
    $form = http_build_query(['password' => $password, 'confirmation' => $confirmation ?? $password]);
    $headers = $token === '' ? [] : ["Cookie: lnm_activation={$token}"];
    return httpRequest($base . '/activateAccount', 'POST', $headers, $form);
}

/** @param callable(string): void $scenario */
function withActivationApi(callable $scenario): void
{
    $web = startWebWithApi(__DIR__ . '/fixtures/activation_api.php');
    try {
        $scenario($web['base']);
    } finally {
        stopWeb($web);
    }
}

registerTest('activation: the token leaves the address as soon as the link is opened', function (): void {
    withActivationApi(function (string $base): void {
        $res = httpRequest($base . '/activateAccount?token=jeton-ouvert');
        assertSame(302, $res['status']);
        assertSame("{$base}/activateAccount", $res['headers']['location'] ?? '');
        assertSame('no-referrer', $res['headers']['referrer-policy'] ?? '');
        $cookie = $res['headers']['set-cookie'] ?? '';
        assertStringContains('lnm_activation=jeton-ouvert', $cookie);
        foreach (['path=/activateAccount', 'HttpOnly', 'SameSite=Lax'] as $attribute) {
            assertStringContains($attribute, $cookie);
        }
    });
});

registerTest('activation: the form is shown without the token, with no referrer', function (): void {
    withActivationApi(function (string $base): void {
        $res = httpRequest($base . '/activateAccount', headers: ['Cookie: lnm_activation=jeton-ouvert']);
        assertSame(200, $res['status']);
        assertSame('no-referrer', $res['headers']['referrer-policy'] ?? '');
        assertSame('no-store', $res['headers']['cache-control'] ?? '');
        assertStringContains('name="confirmation"', $res['body']);
        assertFalse(str_contains($res['body'], 'jeton-ouvert'), 'le jeton est dans la page');
        assertFalse(str_contains($res['body'], 'minlength'), 'règle recopiée de l’API');
    });
});

registerTest('activation: without a valid token, the page asks for the link', function (): void {
    withActivationApi(function (string $base): void {
        foreach (['/activateAccount', '/activateAccount?token=%3Cb%3E', '/activateAccount?token[]=a'] as $page) {
            $res = httpRequest($base . $page);
            if ($res['status'] === 302) {
                assertStringContains('lnm_activation=deleted', $res['headers']['set-cookie'] ?? '', $page);
                $res = httpRequest($base . '/activateAccount');
            }
            assertSame(200, $res['status'], $page);
            assertStringContains('Ouvrez le lien d&#039;activation', $res['body'], $page);
            assertFalse(str_contains($res['body'], 'name="password"'), $page);
        }
    });
});

registerTest('activation: a good link sets the password and leads to the login page', function (): void {
    withActivationApi(function (string $base): void {
        $res = postActivation($base, 'jeton-ouvert', 'un mot de passe assez long');
        assertSame(302, $res['status']);
        assertSame("{$base}/login", $res['headers']['location'] ?? '');
        assertStringContains('lnm_activation=deleted', $res['headers']['set-cookie'] ?? '');
    });
});

registerTest('activation: a used or expired link says so and drops the token', function (): void {
    withActivationApi(function (string $base): void {
        $res = postActivation($base, 'jeton-use', 'un mot de passe assez long');
        assertSame(200, $res['status']);
        assertStringContains('invalide ou expiré', $res['body']);
        assertStringContains('lnm_activation=deleted', $res['headers']['set-cookie'] ?? '');
        assertFalse(str_contains($res['body'], 'name="password"'), 'le formulaire reste');
    });
});

registerTest('activation: the password rules are the ones the API answers', function (): void {
    withActivationApi(function (string $base): void {
        $res = postActivation($base, 'jeton-ouvert', 'court');
        assertStringContains('au moins 15 caractères', $res['body']);
        assertStringContains('name="password"', $res['body']);
        $res = postActivation($base, 'jeton-ouvert', 'un mot de passe assez long', 'un autre mot de passe');
        assertStringContains('Les deux mots de passe diffèrent.', $res['body']);
        $res = postActivation($base, 'jeton-ouvert', str_repeat('é', 40));
        assertStringContains('72 octets au plus', $res['body']);
        assertStringContains('name="password"', $res['body']);
        $res = postActivation($base, 'jeton-presse', 'un mot de passe assez long');
        assertStringContains('Trop d&#039;essais', $res['body']);
    });
});

registerTest('activation: a form posted from a project page is refused', function (): void {
    withActivationApi(function (string $base): void {
        $res = httpRequest($base . '/activateAccount', 'POST', [
            'Cookie: lnm_activation=jeton-ouvert', 'Origin: https://autre.example.invalid',
        ], 'password=x&confirmation=x');
        assertSame(403, $res['status']);
    });
});
