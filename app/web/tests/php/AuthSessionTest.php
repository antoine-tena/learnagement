<?php

declare(strict_types=1);

registerTest('auth getJWTExpiration parses valid, invalid, and claimless tokens', function (): void {
    $res = runPhpCode(<<<'PHP'
        require 'utils/auth.php';
        $header = rtrim(strtr(base64_encode('{"alg":"HS256"}'), '+/', '-_'), '=');
        $exp = 1893456000;
        $payload = rtrim(strtr(base64_encode(json_encode(['exp' => $exp])), '+/', '-_'), '=');
        $noExpPayload = rtrim(strtr(base64_encode('{"sub":"1"}'), '+/', '-_'), '=');
        $valid = getJWTExpiration("{$header}.{$payload}.sig");
        $invalid = getJWTExpiration('not-a-jwt');
        $missingExp = getJWTExpiration("{$header}.{$noExpPayload}.sig");
        echo json_encode([
            'valid' => $valid ? $valid->getTimestamp() : null,
            'invalid' => $invalid,
            'missing' => $missingExp,
        ]);
    PHP);
    assertSame(0, $res['exit'], $res['stderr']);
    $data = json_decode($res['stdout'], true);
    assertSame(1893456000, $data['valid']);
    assertSame(null, $data['invalid']);
    assertSame(null, $data['missing']);
});

registerTest('auth login, getCurrentUser, expired JWT auto-logout, and loginFromCas', function (): void {
    $res = runPhpCode(<<<'PHP'
        require 'utils/auth.php';
        $header = base64_encode('{"alg":"HS256"}');
        $futurePayload = base64_encode(json_encode(['exp' => time() + 3600]));
        $pastPayload = base64_encode(json_encode(['exp' => time() - 60]));

        login(42, 'prof@usmb.fr', 'enseignant', "{$header}.{$futurePayload}.sig");
        $activeUser = getCurrentUser();

        loginFromCas(['id' => 7, 'email' => 'etu@usmb.fr', 'type' => 'etudiant']);
        $casUser = getCurrentUser();
        $casMethod = $_SESSION['auth_method'] ?? null;

        $_SESSION['jwt_token'] = "{$header}.{$pastPayload}.sig";
        $expiredUser = getCurrentUser();

        echo json_encode([
            'active' => $activeUser,
            'cas' => $casUser,
            'cas_method' => $casMethod,
            'expired' => $expiredUser,
        ]);
    PHP);
    assertSame(0, $res['exit'], $res['stderr']);
    $data = json_decode($res['stdout'], true);
    assertSame(42, $data['active']['id']);
    assertSame('enseignant', $data['active']['type']);
    assertSame(7, $data['cas']['id']);
    assertSame('', $data['cas']['jwt_token']);
    assertSame('cas', $data['cas_method']);
    assertSame(null, $data['expired']);
});

registerTest('session helpers create, read, update, and delete session state', function (): void {
    $res = runPhpCode(<<<'PHP'
        require 'utils/session.php';
        create_session();
        $initialConnecte = get_session('connecte');
        add_session('email', 'alice@usmb.fr');
        $email = get_session('email');
        delete_session();
        $afterDelete = $_SESSION['email'] ?? null;
        echo json_encode([
            'initial' => $initialConnecte,
            'email' => $email,
            'after' => $afterDelete,
        ]);
    PHP);
    assertSame(0, $res['exit'], $res['stderr']);
    $data = json_decode($res['stdout'], true);
    assertFalse($data['initial']);
    assertSame('alice@usmb.fr', $data['email']);
    assertSame(null, $data['after']);
});

registerTest('auth access guards enforce authentication and roles', function (): void {
    $res = runPhpCode(<<<'PHP'
        require 'utils/auth.php';
        require 'utils/router.php';

        class RecordingRouter extends Router {
            public array $redirects = [];
            public function redirect(string $name, array $params = [], array $query = []): void {
                $this->redirects[] = $name;
                throw new RuntimeException("redirect:{$name}");
            }
        }

        $router = new RecordingRouter();
        $checks = [];

        try {
            requireAuth(null, $router);
        } catch (RuntimeException $e) {
            $checks['auth_null'] = $e->getMessage();
        }

        requireAuth(['type' => 'etudiant'], $router);
        $checks['auth_ok'] = true;

        try {
            requireGuest(['type' => 'etudiant'], $router);
        } catch (RuntimeException $e) {
            $checks['guest_logged'] = $e->getMessage();
        }

        try {
            requireRole(['type' => 'etudiant'], 'enseignant', $router);
        } catch (RuntimeException $e) {
            $checks['role_mismatch'] = $e->getMessage();
        }

        requireOneRole(['type' => 'administratif'], ['administratif', 'enseignant'], $router);
        $checks['one_role_ok'] = true;

        try {
            requireNotRole(['type' => 'etudiant'], 'etudiant', $router);
        } catch (RuntimeException $e) {
            $checks['not_role_hit'] = $e->getMessage();
        }

        echo json_encode($checks);
    PHP);
    assertSame(0, $res['exit'], $res['stderr']);
    $data = json_decode($res['stdout'], true);
    assertSame('redirect:login', $data['auth_null']);
    assertTrue($data['auth_ok']);
    assertSame('redirect:dashboard', $data['guest_logged']);
    assertSame('redirect:home', $data['role_mismatch']);
    assertTrue($data['one_role_ok']);
    assertSame('redirect:home', $data['not_role_hit']);
});
