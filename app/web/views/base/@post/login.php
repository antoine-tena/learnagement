<?php

require __DIR__ . '/../../../vendor/autoload.php';
require_once __DIR__ . '/../../../utils/apiProxy.php'; // adapte le chemin selon ta structure réelle
use Firebase\JWT\JWT;
use Firebase\JWT\Key;

try {
    loadEnv(".");

    [
        "email" => $email,
        "password" => $password,
    ] = $_POST;

    getLogger()->info("Client IP: " . getClientIp());

    $data = http_build_query([
        'username' => $email,
        'password' => $password,
        'grant_type' => "password"
    ]);

//    $result = forwardToBackend(
//        path: 'token',
//        method: 'POST',
//        body: $data,
//        contentType: 'application/x-www-form-urlencoded'
//    );
    $internalSecret = getenv('INTERNAL_PROXY_SECRET') ?: ($_ENV['INTERNAL_PROXY_SECRET'] ?? '');

    $result = forwardToBackend(
        path: 'token',
        method: 'POST',
        body: $data,
        contentType: 'application/x-www-form-urlencoded',
        extraHeaders: [
            'X-Client-IP: ' . getClientIp(),
            'X-Internal-Token: ' . $internalSecret,
        ]
    );

    $response_json = json_decode($result['body'], true);

    getLogger()->info("JWT key defined: " . (!empty($_ENV["JWT_SIGNING_KEY"]) ? "yes" : "NO"));

    if (($result['status'] ?? 0) === 429) {
        getLogger()->warning("Login rate limited for IP " . getClientIp());
        Alert::error("Too many attempts. Please try again later.");
        $t->router->redirect('login');
        exit;
    }

    if (!$response_json || !array_key_exists("access_token", $response_json)) {
        echo "<script type='text/javascript'>window.alert('Incorrect login or password.');</script>" . PHP_EOL;
        Alert::error("Incorrect login or password.");
        getLogger()->error("Incorrect login or password.");
        $t->router->redirect('login');
        exit;
    }

    $jwt = $response_json["access_token"];
    $secretKey = $_ENV["JWT_SIGNING_KEY"];
    try {
        $decoded = JWT::decode(
            $jwt,
            new Key($secretKey, 'HS256')
        );

        echo "Utilisateur : " . $decoded->email . " " . $decoded->firstname . " " . $decoded->lastname . PHP_EOL;
        echo "Expire à : " . date('Y-m-d H:i:s', $decoded->exp) . PHP_EOL;
        getLogger()->info("Utilisateur : " . $decoded->email . " " . $decoded->firstname . " " . $decoded->lastname . PHP_EOL);
        getLogger()->info("Expire à : " . date('Y-m-d H:i:s', $decoded->exp) . PHP_EOL);

        if ($decoded->exp < time()) {
            getLogger()->error("Token expiré");
            $t->router->redirect('login');
            throw new Exception("Token expiré");
        }

    } catch (Exception $e) {
        // ToDo manage expired token, expired password...
        getLogger()->error("Token invalide : " . get_class($e) . " - " . $e->getMessage());
        echo "Token invalide : " . $e->getMessage();
        $t->router->redirect('login');
        exit;
    }

    $types = array("enseignant", "etudiant", "administratif");

    if (!boolval($decoded->password2update)){
        login(
            $decoded->id,
            $decoded->email,
            array_values(array_intersect($decoded->roles,$types))[0],
            $jwt
        );
        $t->router->redirect('dashboard');
    /*} else if (boolval($decoded->password2update)){
        $_SESSION["type"] = array_values(array_intersect($decoded->roles,$types))[0];
        $_SESSION["id"] = $decoded->id;
        echo $t->render('base/init_password', ['email' => $email]);*/
    } else {
        // theoriquement ce point ne doit jamais être atteint
        $t->router->redirect('login');
    }
} catch (Exception $e) {
    #todo: add logs
    getLogger()->error("Login POST failed : " . get_class($e) . " - " . $e->getMessage());
    $t->router->redirect('login');
}