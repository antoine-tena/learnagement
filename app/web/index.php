<?php
    require_once __DIR__ . '/vendor/autoload.php'; // Add this line
    require __DIR__ . '/utils/template.php';
    require __DIR__ . '/utils/router.php';
    require __DIR__ . '/utils/alerts.php';
    require __DIR__ . '/utils/auth.php';
    require __DIR__ . '/utils/session.php';
    require __DIR__ . "/utils/endpoint.php";
    require_once __DIR__ . "/utils/cas.php";
    require_once __DIR__ . "/utils/monitoring.php";
    require_once __DIR__ . "/utils/oidc.php";
    require_once __DIR__ . "/utils/projects.php";
    require_once __DIR__ . "/config.php";

    use Firebase\JWT\JWT;
    use Firebase\JWT\Key;

    loadEnv(".");
    monitoring_init();

    create_session();
    $r = new Router('');
    $t = new Template(
        viewsPath: __DIR__ . '/views',
        router: $r,
        componentsPath: __DIR__ . '/components',
        scriptsPath: __DIR__ . '/scripts',
        assetsPath: __DIR__ . '/assets',
        baseUrl: ''
    );
    $user = getCurrentUser();

    // Global variables for templates
    $t->share('user', $user);
    $t->share('toasts', []);



    // Define routes

   // NO Prod env
    if (getenv("ENV") !== "prod") {

        // Test .../localhost/mock-cas-login?ticket=ST-MOCK-ADMINISTRATIF
        // Test .../localhost/mock-cas-login?ticket=ST-MOCK-ENSEIGNANT
        // Test .../localhost/mock-cas-login?ticket=ST-MOCK-ETUDIANT
        $t->router->get('/mock-cas-login', 'mock-cas-login', function () use ($t, $user) {
            $ticket = $_GET['ticket'] ?? 'ST-MOCK-ENSEIGNANT';

            getLogger()->info("CAS Mock Login");

            // Simule exactement le retour du serveur CAS :
            // CAS redirige vers /?ticket=ST-xxxx
            // On fait la même chose avec notre ticket de mock
            $redirectUrl = "/" . "?ticket=" . urlencode($ticket);
            header("Location: " . $redirectUrl);
            exit;
        });

        $t->router->get('/dashboard/nextjs', 'dashboard-nextjs', function () use ($t, $user) {
            requireAuth($user, $t->router);
            echo $t->render('dashboard/nextjs');
        });

    }
    // all env
    $t->router->get('/', 'home', function () use ($t, $user) {

        // Retour depuis le CAS avec un ticket
        if (isset($_GET['ticket'])) {
            require_once __DIR__ . "/utils/cas.php";

            //getLogger()->info("CAS Login");

            $serviceUrl = getenv("INSTANCE_URL") . "/";
            $casData = validateCasTicket($_GET['ticket'], $serviceUrl);

            if ($casData === null) {
                getLogger()->warning('CAS ticket invalide');
                $t->router->redirect('login');
            }

            //getLogger()->info("Cas Data: " . json_encode($casData));

            $result = casLogin($casData);

            getLogger()->info("Cas login: " . ($result && isset($result['access_token']) ? "accepté" : "refusé"));

            if ($result && isset($result['access_token'])) {
                // Le backend a géré seul le lookup/provisionnement
                $jwt = $result["access_token"];
                $secretKey = $_ENV["JWT_SIGNING_KEY"];
                try {
                    $decoded = JWT::decode(
                        $jwt,
                        new Key($secretKey, 'HS256')
                    );

                    getLogger()->info("Utilisateur CAS connecté : id " . $decoded->id);

                    if ($decoded->exp < time()) {
                        $t->router->redirect('login');
                        throw new Exception("Token expiré");
                    }
                } catch (Exception $e) {
                    // ToDo manage expired token, expired password...
                    getLogger()->error("Token CAS invalide : " . get_class($e));
                    $t->router->redirect('login');
                }

                $types = array("enseignant", "etudiant", "administratif");

                login(
                    id: $decoded->id,
                    email: $decoded->email,
                    type: array_values(array_intersect($decoded->roles,$types))[0],
                    jwt: $result["access_token"]
                );
                $_SESSION['auth_method'] = 'cas';
                $t->router->redirect('dashboard');

            }

            $t->router->redirect('login');
        }
        // else direct user connexion or no user connected

        if ($user)
            $t->router->redirect('dashboard');
        echo $t->render('base/home'); // Make a home page
    });

    $t->router->get('/404', '404', function () use ($t) {
        echo $t->render('base/404');
    });

    $t->router->get('/health', '404', function () use ($t) {
        echo $t->render('base/health');
    });

    $t->router->get('/login', 'login', function () use ($t, $user) {
        requireGuest($user, $t->router);
        echo $t->render('base/login');
    });

    $t->router->post('/login', 'login-post', function () use ($t, $user) {
        requireGuest($user, $t->router);
        echo $t->render('base/@post/login');
    });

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

    /*$t->router->post('/inscription', 'inscription-post', function () use ($t, $user) {
        requireGuest($user, $t->router);
        echo $t->render('base/@post/inscription');
    });*/

    $t->router->get('/dashboard', 'dashboard', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/home');
    });

    $t->router->post('/profile/calendar', 'profile-calendar', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/@post/calendar');
    });

    $t->router->get('/dashboard/profile', 'dashboard-profile', function () use ($t, $user) {
        requireRole($user, "etudiant", $t->router);
        echo $t->render('dashboard/profile');
    });

    $t->router->get('/dashboard/stage', 'dashboard-stage', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/stage');
    });

    $t->router->post('/dashboard/stage', 'dashboard-stage-post', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/@post/stage');
    });

    $t->router->get('/dashboard/create-stage', 'dashboard-create-stage', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/create_stage');
    });

    $t->router->post('/dashboard/create-stage', 'dashboard-create-stage-post', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/@post/create_stage');
    });

$t->router->get('/dashboard/mobility-map_open', 'dashboard-mobility-map_open', function () use ($t) {
    echo $t->render('dashboard/mobility-map_open');
});

    $t->router->get('/dashboard/mobility-map', 'dashboard-mobility-map', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/mobility-map');
    });

    $t->router->get('/dashboard/mobility-admin', 'dashboard-mobility-admin', function () use ($t, $user) {
        requireOneRole($user, ["administratif", "enseignant"], $t->router);
        echo $t->render('dashboard/mobility-admin');
    });

    $t->router->get('/dashboard/dependance_module', 'dashboard-dependance-module', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/dependance_module');
    });

    $t->router->post('/dashboard/dependance_module', 'dashboard-dependance-module-post', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/@post/dependance_module');
    });

    $t->router->get('/dashboard/python', 'dashboard-python', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/python');
    });

    $t->router->get('/dashboard/ressource', 'dashboard-ressource', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/ressource');
    });

    $t->router->get('/dashboard/annuaire', 'dashboard-annuaire', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/liste_personnel');
    });

    $t->router->post('/dashboard/annuaire', 'dashboard-annuaire-post', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/liste_personnel');
    });

    $t->router->get('/dashboard/rendus/etudiant', 'dashboard-rendus-student', function () use ($t, $user) {
        requireRole($user, 'etudiant', $t->router);
        echo $t->render('dashboard/rendus-student');
    });

    $t->router->get('/dashboard/rendus/enseignant', 'dashboard-rendus-enseignant', function () use ($t, $user) {
        requireRole($user, 'enseignant', $t->router);
        echo $t->render('dashboard/rendus-enseignant');
    });

    $t->router->get('/projects/:name', 'project-open', function (array $params) use ($t, $user) {
        requireAuth($user, $t->router);
        $projectName = $params['name'] ?? '';
        if (!preg_match('/^[a-z0-9][a-z0-9-]{0,62}$/', $projectName)) {
            http_response_code(404);
            echo $t->render('base/404');
            return;
        }
        $headers = !empty($user['jwt_token']) ? ['Authorization: Bearer ' . $user['jwt_token']] : [];
        $result = forwardToBackend('/projects/' . rawurlencode($projectName) . '/pass', 'POST', '', 'application/json', $headers);
        $status = (int)($result['status'] ?? 502);
        if ($status !== 200) {
            http_response_code($status === 403 ? 403 : 404);
            echo $status === 403 ? 'Accès refusé à ce projet.' : $t->render('base/404');
            return;
        }
        $data = json_decode((string)($result['body'] ?? ''), true);
        $passToken = is_array($data) ? (string)($data['pass_token'] ?? '') : '';
        if ($passToken === '') {
            http_response_code(502);
            echo 'Erreur lors de la création du laissez-passer.';
            return;
        }
        header('Location: ' . buildProjectUrl($projectName, $passToken));
        exit;
    });

    $t->router->get('/test', 'test', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/test');
    });

    if (in_array($_SERVER['REQUEST_METHOD'] ?? 'GET', ['POST', 'PUT', 'PATCH', 'DELETE'], true)) {
        $origin = $_SERVER['HTTP_ORIGIN'] ?? '';
        $hostHeader = $_SERVER['HTTP_HOST'] ?? '';
        if ($origin !== '' && isCrossOriginProjectWrite($origin, $hostHeader)) {
            http_response_code(403);
            exit('Cross-origin write from project forbidden');
        }
    }

    getLogger()->info('PHP app start ('.getenv("ENV").')');
    $t->router->run();
