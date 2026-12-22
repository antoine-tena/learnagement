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
    require_once __DIR__ . "/utils/i18n.php";
    require_once __DIR__ . "/utils/errorPage.php";
    require_once __DIR__ . "/utils/activationRoutes.php";
    require_once __DIR__ . "/utils/stageForm.php";
    require_once __DIR__ . "/utils/legalPages.php";
    require_once __DIR__ . "/config.php";

    use Firebase\JWT\JWT;
    use Firebase\JWT\Key;

    loadEnv(".");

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
    registerErrorPage($t);
    monitoring_init();
    $user = getCurrentUser();

    // Global variables for templates
    $t->share('user', $user);
    $t->share('toasts', []);
    $t->share('lang', i18n_get_locale());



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
            echo $t->render('dashboard/system/nextjs/view');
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

    require_once(__DIR__ . '/utils/auth_routes.php');
    registerAuthRoutes($t, $user);
    registerI18nRoutes($t);
    registerActivationRoutes($t);
    registerLegalRoutes($t);

    $t->router->get('/dashboard', 'dashboard', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/home/view');
    });

    $t->router->post('/profile/calendar', 'profile-calendar', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/home/actions');
    });

    $t->router->get('/dashboard/profile', 'dashboard-profile', function () use ($t, $user) {
        requireRole($user, "etudiant", $t->router);
        echo $t->render('dashboard/people/profile/view');
    });

    $t->router->get('/dashboard/stage', 'dashboard-stage', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/internships/list/view');
    });

    $t->router->post('/dashboard/stage', 'dashboard-stage-post', function () use ($t, $user) {
        requireAuth($user, $t->router);
        // La recherche est postée : un nom dans l'adresse finirait dans le journal d'Apache.
        echo isset($_POST['q'])
            ? $t->render('dashboard/internships/list/view')
            : $t->render('dashboard/internships/list/actions');
    });

    $t->router->get('/dashboard/create-stage', 'dashboard-create-stage', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/internships/create/view');
    });

    $t->router->post('/dashboard/create-stage', 'dashboard-create-stage-post', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/internships/create/actions');
    });

$t->router->get('/dashboard/mobility-map_open', 'dashboard-mobility-map_open', function () use ($t) {
    echo $t->render('dashboard/mobility/map/view', ['isPublic' => true]);
});

    $t->router->get('/dashboard/mobility-map', 'dashboard-mobility-map', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/mobility/map/view', ['isPublic' => false]);
    });

    $t->router->get('/dashboard/mobility-admin', 'dashboard-mobility-admin', function () use ($t, $user) {
        requireOneRole($user, ["administratif", "enseignant"], $t->router);
        echo $t->render('dashboard/mobility/admin/view');
    });

    $t->router->get('/dashboard/dependance_module', 'dashboard-dependance-module', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/curriculum/module_dependencies/view');
    });

    $t->router->post('/dashboard/dependance_module', 'dashboard-dependance-module-post', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/curriculum/module_dependencies/actions');
    });

    $t->router->get('/dashboard/python', 'dashboard-python', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/system/dashboards/view');
    });

    $t->router->get('/dashboard/ressource', 'dashboard-ressource', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/system/resources/view');
    });

    $t->router->get('/dashboard/annuaire', 'dashboard-annuaire', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/people/directory/view');
    });

    $t->router->post('/dashboard/annuaire', 'dashboard-annuaire-post', function () use ($t, $user) {
        requireAuth($user, $t->router);
        echo $t->render('dashboard/people/directory/view');
    });

    $t->router->get('/dashboard/rendus/etudiant', 'dashboard-rendus-student', function () use ($t, $user) {
        requireRole($user, 'etudiant', $t->router);
        echo $t->render('dashboard/deliverables/student/view');
    });

    $t->router->get('/dashboard/rendus/enseignant', 'dashboard-rendus-enseignant', function () use ($t, $user) {
        requireRole($user, 'enseignant', $t->router);
        echo $t->render('dashboard/deliverables/teacher/view');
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
            echo $status === 403 ? $t->e(t('errors.project_forbidden')) : $t->render('base/404');
            return;
        }
        $data = json_decode((string)($result['body'] ?? ''), true);
        $passToken = is_array($data) ? (string)($data['pass_token'] ?? '') : '';
        if ($passToken === '') {
            http_response_code(502);
            echo $t->e(t('errors.project_pass_failed'));
            return;
        }
        header('Location: ' . buildProjectUrl($projectName, $passToken));
        exit;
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
