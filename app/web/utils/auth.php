<?php
    function _isHttpsRequest(): bool {
        return (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off')
            || ($_ENV['ENV'] ?? getenv('ENV')) === 'prod';
    }

    session_set_cookie_params([
        'path' => '/',
        'secure' => _isHttpsRequest(),
        'httponly' => true,
        'samesite' => 'Strict',
    ]);
    session_start();

    // Cookie lu par Dash : le même hôte sur un autre port, donc le jeton ne passe plus par l'URL
    const TOKEN_COOKIE = "lnm_token";

    function setTokenCookie(string $jwt, int $expires) {
        setcookie(TOKEN_COOKIE, $jwt, [
            'expires' => $expires,
            'path' => '/',
            'secure' => _isHttpsRequest(),
            'httponly' => true,
            'samesite' => 'Strict',
        ]);
    }

    function requireAuth($user, $router) {
        if (!$user) {
            $router->redirect('login');
            exit;
        }
    }

    function requireGuest($user, $router) {
        if ($user) {
            $router->redirect('dashboard');
            exit;
        }
    }

    function requireRole($user, $role, $router) {
        if (!$user || $user['type'] !== $role) {
            $router->redirect('home');
            exit;
        }
    }

    // La page n'appelle que des routes que l'API réserve à ce rôle (route_rules_domains.py)
    const MOBILITY_ADMIN_API_ROLE = 'relations_internationales';

    /** Vrai si le jeton, que l'API vérifie à chaque appel, porte ce rôle */
    function hasApiRole($user, string $role): bool {
        $claims = explode('.', (string) ($user['jwt_token'] ?? ''))[1] ?? '';
        $payload = json_decode((string) base64_decode(strtr($claims, '-_', '+/')), true);
        return in_array($role, (array) ($payload['roles'] ?? []), true);
    }

    function requireApiRole($user, string $role, $router) {
        if (!hasApiRole($user, $role)) {
            $router->redirect('home');
            exit;
        }
    }

    function requireNotRole($user, $role, $router) {
        if ($user && $user['type'] === $role) {
            $router->redirect('home');
            exit;
        }
    }

    function getCurrentUser() {
        if (isset($_SESSION["jwt_token"]) && $_SESSION["jwt_token"] !== '') {
            $expiration = getJWTExpiration($_SESSION["jwt_token"]);
            if ($expiration && $expiration < new DateTime()) {
                logout();
            }
        }

        if (isset($_SESSION["connecte"]) && $_SESSION["connecte"] === true) {
            return [
                "id" => $_SESSION["id"],
                "email" => $_SESSION["email"],
                "type" => $_SESSION["type"],
                "jwt_token" => $_SESSION["jwt_token"],
            ];
        }
        return null;
    }

    function getJWTExpiration(string $token): ?DateTime {
        $parts = explode('.', $token);
        if (count($parts) !== 3) {
            return null; // Invalid token format
        }

        $payload = json_decode(base64_decode($parts[1]), true);
        if (!isset($payload['exp'])) {
            return null; // No expiration claim
        }

        return (new DateTime())->setTimestamp($payload['exp']);
    }

    function login(int $id, string $email, string $type, string $jwt) {
        $_SESSION["connecte"] = true;
        $_SESSION["email"] = $email;
        $_SESSION["type"] = $type;
        $_SESSION["id"] = $id;
        $_SESSION["jwt_token"] = $jwt;
        setTokenCookie($jwt, 0);
    }

    function loginFromCas(array $userFromDb): void {
        // Réutilise ta fonction login() existante
        // Le JWT CAS n'existe pas, on met une chaîne vide ou un marqueur
        login(
            id:    $userFromDb['id'],
            email: $userFromDb['email'],
            type:  $userFromDb['type'],
            jwt:   '' // pas de JWT pour une auth CAS
        );
        $_SESSION['auth_method'] = 'cas'; // utile pour le logout CAS
    }

    function logout() {
        if (isset($_SESSION)){
            $jwt = $_SESSION["jwt_token"] ?? '';
            if (is_string($jwt) && $jwt !== '' && function_exists('forwardToBackend')) {
                forwardToBackend(
                    path: 'logout',
                    method: 'POST',
                    body: null,
                    contentType: 'application/json',
                    extraHeaders: ["Authorization: Bearer " . $jwt]
                );
            }

            $_SESSION["connecte"] = false;
            $_SESSION["email"] = null;
            $_SESSION["type"] = null;
            $_SESSION["id"] = null;
            $_SESSION["jwt_token"] = null;
            $_SESSION["oidc_id_token"] = null;
            $_SESSION["auth_method"] = null;
            setTokenCookie('', time() - 3600);

            $cookieFile = '/tmp/intranet_cookies_' . session_id() . '.txt';

            // Supprime le fichier de cookies
            if (file_exists($cookieFile)) {
                unlink($cookieFile);
            }

            // Détruit la session PHP
            session_destroy();
        }
    }
