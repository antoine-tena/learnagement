<?php

declare(strict_types=1);

registerTest('oidc isOidcEnabled parses truthy and falsy values', function (): void {
    $res = runPhpCode(<<<'PHP'
        require 'utils/oidc.php';
        $values = ['', 'false', '0', 'no', 'true', 'TRUE', '1', 'yes', 'on'];
        $out = [];
        foreach ($values as $v) {
            putenv("OIDC_ENABLED={$v}");
            $out[$v] = isOidcEnabled();
        }
        echo json_encode($out);
    PHP);
    assertSame(0, $res['exit'], $res['stderr']);
    $data = json_decode($res['stdout'], true);
    assertFalse($data['']);
    assertFalse($data['false']);
    assertFalse($data['0']);
    assertFalse($data['no']);
    assertTrue($data['true']);
    assertTrue($data['TRUE']);
    assertTrue($data['1']);
    assertTrue($data['yes']);
    assertTrue($data['on']);
});

registerTest('oidc urls use issuer, internal fallback, and logout parameters', function (): void {
    $res = runPhpCode(<<<'PHP'
        require 'utils/oidc.php';
        putenv('OIDC_ISSUER=https://learn.example.org/auth/realms/learnagement/');
        putenv('OIDC_INTERNAL_URL=');
        putenv('OIDC_CLIENT_ID=learnagement-web');
        putenv('OIDC_REDIRECT_URI=https://learn.example.org/oidc-callback');

        $internalFallback = oidcInternalUrl();
        putenv('OIDC_INTERNAL_URL=http://keycloak:8080/auth/realms/learnagement/');
        $internalExplicit = oidcInternalUrl();

        echo json_encode([
            'issuer' => oidcIssuer(),
            'internal_fallback' => $internalFallback,
            'internal_explicit' => $internalExplicit,
            'auth_url' => oidcAuthorizationUrl('state-xyz'),
            'logout_with_hint' => oidcLogoutUrl('hint-jwt', 'https://learn.example.org/login'),
            'logout_without_hint' => oidcLogoutUrl(null, 'https://learn.example.org/login'),
        ]);
    PHP);
    assertSame(0, $res['exit'], $res['stderr']);
    $data = json_decode($res['stdout'], true);

    assertSame('https://learn.example.org/auth/realms/learnagement', $data['issuer']);
    assertSame('https://learn.example.org/auth/realms/learnagement', $data['internal_fallback']);
    assertSame('http://keycloak:8080/auth/realms/learnagement', $data['internal_explicit']);

    assertStringContains(
        'https://learn.example.org/auth/realms/learnagement/protocol/openid-connect/auth?',
        $data['auth_url']
    );
    assertStringContains('client_id=learnagement-web', $data['auth_url']);
    assertStringContains('response_type=code', $data['auth_url']);
    assertStringContains('state=state-xyz', $data['auth_url']);

    assertStringContains(
        'https://learn.example.org/auth/realms/learnagement/protocol/openid-connect/logout?',
        $data['logout_with_hint']
    );
    assertStringContains('id_token_hint=hint-jwt', $data['logout_with_hint']);
    assertStringContains('client_id=learnagement-web', $data['logout_with_hint']);
    assertFalse(str_contains($data['logout_without_hint'], 'id_token_hint'));
});

registerTest('auth logout clears OIDC and session state', function (): void {
    $res = runPhpCode(<<<'PHP'
        require 'utils/auth.php';
        login(7, 'alice@example.org', 'enseignant', '');
        $_SESSION['auth_method'] = 'oidc';
        $_SESSION['oidc_id_token'] = 'fake-id-token';
        logout();
        echo json_encode([
            'connecte' => $_SESSION['connecte'] ?? null,
            'jwt_token' => $_SESSION['jwt_token'] ?? null,
            'oidc_id_token' => $_SESSION['oidc_id_token'] ?? null,
            'auth_method' => $_SESSION['auth_method'] ?? null,
        ]);
    PHP);
    assertSame(0, $res['exit'], $res['stderr']);
    $data = json_decode($res['stdout'], true);
    assertFalse($data['connecte']);
    assertSame(null, $data['jwt_token']);
    assertSame(null, $data['oidc_id_token']);
    assertSame(null, $data['auth_method']);
});
