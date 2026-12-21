<?php
/*
 * Accept only absolute path
 */

require_once __DIR__ . '/vendor/autoload.php';
require_once __DIR__ . "/config.php";
require_once __DIR__ . '/utils/auth.php';
require_once __DIR__ . '/utils/apiProxy.php';
require_once __DIR__ . '/utils/projects.php';
require_once __DIR__ . '/utils/output.php';

loadEnv(".");

// --- En-têtes de sécurité ---
header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: no-referrer');
header('Cache-Control: no-store, private');

// --- 1. Méthode HTTP ---
$method = $_SERVER['REQUEST_METHOD'] ?? '';
$allowedMethods = ['GET', 'POST', 'PATCH', 'PUT', 'DELETE'];
if (!in_array($method, $allowedMethods, true)) {
    getLogger()->error("Method not allowed: " . $method);
    http_response_code(405);
    header('Allow: ' . implode(', ', $allowedMethods));
    exit(json_body(['error' => 'Method not allowed']));
}

// --- 2. Path ---
$path = $_GET['path'] ?? '';
if (!is_string($path) || !preg_match('#^/[a-zA-Z0-9_\-/]{1,255}$#', $path)) {
    getLogger()->error('Invalid path');
    // Si besoin de logger partiellement le path ATTENTION !!! Jamais en entier !!!
    // $safePath = substr(preg_replace('/[^\x20-\x7E]/', '?', $path), 0, 200);
    // getLogger()->error('Invalid path: ' . $safePath);
    http_response_code(400);
    exit(json_body(['error' => 'Invalid path']));
}

// --- 2b. Query string à relayer (hors "path") ---
$query = $_GET;
unset($query['path']);

// N'accepter que des scalaires (pas de tableaux ni d'objets)
foreach ($query as $key => $value) {
    if (!is_string($key) || !preg_match('/^[a-zA-Z0-9_]{1,64}$/', $key) || !is_scalar($value)) {
        http_response_code(400);
        exit(json_body(['error' => 'Invalid query parameter']));
    }
}

// --- 3. Content-Length (première barrière, si présent) ---
$maxBytes = 1_000_000;
$declared = (int)($_SERVER['CONTENT_LENGTH'] ?? 0);
if ($declared > $maxBytes) {
    getLogger()->error("Content length too large");
    http_response_code(413);
    exit(json_body(['error' => 'Content length too large']));
}

// --- 4. Lecture streaming du body (vraie barrière) ---
$body = '';
if (in_array($method, ['POST', 'PATCH', 'PUT', 'DELETE'], true)) {
    $in = fopen('php://input', 'rb');
    if ($in !== false) {
        while (!feof($in)) {
            $chunk = fread($in, 8192);
            if ($chunk === false) break;
            $body .= $chunk;
            if (strlen($body) > $maxBytes) {
                fclose($in);
                getLogger()->error("Payload too large");
                http_response_code(413);
                exit(json_body(['error' => 'Payload too large']));
            }
        }
        fclose($in);
    }
}

// --- 5. Authentification ---
$user = getCurrentUser();
if (!$user || empty($user['jwt_token'])) {
    http_response_code(401);
    exit(json_body(['error' => 'Unauthorized']));
}
$authHeaders = ["Authorization: Bearer " . $user['jwt_token']];

// Contrôle de Origin : refuse une écriture envoyée depuis la page d'un projet
if (in_array($method, ['POST', 'PATCH', 'PUT', 'DELETE'], true)) {
    $origin = $_SERVER['HTTP_ORIGIN'] ?? '';
    $hostHeader = $_SERVER['HTTP_HOST'] ?? '';
    if ($origin !== '' && isCrossOriginProjectWrite($origin, $hostHeader)) {
        http_response_code(403);
        exit(json_body(['error' => 'Cross-origin write from project forbidden']));
    }
}

// Session relâchée : un appel lent (l'agenda chez ADE) bloquerait les autres pages de la personne.
session_write_close();

// --- 6. Appel backend ---
try {
    $result = forwardToBackend($path, $method, $body, 'application/json', $authHeaders, $query);
} catch (\Throwable $e) {
    getLogger()->error('[proxy] backend error: ' . $e->getMessage());
    http_response_code(502);
    exit(json_body(['error' => 'Backend unavailable']));
}

$status = (int)($result['status'] ?? 502);
if ($status < 100 || $status > 599) $status = 502;
http_response_code($status);
echo relayed_body($result['body'] ?? null);
