<?php
use Firebase\JWT\JWT;
use Firebase\JWT\Key;

function registerAuthRoutes($t, $user) {
    $t->router->get('/oidc-login', 'oidc-login', function () use ($t, $user) {
        requireGuest($user, $t->router);
        if (!isOidcEnabled()) {
            $t->router->redirect('login');
        }
        $state = bin2hex(random_bytes(16));
        $_SESSION['oidc_state'] = $state;
        header('Location: ' . oidcAuthorizationUrl($state));
        exit;
    });

    $t->router->get('/oidc-callback', 'oidc-callback', function () use ($t) {
        if (!isOidcEnabled()) {
            $t->router->redirect('login');
        }
        $code = $_GET['code'] ?? '';
        $state = $_GET['state'] ?? '';
        $expectedState = $_SESSION['oidc_state'] ?? '';
        unset($_SESSION['oidc_state']);

        if (!is_string($code) || $code === '' || !is_string($state) || $expectedState === '' || !hash_equals($expectedState, $state)) {
            getLogger()->warning('OIDC callback invalide : state ou code manquant');
            $t->router->redirect('login');
        }

        $oidcTokens = oidcExchangeCode($code);
        if ($oidcTokens === null || empty($oidcTokens['id_token'])) {
            getLogger()->warning('OIDC échange de code refusé');
            $t->router->redirect('login');
        }

        $result = oidcBackendLogin((string) $oidcTokens['id_token']);
        if (!$result || empty($result['access_token'])) {
            getLogger()->warning('OIDC connexion refusée par l\'API');
            $t->router->redirect('login');
        }

        $jwt = (string) $result['access_token'];
        $secretKey = $_ENV['JWT_SIGNING_KEY'];
        try {
            $decoded = JWT::decode($jwt, new Key($secretKey, 'HS256'));
            if ($decoded->exp < time()) {
                $t->router->redirect('login');
            }
        } catch (Exception $e) {
            getLogger()->error('Token OIDC/session invalide : ' . get_class($e));
            $t->router->redirect('login');
        }

        $types = ['enseignant', 'etudiant', 'administratif'];
        login(
            id: $decoded->id,
            email: $decoded->email,
            type: array_values(array_intersect($decoded->roles, $types))[0],
            jwt: $jwt
        );
        $_SESSION['auth_method'] = 'oidc';
        $_SESSION['oidc_id_token'] = (string) $oidcTokens['id_token'];
        $t->router->redirect('dashboard');
    });

    $t->router->get('/logout', 'logout', function () use ($t, $user) {
        requireAuth($user, $t->router);

        $wasCas = ($_SESSION['auth_method'] ?? '') === 'cas';
        $wasOidc = ($_SESSION['auth_method'] ?? '') === 'oidc';
        $idTokenHint = $_SESSION['oidc_id_token'] ?? null;
        logout();

        if ($wasOidc && isOidcEnabled()) {
            header('Location: ' . oidcLogoutUrl($idTokenHint, $t->router->href('login')));
            exit;
        }

        if ($wasCas && getenv("CAS_MOCK_ENABLED") === "false"){
            $casLogoutUrl = "https://cas-uds.grenet.fr/cas/logout"
                . "?service=" . urlencode("https://learnagement.local.univ-savoie.fr/login");
            header("Location: " . $casLogoutUrl);
            exit;
        }

        $t->router->redirect('login');
    });
}
