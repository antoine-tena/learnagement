<?php

declare(strict_types=1);

// Le web servi par `php -S` devant une fausse API, avec de quoi ouvrir une session déjà connectée.

/**
 * @param array<string, string> $env
 * @return array{base: string, procs: array<int, resource>}
 */
function startWebWithApi(string $apiScript, array $env = []): array
{
    $webDir = dirname(__DIR__, 3);
    $api = startPhpServer(sys_get_temp_dir(), $apiScript);
    $web = startPhpServer($webDir, $webDir . '/index.php', $env + [
        'ENV' => 'dev',
        'MONITORING_DSN' => '',
        'INSTANCE_PROTOCOL' => 'http',
        'BACKEND_PYTHON_DOCKER_URL' => '127.0.0.1',
        'BACKEND_PYTHON_DOCKER_PORT' => (string) $api['port'],
        'DOCKER_SSL_INTERNAL_DIR' => '/tmp',
        'INTERNAL_PROXY_SECRET' => 'test-secret',
    ]);
    return ['base' => "http://127.0.0.1:{$web['port']}", 'procs' => [$web['proc'], $api['proc']]];
}

/** @param array{base: string, procs: array<int, resource>} $instance */
function stopWeb(array $instance): void
{
    foreach ($instance['procs'] as $proc) {
        proc_terminate($proc);
        proc_close($proc);
    }
}

/**
 * Écrit le fichier d'une session connectée et rend l'en-tête qui l'ouvre.
 *
 * @param array<string, mixed> $values
 */
function sessionCookieFor(string $role, array $values = []): string
{
    $session = $values + [
        'connecte' => true,
        'id' => 1,
        'email' => 'personne@example.invalid',
        'type' => $role,
        'jwt_token' => 'a.b.c',
    ];
    $data = '';
    foreach ($session as $key => $value) {
        $data .= $key . '|' . serialize($value);
    }
    $sessionId = bin2hex(random_bytes(16));
    $directory = session_save_path() ?: sys_get_temp_dir();
    file_put_contents("{$directory}/sess_{$sessionId}", $data);
    return "Cookie: PHPSESSID={$sessionId}";
}
