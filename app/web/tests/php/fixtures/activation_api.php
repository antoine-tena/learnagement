<?php
// Fausse API d'activation pour `php -S` : le jeton dit la réponse. La longueur minimale est
// volontairement différente de celle de la vraie API : la page doit reprendre celle qu'on lui dit.
const FAKE_PASSWORD_MIN_LENGTH = 15;

header('Content-Type: application/json');
$payload = json_decode((string) file_get_contents('php://input'), true);
if (parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH) !== '/account-activation/confirm') {
    http_response_code(404);
} elseif (strlen($payload['password']) < FAKE_PASSWORD_MIN_LENGTH) {
    http_response_code(422);
    echo json_encode(['detail' => [[
        'type' => 'string_too_short', 'loc' => ['body', 'password'],
        'ctx' => ['min_length' => FAKE_PASSWORD_MIN_LENGTH],
    ]]]);
} elseif ($payload['token'] === 'jeton-ouvert') {
    echo json_encode(['is_activated' => true]);
} elseif ($payload['token'] === 'jeton-presse') {
    http_response_code(429);
} else {
    http_response_code(400);
    echo json_encode(['detail' => 'invalide']);
}
