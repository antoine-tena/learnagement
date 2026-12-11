<?php

declare(strict_types=1);

/**
 * Exemple complet : page PHP vanilla branchée sur l'API Learnagement.
 *
 * Traefik vérifie les droits via ForwardAuth puis transmet le jeton court
 * `X-Project-Token` (JWT signé). Le projet décode la charge utile pour obtenir
 * l'identifiant de l'étudiant et transmet ce jeton à l'API.
 */

/**
 * Décode la charge utile (payload) d'un JWT sans dépendance externe.
 *
 * @return array<string, mixed>|null
 */
function decodeProjectTokenPayload(string $token): ?array
{
    $parts = explode('.', $token);
    if (count($parts) !== 3) {
        return null;
    }
    // Base64url -> Base64 standard avec bourrage `=`
    $padded = strtr($parts[1], '-_', '+/');
    $padded .= str_repeat('=', (4 - strlen($padded) % 4) % 4);
    $decoded = base64_decode($padded, true);
    if ($decoded === false) {
        return null;
    }
    $data = json_decode($decoded, true);
    return is_array($data) ? $data : null;
}

/**
 * Appelle `GET /etudiants/{id}/absences` avec le jeton court du projet.
 *
 * @return array<int, array<string, mixed>>
 */
function fetchStudentAbsences(int $studentId, string $token, string $apiUrl, string $projectName): array
{
    $url = rtrim($apiUrl, '/') . '/etudiants/' . $studentId . '/absences';
    $caInfo = getenv('SSL_CERT_FILE') ?: '';
    $options = [
        'http' => [
            'method' => 'GET',
            'header' => "Authorization: Bearer {$token}\r\nX-Project-Name: {$projectName}\r\n",
            'timeout' => 5,
            'ignore_errors' => true,
        ],
    ];
    if ($caInfo !== '' && is_file($caInfo)) {
        $options['ssl'] = ['cafile' => $caInfo, 'verify_peer' => true];
    }
    $body = @file_get_contents($url, false, stream_context_create($options));
    if ($body === false) {
        return [];
    }
    $rows = json_decode($body, true);
    return is_array($rows) ? $rows : [];
}

header('Content-Type: text/html; charset=utf-8');
$token = (string)($_SERVER['HTTP_X_PROJECT_TOKEN'] ?? '');
$payload = $token !== '' ? decodeProjectTokenPayload($token) : null;
if ($payload === null || !isset($payload['id'])) {
    echo '<!doctype html><html lang="fr"><meta charset="utf-8"><body><p>Session invité.</p></body></html>';
    exit;
}

$apiUrl = getenv('LEARNAGEMENT_API_URL') ?: 'http://localhost:4000';
$projectName = getenv('LEARNAGEMENT_PROJECT_NAME') ?: 'exemple-php';
$absences = fetchStudentAbsences((int)$payload['id'], $token, $apiUrl, $projectName);
$login = htmlspecialchars((string)($payload['login'] ?? 'étudiant'), ENT_QUOTES, 'UTF-8');

echo "<!doctype html><html lang=\"fr\"><head><meta charset=\"utf-8\"><title>Mes absences</title></head><body>";
echo "<h1>Mes absences ({$login})</h1>";
if ($absences === []) {
    echo '<p>Aucune absence enregistrée.</p>';
} else {
    echo '<ul>';
    foreach ($absences as $row) {
        $module = htmlspecialchars((string)($row['code_module'] ?? ''), ENT_QUOTES, 'UTF-8');
        $schedule = htmlspecialchars((string)($row['schedule'] ?? ''), ENT_QUOTES, 'UTF-8');
        echo "<li>{$module} — {$schedule}</li>";
    }
    echo '</ul>';
}
echo '</body></html>';
