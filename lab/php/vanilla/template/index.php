<?php

declare(strict_types=1);

/**
 * Décode la charge utile du jeton court `X-Project-Token` transmis par Traefik.
 *
 * @return array<string, mixed>|null
 */
function decodeProjectTokenPayload(string $token): ?array
{
    $parts = explode('.', $token);
    if (count($parts) !== 3) {
        return null;
    }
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
 * Appelle l'API Learnagement avec le jeton court du projet.
 *
 * @return array<int, array<string, mixed>>
 */
function fetchStudentAbsences(int $studentId, string $token, string $apiUrl, string $projectName): array
{
    $url = rtrim($apiUrl, '/') . '/etudiants/' . $studentId . '/absences';
    $caInfo = getenv('SSL_CERT_FILE') ?: '';
    $contextOptions = [
        'http' => [
            'method' => 'GET',
            'header' => "Authorization: Bearer {$token}\r\nX-Project-Name: {$projectName}\r\n",
            'timeout' => 5,
            'ignore_errors' => true,
        ],
    ];
    if ($caInfo !== '' && is_file($caInfo)) {
        $contextOptions['ssl'] = ['cafile' => $caInfo, 'verify_peer' => true];
    }
    $body = @file_get_contents($url, false, stream_context_create($contextOptions));
    if ($body === false) {
        return [];
    }
    $rows = json_decode($body, true);
    return is_array($rows) ? $rows : [];
}

function renderAbsencesPage(array $absences, string $login): string
{
    $items = '';
    foreach ($absences as $row) {
        $module = htmlspecialchars((string)($row['code_module'] ?? ''), ENT_QUOTES, 'UTF-8');
        $schedule = htmlspecialchars((string)($row['schedule'] ?? ''), ENT_QUOTES, 'UTF-8');
        $items .= "<li>{$module} — {$schedule}</li>";
    }
    $list = $items !== '' ? "<ul>{$items}</ul>" : '<p>Aucune absence enregistrée.</p>';
    $safeLogin = htmlspecialchars($login, ENT_QUOTES, 'UTF-8');
    return "<!doctype html><html lang=\"fr\"><head><meta charset=\"utf-8\">"
        . "<title>Mes absences</title></head><body>"
        . "<h1>Mes absences ({$safeLogin})</h1>{$list}</body></html>";
}

if (PHP_SAPI !== 'cli' && basename((string)($_SERVER['SCRIPT_FILENAME'] ?? '')) === 'index.php') {
    header('Content-Type: text/html; charset=utf-8');
    $token = (string)($_SERVER['HTTP_X_PROJECT_TOKEN'] ?? '');
    $payload = $token !== '' ? decodeProjectTokenPayload($token) : null;
    if ($payload === null || !isset($payload['id'])) {
        echo renderAbsencesPage([], 'invité');
        exit;
    }
    $apiUrl = getenv('LEARNAGEMENT_API_URL') ?: 'http://localhost:4000';
    $projectName = getenv('LEARNAGEMENT_PROJECT_NAME') ?: 'mes-absences';
    $absences = fetchStudentAbsences((int)$payload['id'], $token, $apiUrl, $projectName);
    echo renderAbsencesPage($absences, (string)($payload['login'] ?? 'étudiant'));
}
